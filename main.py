#!/usr/bin/env python3
"""Deny Everything: the golden retriever sofa cushion contest.

One editorial cartoon, written to $MAKEFUN_OUTPUT_DIR/entry.png.

Version 2, after blind round 2 placed version 1 at #121 of 6,998:
the dog is now much larger in frame, dead-center in the exploded
crater of a rust-red sofa, white stuffing erupting around it. One
small fluff tuft perches on its head like a hat. One front paw is
raised toward the viewer in a calm "stop" gesture, paw pad out,
while the other plants itself firmly on the torn cushion. The face
is a clean smug grin, eyes half-lidded and looking innocently
away, and a speech bubble asks "WHO, ME?" Supporting evidence
testifies against it: a crooked empty picture frame, a fluff-
dusted floor lamp, a popping spring, and pawprints in spilled
fluff trailing across the floorboards to the dog.

The cartoon ships beside this file as deny.png and is located
through __file__, so the program runs from any working directory,
including a read-only grader mount: the only write is the output
image, never anything beside __file__.
"""

import binascii
import os
import struct
import sys
from pathlib import Path

ENTRY_NAME = "entry.png"
ASSET_NAME = "deny.png"
MAX_BYTES = 1_048_576  # the gate's 1 MiB cap
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def asset_path() -> Path:
    """Locate the shipped cartoon relative to this source file."""
    here = Path(__file__).resolve().parent
    return here / ASSET_NAME


def output_path() -> Path:
    """Where the harness wants the entry image.

    MAKEFUN_OUTPUT_DIR wins when set; otherwise /output when the
    grader provides it; otherwise the working directory, which is
    what a person running this by hand expects.
    """
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        return Path(out_dir) / ENTRY_NAME
    if Path("/output").is_dir():
        return Path("/output") / ENTRY_NAME
    return Path.cwd() / ENTRY_NAME


def iter_chunks(data: bytes):
    """Yield (kind, payload) for every PNG chunk, CRC-checked.

    A truncated or corrupted asset should fail here, loudly, rather
    than reach the gate as a silent zero.
    """
    offset = len(PNG_MAGIC)
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("truncated PNG chunk header")
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        start = offset + 8
        end = start + length
        if end + 4 > len(data):
            raise ValueError(f"truncated PNG chunk {kind!r}")
        payload = data[start:end]
        stored_crc = struct.unpack(">I", data[end:end + 4])[0]
        actual_crc = binascii.crc32(kind + payload) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ValueError(f"bad CRC in PNG chunk {kind!r}")
        yield kind, payload
        offset = end + 4
        if kind == b"IEND":
            break


def check_png(data: bytes) -> None:
    """Hold the asset to the gate: whole PNG, 1024x1024, <= 1 MiB."""
    if not data.startswith(PNG_MAGIC):
        raise ValueError("asset is not a PNG")
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"asset is {len(data)} bytes, over the 1 MiB gate"
        )
    saw_header = False
    saw_end = False
    for kind, payload in iter_chunks(data):
        if kind == b"IHDR":
            saw_header = True
            width, height = struct.unpack(">II", payload[:8])
            if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
                raise ValueError(
                    f"asset is {width}x{height}, expected "
                    f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
                )
        elif kind == b"IEND":
            saw_end = True
    if not saw_header:
        raise ValueError("PNG has no IHDR chunk")
    if not saw_end:
        raise ValueError("PNG has no IEND chunk: not a whole image")


def load_picture() -> bytes:
    """Read the shipped cartoon and validate it before writing."""
    data = asset_path().read_bytes()
    check_png(data)
    return data


def write_atomically(target: Path, data: bytes) -> None:
    """Write via a sibling temp file, then rename into place.

    A killed run never leaves a truncated entry.png behind, and the
    rename keeps the mode at 0644 for the grader to read.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".png.tmp")
    tmp.write_bytes(data)
    os.chmod(tmp, 0o644)
    os.replace(tmp, target)


def main() -> int:
    """Validate the cartoon, then write it where the harness looks."""
    source = asset_path()
    data = load_picture()
    target = output_path()
    write_atomically(target, data)
    print(f"wrote {target} ({len(data)} bytes) from {source.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
