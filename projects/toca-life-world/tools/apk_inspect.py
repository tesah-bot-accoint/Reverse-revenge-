#!/usr/bin/env python3
"""Step 0: find out what kind of Unity build an APK is, without extracting it.

Reads an .apk, a split bundle (.apks / .xapk), or a folder of split APKs, and
reports which scripting backend the game uses (IL2CPP or Mono), the CPU ABIs,
the IL2CPP metadata version, and the Unity version. Those four facts decide
which tools work in the next step (see ../README.md).

Nothing is written to disk. Standard library only.

    python3 tools/apk_inspect.py game-files/apk/
    python3 tools/apk_inspect.py game-files/apk/base.apk --json
"""

from __future__ import annotations

import argparse
import io
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

IL2CPP_METADATA_MAGIC = 0xFAB11BAF
METADATA_NAME = "global-metadata.dat"
UNITY_VERSION_RE = re.compile(rb"(20\d\d|[3-6])\.\d{1,2}\.\d{1,3}[abfpx]\d{1,3}")
# Files whose first bytes carry the Unity version string.
VERSION_SOURCES = ("globalgamemanagers", "data.unity3d", "unity_builtin_extra", "mainData")
NATIVE_LIBS = ("libil2cpp.so", "libunity.so", "libmain.so", "libmonobdwgc-2.0.so", "libmono.so", "libmonosgen-2.0.so")


def _iter_apks(path: Path):
    """Yield (label, ZipFile) for every APK reachable from path."""
    if path.is_dir():
        for child in sorted(path.iterdir()):
            if child.suffix.lower() in (".apk", ".apks", ".xapk"):
                yield from _iter_apks(child)
        return
    zf = zipfile.ZipFile(path)
    inner = [n for n in zf.namelist() if n.lower().endswith(".apk")]
    if inner and not any(n.startswith("lib/") or n.startswith("assets/") for n in zf.namelist()):
        # A bundle (.apks / .xapk): APKs stored inside a zip.
        for name in sorted(inner):
            yield f"{path.name}!{name}", zipfile.ZipFile(io.BytesIO(zf.read(name)))
        return
    yield path.name, zf


def _metadata_version(data: bytes) -> int | None:
    if len(data) < 8:
        return None
    magic, version = struct.unpack_from("<Ii", data, 0)
    return version if magic == IL2CPP_METADATA_MAGIC else None


def inspect(path: Path) -> dict:
    report = {
        "source": str(path),
        "apks": [],
        "backend": "unknown",
        "abis": [],
        "native_libs": {},
        "metadata": None,
        "unity_version": None,
        "managed_assemblies": [],
        "asset_counts": {"serialized_files": 0, "resource_files": 0, "bundles": 0},
    }
    abis: set[str] = set()
    for label, zf in _iter_apks(path):
        report["apks"].append(label)
        for info in zf.infolist():
            name = info.filename
            base = name.rsplit("/", 1)[-1]
            if name.startswith("lib/") and base in NATIVE_LIBS:
                abi = name.split("/")[1]
                abis.add(abi)
                report["native_libs"].setdefault(base, []).append({"abi": abi, "size": info.file_size})
            elif base == METADATA_NAME:
                head = zf.open(info).read(8)
                report["metadata"] = {
                    "path": f"{label}:{name}",
                    "size": info.file_size,
                    "version": _metadata_version(head),
                    "magic_ok": _metadata_version(head) is not None,
                }
            elif "/Managed/" in name and base.endswith(".dll"):
                report["managed_assemblies"].append(base)
            elif name.startswith("assets/bin/Data/"):
                if base.endswith((".resS", ".resource")):
                    report["asset_counts"]["resource_files"] += 1
                elif base.startswith(("level", "sharedassets")) or base in VERSION_SOURCES:
                    report["asset_counts"]["serialized_files"] += 1
            if name.endswith((".bundle", ".unity3d")) or "/aa/" in name:
                report["asset_counts"]["bundles"] += 1
            if report["unity_version"] is None and base in VERSION_SOURCES:
                m = UNITY_VERSION_RE.search(zf.open(info).read(4096))
                if m:
                    report["unity_version"] = m.group(0).decode()
    report["abis"] = sorted(abis)
    report["managed_assemblies"].sort()
    if "libil2cpp.so" in report["native_libs"] or report["metadata"]:
        report["backend"] = "il2cpp"
    elif report["managed_assemblies"]:
        report["backend"] = "mono"
    return report


def describe(r: dict) -> str:
    lines = [f"Source: {r['source']}", f"APKs read: {len(r['apks'])}"]
    for a in r["apks"]:
        lines.append(f"  - {a}")
    lines.append(f"Scripting backend: {r['backend']}")
    lines.append(f"CPU ABIs: {', '.join(r['abis']) or 'none found'}")
    lines.append(f"Unity version: {r['unity_version'] or 'not found'}")
    md = r["metadata"]
    if md:
        status = f"version {md['version']}" if md["magic_ok"] else "BAD MAGIC (encrypted or obfuscated?)"
        lines.append(f"IL2CPP metadata: {md['size']:,} bytes, {status}")
    lines.append(f"Managed assemblies: {len(r['managed_assemblies'])}")
    c = r["asset_counts"]
    lines.append(f"Assets: {c['serialized_files']} serialized, {c['resource_files']} resource, {c['bundles']} bundle files")
    lines.append("")
    if r["backend"] == "il2cpp":
        if md and md["magic_ok"]:
            lines.append("Next: run Cpp2IL or Il2CppDumper on libil2cpp.so (arm64-v8a) + global-metadata.dat. See README step 2.")
        elif md:
            lines.append("Next: metadata header is not standard. Stop and write it up in notes/ before trying anything else.")
        else:
            lines.append("Next: libil2cpp.so found but no metadata in these APKs. Check the other split APKs.")
    elif r["backend"] == "mono":
        lines.append("Next: open Assembly-CSharp.dll in ILSpy. See README step 2 (Mono).")
    else:
        lines.append("Next: no Unity scripting found. Is this the right APK, and are all split APKs present?")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", type=Path, help=".apk, .apks, .xapk, or a folder of split APKs")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    args = ap.parse_args(argv)
    if not args.path.exists():
        print(f"not found: {args.path}", file=sys.stderr)
        return 2
    report = inspect(args.path)
    print(json.dumps(report, indent=2) if args.json else describe(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
