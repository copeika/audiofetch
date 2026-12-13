import csv
from pathlib import Path

FIELDS = ["title", "artist", "status", "score", "match", "source", "file", "error"]


def write(path, rows):
    path = Path(path).expanduser()
    if path.parent != Path(""):
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
