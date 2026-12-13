import re
import sys
from pathlib import Path

import yt_dlp

from .match import score

AUDIO_EXT = (".mp3", ".m4a", ".opus", ".flac", ".wav", ".ogg", ".aac", ".webm")
RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}


def query(title, artist):
    return f"{artist} {title}".strip() if artist else title


def opts(args):
    out = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "noplaylist": True,
        "extract_flat": "in_playlist",
        "socket_timeout": 20,
    }
    if args.retries:
        out["retries"] = args.retries
    if args.cookies:
        out["cookiefile"] = str(Path(args.cookies).expanduser())
    if args.cookies_from_browser:
        out["cookiesfrombrowser"] = (args.cookies_from_browser,)
    if args.delay:
        out["sleep_interval"] = args.delay
        out["max_sleep_interval"] = args.delay
        out["sleep_interval_requests"] = args.delay
    if args.ffmpeg:
        out["ffmpeg_location"] = str(Path(args.ffmpeg).expanduser())
    return out


def url(entry):
    for key in ("webpage_url", "original_url", "url"):
        val = entry.get(key)
        if isinstance(val, str) and val.startswith("http"):
            return val
    vid = entry.get("id")
    return f"https://www.youtube.com/watch?v={vid}" if vid else ""


def search(q, title, artist, count, args):
    with yt_dlp.YoutubeDL(opts(args)) as ydl:
        info = ydl.extract_info(f"ytsearch{count}:{q}", download=False) or {}
    items = [entry for entry in info.get("entries") or [] if entry]
    hits = [(score(title, artist, entry), entry) for entry in items]
    hits.sort(key=lambda h: (h[0], -len(h[1].get("title") or "")), reverse=True)
    return hits


def stem(name):
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name)
    s = re.sub(r"\s+", " ", s).strip(" .") or "track"
    if s.split(".")[0].upper() in RESERVED:
        s = "_" + s
    s = s.encode("utf-8")[:150].decode("utf-8", errors="ignore")
    return s.strip(" .") or "track"


def find(outdir, name):
    for ext in AUDIO_EXT:
        path = outdir / f"{name}{ext}"
        if path.is_file():
            return path
    return None


def hook(bar):
    def tap(d):
        if d.get("status") != "downloading":
            return
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        if not total:
            return
        pct = int(d.get("downloaded_bytes", 0) * 100 / total)
        if pct >= bar[0] + 10:
            bar[0] = pct
            bar[1] = True
            print(f"\r    {pct:3d}%", end="", flush=True)

    return tap


def download(link, name, args):
    outdir = Path(args.outdir).expanduser()
    outdir.mkdir(parents=True, exist_ok=True)
    base = stem(name)

    old = find(outdir, base)
    if old and not args.overwrite:
        return old, False

    pp = [{"key": "FFmpegMetadata", "add_metadata": True}]
    if args.format != "best":
        pp.insert(0, {
            "key": "FFmpegExtractAudio",
            "preferredcodec": args.format,
            "preferredquality": "0",
        })

    bar = None
    out = opts(args)
    out.update({
        "extract_flat": False,
        "format": "bestaudio/best",
        "outtmpl": str(outdir / f"{base}.%(ext)s"),
        "overwrites": args.overwrite,
        "continuedl": True,
        "postprocessors": pp,
    })
    if args.jobs == 1 and not args.quiet and not args.json_out and sys.stdout.isatty():
        bar = [-10, False]
        out["progress_hooks"] = [hook(bar)]

    with yt_dlp.YoutubeDL(out) as ydl:
        ydl.download([link])
    if bar and bar[1]:
        print()

    got = find(outdir, base)
    if got is None:
        raise RuntimeError("file was not created")
    return got, True
