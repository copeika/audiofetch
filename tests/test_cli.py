from audiofetch import fetch
from audiofetch.cli import main


def hit():
    return [(1.2, {"title": "Band - Song", "id": "abc", "uploader": "Band", "duration": 200})]


def test_search_mode(tmp_path, monkeypatch):
    src = tmp_path / "a.csv"
    src.write_text("title,artist\nSong,Band\n", encoding="utf-8")
    monkeypatch.setattr(fetch, "search", lambda *a, **k: hit())
    rc = main([str(src), "--report", str(tmp_path / "r.csv")])
    assert rc == 0
    text = (tmp_path / "r.csv").read_text(encoding="utf-8-sig")
    assert "found" in text


def test_download(tmp_path, monkeypatch):
    src = tmp_path / "a.csv"
    src.write_text("title,artist\nSong,Band\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    path = out / "Band - Song.webm"
    path.write_bytes(b"x")
    monkeypatch.setattr(fetch, "search", lambda *a, **k: hit())
    monkeypatch.setattr(fetch, "download", lambda u, n, a: (path, True))
    rc = main([str(src), "--download", "-o", str(out)])
    assert rc == 0
    assert path.exists()


def test_not_found(tmp_path, monkeypatch):
    src = tmp_path / "a.csv"
    src.write_text("title,artist\nSong,Band\n", encoding="utf-8")
    monkeypatch.setattr(fetch, "search", lambda *a, **k: [])
    rc = main([str(src)])
    assert rc == 1


def test_low_score(tmp_path, monkeypatch):
    src = tmp_path / "a.csv"
    src.write_text("title,artist\nSong,Band\n", encoding="utf-8")
    monkeypatch.setattr(fetch, "search", lambda *a, **k: [(0.2, {"title": "Other", "id": "z"})])
    rc = main([str(src), "--download", "-o", str(tmp_path / "o")])
    assert rc == 1


def test_missing_file(tmp_path):
    rc = main([str(tmp_path / "none.csv")])
    assert rc == 2
