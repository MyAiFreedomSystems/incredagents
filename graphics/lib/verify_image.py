#!/usr/bin/env python3
"""Verify a downloaded image file is not truncated.

Usage:
  python3 verify_image.py <path>

Exit codes:
  0  — file ends with the correct end-of-image marker (PNG IEND or JPEG FFD9)
  1  — file is missing/unreadable, has unsupported extension, or is truncated

Catches partial downloads that `file` and `sips` happily report as valid.
"""
import os
import sys


def verify(path: str) -> int:
    if not os.path.isfile(path):
        sys.stderr.write(f"verify_image: file not found: {path}\n")
        return 1
    ext = os.path.splitext(path)[1].lower()
    with open(path, "rb") as f:
        if ext == ".png":
            f.seek(-12, 2)
            tail = f.read()
            expected = b"\x00\x00\x00\x00IEND\xaeB\x60\x82"
            if tail == expected:
                return 0
            sys.stderr.write(
                f"verify_image: TRUNCATED PNG — last 12 bytes: {tail.hex()} "
                f"(expected {expected.hex()})\n"
            )
            return 1
        if ext in (".jpg", ".jpeg"):
            f.seek(-2, 2)
            tail = f.read()
            if tail == b"\xff\xd9":
                return 0
            sys.stderr.write(
                f"verify_image: TRUNCATED JPEG — last 2 bytes: {tail.hex()} "
                f"(expected ffd9)\n"
            )
            return 1
        sys.stderr.write(f"verify_image: unsupported extension: {path}\n")
        return 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.stderr.write("usage: verify_image.py <path>\n")
        sys.exit(1)
    sys.exit(verify(sys.argv[1]))
