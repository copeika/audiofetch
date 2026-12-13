import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import yt_dlp

from . import __version__, fetch, report
from .reader import load_rows

FORMATS = ("best", "mp3", "m4a", "opus", "flac", "wav")
OK = ("ok", "exists", "found")


def build_parser():
    ap = argparse.ArgumentParser(
        prog="audiofetch",
        description="Search and download audio for titles listed in a CSV file.",
    )
    ap.add_argument("input", type=Path, help="CSV, TSV or plain list")
    ap.add_argument("--column", help="title column name or number (1-based)")
    ap.add_argument("--artist-column", help="artist column name or number")
    ap.add_argument("-n", "--no-header", action="store_true", help="file has no header row")
    ap.add_argument("--delimiter", help="field delimiter, default is auto")
    ap.add_argument("--results", type=int, default=5, help="search results to rank")
    ap.add_argument("--show", type=int, default=3, help="candidates to print")
    ap.add_argument("--limit", type=int, default=0, help="process first N titles")
    ap.add_argument("--min-score", type=float, default=0.45, help="match score threshold")
    ap.add_argument("--download", action="store_true", help="download best match")
    ap.add_argument("-o", "--outdir", default="downloads", help="output directory")
    ap.add_argument("-f", "--format", default="best", choices=FORMATS, help="audio format")
    ap.add_argument("--overwrite", action="store_true", help="replace existing files")
    ap.add_argument("--report", type=Path, help="write CSV report")
    ap.add_argument("--json", action="store_true", dest="json_out", help="print JSON lines")
    ap.add_argument("-j", "--jobs", type=int, default=1, help="parallel downloads")
    ap.add_argument("--retries", type=int, default=0, help="download retries")
    ap.add_argument("--delay", type=float, default=0.0, help="pause between requests, seconds")
    ap.add_argument("--cookies", help="cookies file for yt-dlp")
    ap.add_argument("--cookies-from-browser", help="load cookies from a browser")
    ap.add_argument("--ffmpeg", help="path to ffmpeg")
    ap.add_argument("-q", "--quiet", action="store_true", help="print errors only")
    ap.add_argument("--version", action="version", version=f"audiofetch {__version__}")
    return ap


def last_line(err):
    text = str(err).strip()
    return text.splitlines()[-1][:300] if text else "unknown error"


def run_item(item, idx, total, args):
    title = item["title"]
    artist = item["artist"]
    label = f"{artist} - {title}" if artist else title
    row = {
        "title": title, "artist": artist, "status": "", "score": "",
        "match": "", "source": "", "file": "", "error": "",
    }
    lines = [f"[{idx}/{total}] {label}"]

    try:
        hits = fetch.search(fetch.query(title, artist), title, artist, args.results, args)
        if artist and (not hits or hits[0][0] < args.min_score):
            alt = fetch.search(title, title, artist, args.results, args)
            if alt and (not hits or alt[0][0] > hits[0][0]):
                hits = alt
    except (yt_dlp.utils.DownloadError, OSError, TimeoutError) as err:
        row["status"] = "search_error"
        row["error"] = last_line(err)
        lines.append(f"    search error: {row['error']}")
        return idx, row, lines

    if not hits:
        row["status"] = "not_found"
        lines.append("    not found")
        return idx, row, lines

    top, entry = hits[0]
    row["score"] = top
    row["source"] = fetch.url(entry)
    row["match"] = entry.get("title") or ""

    for pos, (sc, hit) in enumerate(hits[:args.show], 1):
        chan = hit.get("uploader") or hit.get("channel") or "?"
        lines.append(f"    {pos}. [{sc:.2f}] {hit.get('title') or '?'} - {chan}")
        lines.append(f"       {fetch.url(hit)}")

    if not args.download:
        row["status"] = "found"
        return idx, row, lines

    if top < args.min_score:
        row["status"] = "low_score"
        row["error"] = f"score {top:.2f} < {args.min_score:.2f}"
        lines.append(f"    low score {top:.2f}, skipped")
        return idx, row, lines

    name = f"{artist} - {title}" if artist else title
    try:
        path, fresh = fetch.download(fetch.url(entry), name, args)
    except (yt_dlp.utils.DownloadError, OSError, RuntimeError, TimeoutError) as err:
        row["status"] = "download_error"
        row["error"] = last_line(err)
        lines.append(f"    download error: {row['error']}")
        return idx, row, lines

    row["status"] = "ok" if fresh else "exists"
    row["file"] = path.name
    lines.append(f"    {'saved' if fresh else 'exists'}: {path.name}")
    return idx, row, lines


def tally(status, ok, bad):
    if status in OK:
        return ok + 1, bad
    return ok, bad + 1


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.results < 1:
        ap.error("--results must be >= 1")
    if args.show < 1:
        ap.error("--show must be >= 1")
    if args.jobs < 1:
        ap.error("--jobs must be >= 1")

    try:
        items = load_rows(
            args.input, args.column, args.artist_column, args.no_header, args.delimiter
        )
    except (OSError, ValueError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2

    if args.limit:
        items = items[:args.limit]
    if not items:
        print("error: no titles found", file=sys.stderr)
        return 2

    if not args.quiet and not args.json_out:
        print(f"titles: {len(items)}")
        if args.download:
            print(f"outdir: {Path(args.outdir).expanduser().resolve()}")
            print(f"format: {args.format}")

    ok = bad = 0
    done = []

    if args.jobs > 1:
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futs = [
                pool.submit(run_item, item, idx, len(items), args)
                for idx, item in enumerate(items, 1)
            ]
            for fut in as_completed(futs):
                idx, row, lines = fut.result()
                done.append((idx, row))
                if args.json_out:
                    print(json.dumps(row, ensure_ascii=False), flush=True)
                elif not args.quiet:
                    print(lines[0])
                    print(f"    {row['status']}")
                ok, bad = tally(row["status"], ok, bad)
    else:
        for idx, item in enumerate(items, 1):
            idx, row, lines = run_item(item, idx, len(items), args)
            done.append((idx, row))
            if args.json_out:
                print(json.dumps(row, ensure_ascii=False), flush=True)
            elif not args.quiet:
                print("\n".join(lines), flush=True)
            ok, bad = tally(row["status"], ok, bad)

    if args.report:
        done.sort(key=lambda pair: pair[0])
        try:
            report.write(args.report, [row for _, row in done])
        except OSError as err:
            print(f"error: {err}", file=sys.stderr)
            return 2
        if not args.quiet and not args.json_out:
            print(f"report: {Path(args.report).expanduser().resolve()}")

    if not args.quiet and not args.json_out:
        print(f"done: {ok} ok, {bad} failed")
    return 0 if bad == 0 else 1
