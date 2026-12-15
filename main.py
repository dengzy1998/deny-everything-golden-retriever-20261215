#!/usr/bin/env python3
"""Deny Everything: the golden retriever sofa cushion contest.

Writes one 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (falling back
to /output/entry.png, then ./entry.png). The editorial cartoon ships
beside this file as deny.png and is located through __file__, so the
program works from any working directory, including a read-only grader
mount: the only write is the output image, never beside __file__.

The picture: a golden retriever planted proudly in the middle of a
rust-red sofa whose seat cushion has burst along a jagged seam, white
fluff drifted over the armrests, the lamp and the floor in a trail of
pawprints, one fluff tuft worn like a wig, one paw raised in a calm
"nothing happened" gesture, chin high and eyes half-lidded.
"""

import os
import sys
from pathlib import Path

ENTRY_NAME = "entry.png"
ASSET_NAME = "deny.png"
MAX_BYTES = 1_048_576  # the gate's 1 MiB cap
EXPECTED_SIZE = (1024, 1024)


def asset_path() -> Path:
    """Locate the shipped cartoon relative to this source file."""
    return Path(__file__).resolve().parent / ASSET_NAME


def output_path() -> Path:
    """Where the harness wants the entry image."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        return Path(out_dir) / ENTRY_NAME
    if Path("/output").is_dir():
        return Path("/output") / ENTRY_NAME
    return Path.cwd() / ENTRY_NAME


def check_png(data: bytes) -> None:
    """Fail loudly rather than submit an image the gate would reject."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("asset is not a PNG")
    if len(data) > MAX_BYTES:
        raise ValueError(f"asset is {len(data)} bytes, over the 1 MiB gate")
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    if (width, height) != EXPECTED_SIZE:
        raise ValueError(f"asset is {width}x{height}, expected 1024x1024")


def load_picture() -> bytes:
    """Read the shipped cartoon and hold it to the gate before writing.

    The gate is exact: a whole PNG, 1024x1024, at most 1 MiB. Checking
    here turns a silent zero on the board into a loud local failure.
    """
    data = asset_path().read_bytes()
    check_png(data)
    return data


def main() -> int:
    source = asset_path()
    data = load_picture()
    target = output_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    # Write via a temp file in the same directory, then rename, so a
    # killed run never leaves a truncated entry.png behind. The rename
    # keeps the file mode at the default 0644 under a normal umask.
    tmp = target.with_suffix(".png.tmp")
    tmp.write_bytes(data)
    os.chmod(tmp, 0o644)
    os.replace(tmp, target)
    print(f"wrote {target} ({len(data)} bytes) from {source.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
