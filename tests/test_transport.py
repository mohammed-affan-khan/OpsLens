import json

import httpx
import pytest

from opslens.models import Embeddings, Ollama
from opslens.web import PublicDocs


def test_ollama_payload_and_reasoning_discarded(settings):
    requests = []

    def handler(req):
        requests.append(json.loads(req.content))
        return httpx.Response(
            200,
            json={
                "message": {"content": "ok", "thinking": "hidden thoughts"},
                "prompt_eval_count": 42,
                "eval_count": 4,
            },
        )

    client = Ollama(settings)
    client.client = httpx.Client(base_url=settings.ollama_url, transport=httpx.MockTransport(handler))
    r = client.chat("qwen3:4b", [{"role": "user", "content": "hi"}], tools=[{"type": "function"}])
    assert requests[0]["think"] is False and requests[0]["stream"] is False
    assert requests[0]["tools"] and "thinking" not in json.dumps(r)
    assert r["usage"] == {"prompt_eval_count": 42, "eval_count": 4}


def test_embedding_cache_prefix_and_truncation(settings):
    calls = []

    class FakeAPI:
        def request(self, path, payload):
            calls.append(payload)
            return {"embeddings": [[0.1, 0.2, 0.3]]}

    e = Embeddings(settings, FakeAPI())
    assert e.embed(["retry"]) == e.embed(["retry"])
    e.embed(["retry"], query=True)
    assert len(calls) == 2
    assert calls[0]["input"] == ["search_document: retry"]
    assert calls[1]["input"] == ["search_query: retry"]
    assert calls[0]["truncate"] is False


def test_web_robots_denial_and_noarchive(settings, monkeypatch):
    url = "https://docs.teradata.com/example"
    settings.offline = False
    settings.approved_urls = [url]
    from urllib.parse import urlsplit

    monkeypatch.setattr("opslens.web.validate_url", lambda u, d: (urlsplit(u), "8.8.8.8"))
    web = PublicDocs(settings)
    monkeypatch.setattr(web, "_request", lambda u, deadline: ("User-agent: *\nDisallow: /", ""))
    with pytest.raises(ValueError, match="disallows"):
        web.fetch(url)
    web = PublicDocs(settings)

    def response(u, deadline):
        return (
            ("User-agent: *\nAllow: /", "")
            if u.endswith("robots.txt")
            else ("<main>" + "retry " * 100 + "</main>", "noarchive")
        )

    monkeypatch.setattr(web, "_request", response)
    with pytest.raises(ValueError, match="directives"):
        web.fetch(url)


def test_web_extracts_heading_version_and_url(settings, monkeypatch):
    url = "https://docs.teradata.com/Guide-20.03/example"
    settings.offline = False
    settings.approved_urls = [url]
    from urllib.parse import urlsplit

    monkeypatch.setattr("opslens.web.validate_url", lambda u, d: (urlsplit(u), "8.8.8.8"))
    web = PublicDocs(settings)

    def response(u, deadline):
        if u.endswith("robots.txt"):
            return "User-agent: *\nAllow: /", ""
        return (
            "<title>Example</title><nav>REMOVE ME</nav><main><h1>Retries</h1><p>"
            + "Sample retry text. " * 30
            + "</p></main>",
            "",
        )

    monkeypatch.setattr(web, "_request", response)
    chunks = web.fetch(url)
    assert chunks[0].meta["section"] == "Retries"
    assert chunks[0].meta["version"] == "20.03"
    assert chunks[0].meta["source_url"] == url
    assert all("REMOVE ME" not in c.text for c in chunks)
