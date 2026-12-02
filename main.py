#!/usr/bin/env python3
"""Ship the kitten picture that lives in this repo to the grading path.

Design notes
------------
The grader reads one file, /output/entry.png, and the sandbox it runs
in has no network, so the picture has to travel inside the repo and
this script is only a courier, not a creator. Everything is therefore
arranged around a single in-memory blob: read the bundled picture once,
interrogate those bytes, and only then spill them to the destination.
Nothing is fetched, nothing is rendered, nothing is re-encoded, so the
file that lands in /output is bit-for-bit the file that was reviewed.

The gate the bounty states — a whole PNG, no more than 1 MiB, no side
longer than 1024 px — is enforced before anything is written, because
a bad picture that already landed in /output would look like a valid
entry to a casual glance. The PNG header is walked chunk by chunk
instead of trusting fixed offsets, so a malformed file fails loudly
here rather than confusing the grader downstream.

The destination can be moved with OUT_DIR (or --out-dir) for local
testing; the default stays /output, where the grader looks.
"""

import argparse, os, sys

BUNDLED_PICTURE = "kitten.png"
BYTE_CEILING = 1_048_576
SIDE_CEILING = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class GateError(Exception):
    """The bundled picture breaks one of the bounty's rules."""


class PngInspector:
    """Reads width and height out of raw PNG bytes, chunk by chunk."""

    def __init__(self, blob):
        self.blob = blob

    def dimensions(self):
        if self.blob[: len(PNG_MAGIC)] != PNG_MAGIC:
            raise GateError("bundled file is not a PNG")
        offset = len(PNG_MAGIC)
        while offset + 8 <= len(self.blob):
            length = int.from_bytes(self.blob[offset : offset + 4], "big")
            kind = self.blob[offset + 4 : offset + 8]
            if kind == b"IHDR":
                if offset + 8 + 8 > len(self.blob):
                    raise GateError("PNG header is truncated")
                width = int.from_bytes(self.blob[offset + 8 : offset + 12], "big")
                height = int.from_bytes(self.blob[offset + 12 : offset + 16], "big")
                return width, height
            if kind == b"IEND":
                break
            offset += 8 + length + 4
        raise GateError("PNG has no IHDR chunk")


class EntryPublisher:
    """Carries the bundled picture through the gate to the output path."""

    def __init__(self, picture_name=BUNDLED_PICTURE):
        here = os.path.dirname(os.path.abspath(__file__))
        self.source_path = os.path.join(here, picture_name)
        self.picture_name = picture_name

    def load(self):
        with open(self.source_path, "rb") as handle:
            return handle.read()

    def check(self, blob):
        if len(blob) > BYTE_CEILING:
            raise GateError(
                f"{self.picture_name} is {len(blob)} bytes, above the 1 MiB ceiling"
            )
        width, height = PngInspector(blob).dimensions()
        if width > SIDE_CEILING or height > SIDE_CEILING:
            raise GateError(
                f"{self.picture_name} is {width}x{height}, above the "
                f"{SIDE_CEILING}x{SIDE_CEILING} ceiling"
            )
        return width, height

    def publish(self, blob, out_dir):
        os.makedirs(out_dir, exist_ok=True)
        target = os.path.join(out_dir, "entry.png")
        with open(target, "wb") as handle:
            handle.write(blob)
        return target

    def run(self, out_dir):
        blob = self.load()
        width, height = self.check(blob)
        target = self.publish(blob, out_dir)
        # Read it back and compare, so a short write cannot slip through.
        with open(target, "rb") as handle:
            landed = handle.read()
        if landed != blob:
            raise GateError("written file differs from the bundled picture")
        width2, height2 = PngInspector(landed).dimensions()
        print(f"entry.png ready: {width2}x{height2}, {len(landed)} bytes -> {target}")
        return os.EX_OK


def _parse_args(argv):
    parser = argparse.ArgumentParser(description="Publish the bundled kitten picture.")
    parser.add_argument(
        "--out-dir",
        default=os.environ.get("OUT_DIR", "/output"),
        help="directory that receives entry.png (default: /output)",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = _parse_args(argv)
    try:
        return EntryPublisher().run(args.out_dir)
    except GateError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    except OSError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
