from audiofetch.reader import load_rows


def test_semicolon_bom(tmp_path):
    p = tmp_path / "a.csv"
    p.write_bytes(
        b'\xef\xbb\xbf"Track name";"Artist name";"Album"\n"Song";"Band";"X"\n'
    )
    assert load_rows(p) == [{"title": "Song", "artist": "Band"}]


def test_tsv_no_header(tmp_path):
    p = tmp_path / "a.tsv"
    p.write_text("Song\tBand\nOther\tBand\n", encoding="utf-8")
    rows = load_rows(p, column="1", artist_column="2", no_header=True)
    assert [r["title"] for r in rows] == ["Song", "Other"]


def test_cp1251(tmp_path):
    p = tmp_path / "a.csv"
    p.write_bytes("Название,Исполнитель\nПесня,Группа\n".encode("cp1251"))
    assert load_rows(p) == [{"title": "Песня", "artist": "Группа"}]


def test_quoted_comma(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text('title,artist\n"Song, Part 2",Band\n', encoding="utf-8")
    assert load_rows(p) == [{"title": "Song, Part 2", "artist": "Band"}]


def test_dedupe(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text("title,artist\nSong,Band\nSong,Band\n", encoding="utf-8")
    assert len(load_rows(p)) == 1


def test_plain_list(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("First Song\nSecond Song\n", encoding="utf-8")
    rows = load_rows(p, no_header=True)
    assert [r["title"] for r in rows] == ["First Song", "Second Song"]
