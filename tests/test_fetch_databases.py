"""Tests for how the Docker build fetches and checks the databases."""
import hashlib
import sqlite3

import pytest

import fetch_databases as fd


def _database(path, rows=0):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE t (x)")
    conn.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(rows)])
    conn.commit()
    conn.close()
    return path.read_bytes()


@pytest.fixture
def release(tmp_path, monkeypatch):
    """A fake release with one database, served from memory."""
    content = _database(tmp_path / "source.db")
    state = {"served": content, "digest": hashlib.sha256(content).hexdigest(), "api": True}

    def assets():
        if not state["api"]:
            raise fd.ApiUnavailable("HTTP 403")
        return {"cups.db": {"url": "api/cups.db", "digest": "sha256:" + state["digest"],
                            "updated_at": "now"}}

    def download(url, dest, accept="application/octet-stream"):
        dest.write_bytes(state["served"])
        return hashlib.sha256(state["served"]).hexdigest()

    target = tmp_path / "app"
    target.mkdir()
    monkeypatch.setattr(fd, "DATABASES", ["cups.db"])
    monkeypatch.setattr(fd, "WAIT_SECONDS", 0)
    monkeypatch.setattr(fd, "release_assets", assets)
    monkeypatch.setattr(fd, "download", download)
    monkeypatch.setattr("sys.argv", ["fetch_databases.py", str(target)])
    return state


def test_matching_file_is_accepted(release):
    assert fd.main() == 0


def test_old_file_is_refetched_until_it_matches(release, tmp_path, monkeypatch):
    # The download address first gives the previous upload, a whole database
    new = release["served"]
    release["served"] = _database(tmp_path / "old.db", rows=1)
    calls = []

    real_download = fd.download

    def download(url, dest, accept="application/octet-stream"):
        calls.append(url)
        if len(calls) == 2:
            release["served"] = new
        return real_download(url, dest, accept)

    monkeypatch.setattr(fd, "download", download)
    assert fd.main() == 0
    assert len(calls) == 2


def test_build_fails_when_the_file_never_matches(release, tmp_path, monkeypatch):
    release["served"] = _database(tmp_path / "old.db", rows=1)
    monkeypatch.setattr(fd, "ATTEMPTS", 3)
    assert fd.main() == 1


def test_falls_back_when_the_api_is_unavailable(release, capsys):
    release["api"] = False
    assert fd.main() == 0
    assert "VARNING" in capsys.readouterr().out
