JUNK = frozenset({
    "live", "cover", "remix", "karaoke", "instrumental", "reaction",
    "slowed", "reverb", "nightcore", "mashup", "parody", "tutorial", "shorts",
    "lyrics", "lyric",
})


def tokens(text):
    text = (text or "").lower().replace("ё", "е")
    out = set()
    cur = ""
    for ch in text:
        if ch.isalnum():
            cur += ch
        else:
            if len(cur) > 1:
                out.add(cur)
            cur = ""
    if len(cur) > 1:
        out.add(cur)
    return out


def flat(text):
    text = (text or "").lower().replace("ё", "е")
    return "".join(ch for ch in text if ch.isalnum())


def score(title, artist, entry):
    qt = tokens(title)
    qa = tokens(artist)
    nt = tokens(entry.get("title") or "")
    ch = tokens(entry.get("uploader") or entry.get("channel") or "")
    hay = nt | ch

    if qt:
        ts = len(qt & nt) / len(qt)
    elif flat(title) and flat(title) in flat(entry.get("title") or ""):
        ts = 1.0
    else:
        return 0.0

    if qa:
        s = 0.7 * ts + 0.3 * len(qa & hay) / len(qa)
        if qa <= ch:
            s += 0.05
    else:
        s = ts

    if (qt or qa) and (qt | qa) <= hay:
        s += 0.15

    stems = {w.removesuffix("s") for w in nt}
    qw = qt | qa
    junk = {w for w in JUNK if (w in nt or w in stems) and w not in qw}
    s -= 0.1 * len(junk)

    dur = entry.get("duration")
    if dur:
        if dur < 30:
            s -= 0.3
        elif dur > 1800:
            s -= 0.2
    if entry.get("live_status") == "is_live":
        s -= 1.0
    return round(s, 3)
