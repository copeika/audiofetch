import csv
import io
import re
from pathlib import Path

TITLE_HEADERS = (
    "title", "track", "track name", "song", "name",
    "название", "наименование", "трек", "песня",
)
ARTIST_HEADERS = (
    "artist", "artist name", "artist name(s)", "artists",
    "исполнитель", "артист", "группа",
)


def read_text(path):
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", errors="replace")


def sniff(sample):
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        pass
    line = sample.splitlines()[0] if sample.splitlines() else ""
    cnt = {d: line.count(d) for d in ",;\t|"}
    best = max(cnt, key=cnt.get)
    return best if cnt[best] else None


def read_table(path, delimiter=None):
    text = read_text(path)
    if not text.strip():
        raise ValueError(f"empty file: {path}")
    if delimiter == "\\t":
        delimiter = "\t"
    if delimiter is not None and len(delimiter) != 1:
        raise ValueError("delimiter must be one character")
    lines = text.splitlines()
    d = delimiter or sniff("\n".join(lines[:10]))
    if d is None:
        rows = [[line] for line in lines]
    else:
        rows = list(csv.reader(io.StringIO(text), delimiter=d))
    return [row for row in rows if any(cell.strip() for cell in row)]


def clean(value):
    value = (value or "").replace("\u00a0", " ")
    value = re.sub(r"\s+", " ", value).strip()
    return re.sub(r"^\s*\d{1,3}\s*[.)\-–—]\s+", "", value)


def guess(header, keys):
    names = [cell.strip().lower() for cell in header]
    for key in keys:
        for idx, name in enumerate(names):
            if name == key:
                return idx
    return None


def col(header, value):
    value = value.strip()
    if value.isdigit():
        idx = int(value) - 1
        if idx < 0:
            raise ValueError("column number must be >= 1")
        return idx
    for idx, cell in enumerate(header):
        if cell.strip().lower() == value.lower():
            return idx
    raise ValueError(f"column not found: {value}")


def num(value):
    if not value.strip().isdigit():
        raise ValueError(f"--no-header needs a column number: {value}")
    idx = int(value) - 1
    if idx < 0:
        raise ValueError("column number must be >= 1")
    return idx


def cell(row, idx):
    if idx is None or idx >= len(row):
        return ""
    return clean(row[idx])


def load_rows(path, column=None, artist_column=None, no_header=False, delimiter=None):
    table = read_table(path, delimiter)
    if not table:
        return []
    if no_header:
        ti = num(column) if column else 0
        ai = num(artist_column) if artist_column else None
        body = table
    else:
        head = table[0]
        ai = col(head, artist_column) if artist_column else guess(head, ARTIST_HEADERS)
        if column:
            ti = col(head, column)
            body = table[1:]
        else:
            ti = guess(head, TITLE_HEADERS)
            body = table if ti is None else table[1:]
            if ti is None:
                ti = 0
        if ai is not None:
            body = table[1:]
    rows = []
    for row in body:
        title = cell(row, ti)
        if title:
            rows.append({"title": title, "artist": cell(row, ai)})
    return dedupe(rows)


def dedupe(rows):
    seen = set()
    out = []
    for row in rows:
        key = (row["title"].casefold(), row["artist"].casefold())
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out
