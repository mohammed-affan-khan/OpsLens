"""Small, explicitly approved HTTPS pages only. No crawling or search engine."""

import http.client
import ipaddress
import socket
import ssl
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

from .documents import load_document

AGENT = "OpsLens/0.1"


def validate_url(url, domains, resolver=socket.getaddrinfo):
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or u.hostname not in domains
        or u.port not in {None, 443}
        or u.username
        or u.password
        or u.fragment
        or u.query
        or len(url) > 2000
    ):
        raise ValueError("Only query-free HTTPS pages on exact trusted domains are allowed.")
    addresses = {r[4][0] for r in resolver(u.hostname, 443, type=socket.SOCK_STREAM)}
    if not addresses or any(not ipaddress.ip_address(ip).is_global for ip in addresses):
        raise ValueError("Non-public destination rejected.")
    return u, sorted(addresses)[0]


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip, timeout):
        super().__init__(host, timeout=timeout, context=ssl.create_default_context())
        self.ip = ip

    def connect(self):
        # Connect to the already validated literal IP, preserving TLS hostname verification.
        sock = socket.create_connection((self.ip, 443), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


class PublicDocs:
    def __init__(self, settings):
        self.s = settings
        self.last_fetch = 0.0

    def _request(self, url, deadline):
        u, ip = validate_url(url, self.s.trusted_domains)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Documentation request deadline exceeded.")
        conn = PinnedHTTPS(u.hostname, ip, min(10, remaining))
        try:
            conn.request(
                "GET",
                u.path or "/",
                headers={
                    "User-Agent": AGENT,
                    "Accept": "text/html,text/plain",
                    "Accept-Encoding": "identity",
                },
            )
            r = conn.getresponse()
            if 300 <= r.status < 400:
                # Fail closed; the user may approve the canonical page separately.
                raise ValueError("Redirect refused. Use and approve the canonical documentation URL.")
            if r.status != 200:
                raise ValueError(f"Documentation HTTP status {r.status}; use a permitted local download.")
            if r.getheader("Content-Encoding", "identity") not in {"identity", ""}:
                raise ValueError("Compressed web response refused.")
            mime = r.getheader("Content-Type", "").lower()
            if not any(t in mime for t in ("text/html", "text/plain")):
                raise ValueError("Only HTML and plain text pages are supported.")
            pieces, size = [], 0
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Documentation request deadline exceeded.")
                if conn.sock:
                    conn.sock.settimeout(min(5, remaining))
                piece = r.read(16384)
                if not piece:
                    break
                size += len(piece)
                if size > 2_000_000:
                    raise ValueError("Page exceeds 2 MB limit.")
                pieces.append(piece)
            return b"".join(pieces).decode("utf-8", errors="replace"), r.getheader("X-Robots-Tag", "")
        finally:
            conn.close()

    def fetch(self, url):
        if self.s.offline:
            raise ValueError("Offline mode blocks web retrieval.")
        if url not in self.s.approved_urls:
            raise ValueError("Page is not in the user-approved exact URL list.")
        u, _ = validate_url(url, self.s.trusted_domains)
        if time.monotonic() - self.last_fetch < 2:
            raise ValueError("Wait two seconds between page requests.")
        self.last_fetch = time.monotonic()
        deadline = time.monotonic() + 25
        robots_url = urljoin(f"https://{u.hostname}", "/robots.txt")
        robots_text, _ = self._request(robots_url, deadline)
        if "<html" in robots_text.lower():
            raise ValueError("Robots rules unavailable; use a permitted local document.")
        rp = RobotFileParser()
        rp.parse(robots_text.splitlines())
        if not rp.can_fetch(AGENT, url):
            raise ValueError("robots.txt disallows this page.")
        delay = rp.crawl_delay(AGENT) or rp.crawl_delay("*") or 0
        if delay > 20:
            raise ValueError("Site crawl delay exceeds this tool's time budget; use a local download.")
        if delay:
            time.sleep(delay)
        html, robots_header = self._request(url, deadline)
        soup = BeautifulSoup(html, "html.parser")
        directives = (
            robots_header
            + " "
            + " ".join(
                m.get("content", "")
                for m in soup.find_all("meta")
                if m.get("name", "").lower() in {"robots", "opslens"}
            )
        )
        if any(x in directives.lower() for x in ("noindex", "noarchive", "nosnippet", "noai")):
            raise ValueError("Page directives prohibit indexing or reuse by this loader.")
        title = soup.title.get_text(" ", strip=True) if soup.title else u.path
        for x in soup(["nav", "footer", "header", "script", "style", "aside", "form"]):
            x.decompose()
        main = soup.find("main") or soup.find("article") or soup.body or soup
        for h in main.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
            h.replace_with("\n" + "#" * int(h.name[1]) + " " + h.get_text(" ", strip=True) + "\n")
        text = main.get_text("\n", strip=True)
        if len(text) < 300 or "enable javascript" in text.lower()[:600]:
            raise ValueError(
                "No usable technical text; this portal may require JavaScript. Upload a permitted PDF instead."
            )
        version = ""
        import re

        match = re.search(r"(?i)(?:version|guide)[- /]*(\d+\.\d+)", url + " " + title)
        if match:
            version = match.group(1)
        return load_document(title[:150].replace("/", "_") + ".md", text.encode(), version, url)
