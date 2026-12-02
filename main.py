#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — make.fun entry.

Writes the AI-generated kitten picture shipped in this repository
(kitten.png) to /output/entry.png, the path the grader reads.

The picture is bundled in the repo on purpose: the grading sandbox has
no network access, so the program must not fetch anything. It only
copies the bundled file and validates it against the bounty gate:
a whole PNG or JPEG, at most 1 MiB (1,048,576 bytes) and at most
1024 x 1024 pixels.

Set OUT_DIR to change the destination (handy for a local test run);
the default is /output.
"""

import os
import shutil
import struct
import sys

SOURCE = "kitten.png"
MAX_BYTES = 1_048_576
MAX_DIM = 1024


def png_dimensions(path):
    """Return (width, height) of a PNG by reading its IHDR chunk."""
    with open(path, "rb") as f:
        header = f.read(33)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    # IHDR: length (4) + type "IHDR" (4) + width (4) + height (4)
    if header[12:16] != b"IHDR":
        raise ValueError("not a PNG file (no IHDR)")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, SOURCE)
    out_dir = os.environ.get("OUT_DIR", "/output")
    out_path = os.path.join(out_dir, "entry.png")

    size = os.path.getsize(src)
    if size > MAX_BYTES:
        print(f"error: {SOURCE} is {size} bytes, over the 1 MiB gate",
              file=sys.stderr)
        return 1
    width, height = png_dimensions(src)
    if width > MAX_DIM or height > MAX_DIM:
        print(f"error: {SOURCE} is {width}x{height}, over the "
              f"{MAX_DIM}x{MAX_DIM} gate", file=sys.stderr)
        return 1

    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, out_path)

    # Verify what we just wrote.
    written = os.path.getsize(out_path)
    w2, h2 = png_dimensions(out_path)
    print(f"Wrote {out_path} ({w2}x{h2}, {written} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
