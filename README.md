# cuewarp

Retime SRT captions from one or more measured sync points.

```sh
cuewarp movie.srt --anchor 00:00:01,000=00:00:02,000 --anchor 00:05:01,000=00:05:04,000
```

Left is the original subtitle time; right is the desired time. One anchor applies a constant shift. Multiple anchors interpolate linearly between sync points, keeping a constant offset outside the anchor range. Inspect the preview, add `--all` for every cue, then repeat with `--output fixed.srt` to create a new file. Nothing overwrites the original.

## Quick start

Python 3.11+ with no runtime dependencies. From this folder, use a virtual environment if installing. The demo creates synthetic inputs in a temporary directory, runs the real CLI and cleans up.

```sh
python demo.py
python cuewarp.py --help
python -m pip install .
cuewarp --version
```

## Scope and exit codes

UTF-8 SRT only. Preserves line endings, BOM, numbering and cue text. Retimes both endpoints with exact rational arithmetic followed by nearest-millisecond rounding. Rejects nonincreasing anchors, negative times and collapsed cues before writing. Reports overlaps without removing intentional ones. Exit 0 for successful preview or write. No automatic audio alignment. Use `--compact` for JSON Lines pipelines. Exit 2 means invalid input or usage. Review filenames or other identifiers before sharing output.

## Why this exists

[Subtitle Edit discussion #14557, September 2026](https://github.com/SubtitleEdit/subtitleedit/discussions/14557) illustrates confusion around sync direction. [Point sync](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/point-sync.md) already exists in the GUI. Offer a deterministic piecewise CLI with a non-writing preview for repeatable edits.

## Development

```sh
python -m unittest -v
python demo.py --installed
```

The latter runs the installed command from a clean working directory. CI uses Linux, Windows and macOS. MIT licensed.

