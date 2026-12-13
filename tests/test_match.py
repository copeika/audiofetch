from audiofetch.match import score


def test_japanese_title():
    entry = {"title": "高橋洋子 - 残酷な天使のテーゼ", "uploader": "Yoko Takahashi"}
    assert score("残酷な天使のテーゼ", "Yoko Takahashi", entry) >= 1


def test_symbols_only():
    entry = {"title": "Spectrum - F L Y (1991 MIX)", "uploader": "Spectrum"}
    assert score("F・L・Y", "Spectrum", entry) >= 1


def test_junk_words():
    plain = {"title": "Song", "duration": 200}
    karaoke = {"title": "Song (Karaoke)", "duration": 200}
    assert score("Song", "", karaoke) < score("Song", "", plain)


def test_live_stream():
    live = {"title": "Song", "live_status": "is_live", "duration": 200}
    plain = {"title": "Song", "duration": 200}
    assert score("Song", "", live) < score("Song", "", plain)


def test_short_clip():
    short = {"title": "Song", "duration": 10}
    full = {"title": "Song", "duration": 200}
    assert score("Song", "", short) < score("Song", "", full)


def test_artist_channel_bonus():
    same = {"title": "Band - Song", "uploader": "Band", "duration": 200}
    other = {"title": "Band - Song", "uploader": "Random Uploads", "duration": 200}
    assert score("Song", "Band", same) > score("Song", "Band", other)
