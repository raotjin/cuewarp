import argparse
import json
import re
from bisect import bisect_right
from fractions import Fraction
from pathlib import Path

STAMP = r"\d{2,}:[0-5]\d:[0-5]\d[,.]\d{3}"
TIMING = re.compile(f"({STAMP})([ \\t]+-->[ \\t]+)({STAMP})([ \\t].*)?")


def millis(value):
    if not re.fullmatch(STAMP, value):
        raise ValueError(f"expected HH:MM:SS,mmm, got {value!r}")
    h, m, s, ms = map(int, re.split("[:,.]", value))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def stamp(value):
    if value < 0:
        raise ValueError("adjustment places a cue before zero")
    seconds, ms = divmod(value, 1000)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def transform(anchors):
    times, targets = [], []
    for arg in anchors:
        source, target = map(millis, arg.split("="))
        if times and (times[-1] >= source or targets[-1] >= target):
            raise ValueError("anchors must increase strictly on both timelines")
        times.append(source)
        targets.append(target)

    def convert(t):
        j = bisect_right(times, t)
        if j == 0 or j == len(times):
            index = 0 if j == 0 else -1
            return t + targets[index] - times[index]
        a, b = j - 1, j
        return targets[a] + round(
            Fraction((t - times[a]) * (targets[b] - targets[a]), times[b] - times[a])
        )

    return convert


def run(args):
    convert = transform(args.anchor)
    source = Path(args.file).read_bytes()
    text = source.decode("utf-8-sig")
    parts = re.split(r"((?:\r?\n)[ \t]*(?:\r?\n)(?:[ \t]*\r?\n)*)", text)
    results, overlaps, last = [], [], 0
    for i in range(0, len(parts), 2):
        if not parts[i].strip():
            continue
        lines = parts[i].splitlines(keepends=True)
        index = 1 if lines[0].strip().isdigit() else 0
        if index >= len(lines) - 1 or not any(x.strip() for x in lines[index + 1 :]):
            raise ValueError("missing cue timing or text")
        old = lines[index].rstrip("\r\n")
        m = TIMING.fullmatch(old)
        if not m:
            raise ValueError(f"invalid timing on cue {len(results) + 1}")
        start, end = convert(millis(m[1])), convert(millis(m[3]))
        if end <= start:
            raise ValueError(f"cue {len(results) + 1} has nonpositive duration")
        if start < last:
            overlaps.append(len(results) + 1)
        last = max(end, last)
        updated = stamp(start) + m[2] + stamp(end) + (m[4] or "")
        lines[index] = updated + lines[index][len(old) :]
        parts[i] = "".join(lines)
        results.append({"before": old, "after": updated})
    if not results:
        raise ValueError("empty SRT")
    if args.output:
        encoding = "utf-8-sig" if source.startswith(b"\xef\xbb\xbf") else "utf-8"
        with open(args.output, "xb") as file:
            file.write("".join(parts).encode(encoding))
    return {
        "preview": not args.output,
        "cues": len(results),
        "overlaps": overlaps,
        "changes": results
        if args.all
        else (results[:1] + results[-1:] if len(results) > 1 else results),
    }, False


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Retime SRT captions from one or more measured sync points."
    )
    parser.add_argument("--version", action="version", version="cuewarp 0.1.0")
    parser.add_argument("--compact", action="store_true", help="emit single-line JSON")
    parser.add_argument("file")
    parser.add_argument(
        "--anchor",
        required=True,
        action="append",
        metavar="SOURCE=TARGET",
        help="repeat HH:MM:SS,mmm=HH:MM:SS,mmm",
    )
    parser.add_argument("--output", help="new SRT path; default previews only")
    parser.add_argument("--all", action="store_true", help="show timings for every cue")
    args = parser.parse_args(argv)
    try:
        data, flagged = run(args)
        print(json.dumps(data, indent=None if args.compact else 2, allow_nan=False))
        return 1 if flagged else 0
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        OSError,
        OverflowError,
        RecursionError,
    ) as exc:
        parser.error(
            str(exc)
            if isinstance(exc, (ValueError, OSError))
            else "invalid input structure: " + type(exc).__name__
        )


if __name__ == "__main__":
    raise SystemExit(main())
