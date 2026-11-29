#!/usr/bin/env python3
"""The acceptance gate: a format is understood only when it round-trips.

For every file given, run codec.parse(bytes) -> object, then
codec.serialize(object) -> bytes, and require the output to equal the input
byte for byte. Exit 0 only if every file passes.

A codec is a module in tools/codecs_tlw/ (not "codecs": that name is taken by the standard library) that defines:

    NAME: str
    def parse(data: bytes) -> object
    def serialize(obj: object) -> bytes

    python3 tools/roundtrip.py --codec raw game-files/saves/*
"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def load_codec(name: str):
    mod = importlib.import_module(f"codecs_tlw.{name}")
    for attr in ("parse", "serialize"):
        if not callable(getattr(mod, attr, None)):
            raise SystemExit(f"codec {name!r} has no {attr}()")
    return mod


def check(codec, data: bytes) -> str | None:
    """Return None on pass, or a one-line reason on failure."""
    try:
        out = codec.serialize(codec.parse(data))
    except Exception as exc:  # a crash is a failure, not an error in the gate
        return f"raised {type(exc).__name__}: {exc}"
    if out == data:
        return None
    n = min(len(out), len(data))
    first = next((i for i in range(n) if out[i] != data[i]), n)
    return f"differs at byte {first:#x} (input {len(data)} bytes, output {len(out)} bytes)"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--codec", required=True, help="module name in tools/codecs_tlw/")
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args(argv)
    codec = load_codec(args.codec)
    failed = 0
    for path in args.files:
        reason = check(codec, path.read_bytes())
        print(f"{'PASS' if reason is None else 'FAIL'}  {path}" + ("" if reason is None else f"  {reason}"))
        failed += reason is not None
    print(f"\n{len(args.files) - failed}/{len(args.files)} round-trip byte-exact with codec {args.codec!r}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
