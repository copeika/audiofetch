# audiofetch

Search and download audio for titles listed in a CSV file. Uses
[yt-dlp](https://github.com/yt-dlp/yt-dlp) for search and downloading, and
ffmpeg for format conversion.

## Install

The package is not on PyPI yet. Install the wheel from the latest
[release](https://github.com/copeika/audiofetch/releases), or build from
source:

    uv tool install ./audiofetch-0.1.0-py3-none-any.whl

    git clone https://github.com/copeika/audiofetch
    cd audiofetch
    uv tool install .

Once published to PyPI, installation will be:

    uv tool install audiofetch

Python 3.10 or newer. Install ffmpeg if you need format conversion:

    sudo apt install ffmpeg        # Debian, Ubuntu
    brew install ffmpeg            # macOS
    winget install Gyan.FFmpeg     # Windows

## Usage

    audiofetch tracks.csv
    audiofetch tracks.csv --download -o ~/Music
    audiofetch tracks.csv --download -o ~/Music -f m4a --jobs 2
    audiofetch list.txt --no-header --column 1 --artist-column 2
    audiofetch tracks.csv --report result.csv

By default audiofetch only searches and prints candidates. `--download`
saves the best match.

## CSV input

Comma, semicolon, tab and pipe separators are detected automatically, as are
UTF-8 with or without BOM and CP1251. The title column is picked by header
name (`title`, `track name`, `название`, ...) or with `--column`. The artist
column is optional and improves matching:

    audiofetch exportify.csv --column "Track Name" --artist-column "Artist Name(s)"

Plain lists work as well:

    audiofetch list.txt --no-header --column 1

Duplicate rows are skipped. Re-running is safe: existing files are kept
unless `--overwrite` is given.

## Matching

Each title is searched on YouTube. Candidates are ranked by title overlap,
artist and channel match, duration and a short list of junk words
(`karaoke`, `live`, `cover`, ...). Results below `--min-score` (0.45 by
default) are not downloaded and are marked `low_score` in the report.

## Options

| option | meaning |
|---|---|
| `-o`, `--outdir` | output directory, default `downloads` |
| `-f`, `--format` | `best`, `mp3`, `m4a`, `opus`, `flac`, `wav` |
| `--column`, `--artist-column` | column name or 1-based number |
| `-n`, `--no-header` | file has no header row |
| `--results`, `--show` | candidates to rank and candidates to print |
| `--min-score` | download threshold |
| `--limit` | process first N titles |
| `--jobs` | parallel downloads |
| `--retries`, `--delay` | network retries and pause between requests |
| `--cookies`, `--cookies-from-browser` | access restricted videos |
| `--report` | write CSV report |
| `--json` | JSON lines instead of human output |
| `-q`, `--quiet` | errors only |

Exit codes: `0` clean, `1` some rows failed, `2` usage or input error.

`best` keeps the original audio stream without re-encoding, usually Opus in
`.webm` and sometimes AAC in `.m4a`. Converting to `mp3` or `flac` re-encodes
lossy audio and does not restore quality.

## Notes

- YouTube answers repeated requests with `403`; increase `--delay` or pass
  cookies.
- Reports use `;` and UTF-8 with BOM, so Excel opens them directly.

Download only content you have the rights to.

## Development

    uv sync
    uv run ruff check
    uv run pytest
