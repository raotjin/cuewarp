import json
import subprocess
import sys
import tempfile
from pathlib import Path


def build(root):
    (root / "clip.srt").write_bytes(
        b"1\r\n00:00:01,000 --> 00:00:02,500\r\nFirst\r\n\r\n"
        b"2\r\n00:00:04,000 --> 00:00:05,000\r\nSecond\r\n"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        build(root)
        cli = (
            ["cuewarp"]
            if "--installed" in sys.argv
            else [sys.executable, str(Path(__file__).with_name("cuewarp.py").resolve())]
        )
        args = [
            "clip.srt",
            "--anchor",
            "00:00:01,000=00:00:02,000",
            "--anchor",
            "00:00:04,000=00:00:06,000",
        ]
        print("Example: cuewarp " + " ".join(args), file=sys.stderr, flush=True)
        result = subprocess.run(
            cli + args, check=False, cwd=root, stdout=subprocess.PIPE, text=True
        )
        if result.returncode != 0:
            raise SystemExit("Unexpected demo exit code: " + str(result.returncode))
        json.loads(result.stdout)
        print(result.stdout, end="")
