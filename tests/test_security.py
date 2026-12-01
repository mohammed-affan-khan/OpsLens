import io
import socket
import stat
import zipfile

import pytest
from conftest import archive

from opslens.config import Settings
from opslens.repository import read_repo_zip
from opslens.web import PublicDocs, validate_url


@pytest.mark.parametrize(
    "path",
    [
        "../escape.py",
        "/root/a.py",
        "C:/a.py",
        "a\\b.py",
        "a/../b.py",
        "a/file.py:ads",
        "a/CON.py",
        "a/trailing./b.py",
    ],
)
def test_zip_paths_rejected(path, settings):
    with pytest.raises(ValueError):
        read_repo_zip(archive({path: "x=1"}), "repo", settings)


def test_symlink_rejected(settings):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        i = zipfile.ZipInfo("evil.py")
        i.create_system = 3
        i.external_attr = (stat.S_IFLNK | 0o777) << 16
        z.writestr(i, "/etc/passwd")
    with pytest.raises(ValueError, match="Links"):
        read_repo_zip(b.getvalue(), "repo", settings)


def test_archive_limits(settings):
    settings.max_repo_files = 1
    with pytest.raises(ValueError, match="entry"):
        read_repo_zip(archive({"a.py": "1", "b.py": "2"}), "repo", settings)


def test_case_collision(settings):
    with pytest.raises(ValueError, match="colliding"):
        read_repo_zip(archive({"A.py": "1", "a.py": "2"}), "repo", settings)


def test_secret_and_binary_exclusion(settings):
    r = read_repo_zip(
        archive(
            {
                "repo/.env": "TOKEN=anything",
                "repo/a.py": "x=1",
                "repo/config.py": "password='do-not-index'",
                "repo/b.py": b"a\x00b",
            }
        ),
        "repo",
        settings,
    )
    assert list(r["files"]) == ["a.py"] and len(r["skipped"]) == 3


@pytest.mark.parametrize(
    "url",
    [
        "http://docs.teradata.com/a",
        "https://127.0.0.1/a",
        "https://docs.teradata.com.evil.test/a",
        "https://docs.teradata.com:8443/a",
        "https://user@docs.teradata.com/a",
        "https://docs.teradata.com/a?q=secret",
    ],
)
def test_unsafe_urls(url):
    with pytest.raises(ValueError):
        validate_url(url, ["docs.teradata.com"], lambda *a, **k: [])


def test_dns_private_and_mixed():
    for ips in (["127.0.0.1"], ["8.8.8.8", "169.254.169.254"], ["::1"]):

        def resolver(*a, **k):
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443)) for ip in ips]

        with pytest.raises(ValueError, match="Non-public"):
            validate_url("https://docs.teradata.com/a", ["docs.teradata.com"], resolver)


def test_offline_and_approved_url(settings):
    with pytest.raises(ValueError, match="Offline"):
        PublicDocs(settings).fetch("https://docs.teradata.com/a")
    settings.offline = False
    with pytest.raises(ValueError, match="approved"):
        PublicDocs(settings).fetch("https://docs.teradata.com/a")


@pytest.mark.parametrize(
    "config",
    [
        {"ollama_url": "https://api.example.com"},
        {"ollama_url": "http://localhost:11434"},
        {"small_model": "qwen3:cloud"},
        {"strong_model": "https://evil/model"},
    ],
)
def test_external_inference_blocked(config):
    with pytest.raises(ValueError):
        Settings(**config)
