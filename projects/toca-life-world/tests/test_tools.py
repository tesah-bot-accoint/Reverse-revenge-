"""Offline tests for the project tools. They build small fake APKs in a temp
folder, so no game files are needed.

    python3 -m unittest discover -s tests -v      (from projects/toca-life-world/)
"""

from __future__ import annotations

import io
import struct
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import apk_inspect  # noqa: E402
import roundtrip  # noqa: E402

METADATA = struct.pack("<Ii", apk_inspect.IL2CPP_METADATA_MAGIC, 29) + b"\0" * 56
GGM = b"\0" * 20 + b"2021.3.21f1\0" + b"\0" * 32


def make_apk(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


IL2CPP_BASE = {
    "AndroidManifest.xml": b"\0",
    "assets/bin/Data/Managed/Metadata/global-metadata.dat": METADATA,
    "assets/bin/Data/globalgamemanagers": GGM,
    "assets/bin/Data/sharedassets0.assets": b"\0",
    "assets/bin/Data/sharedassets0.resS": b"\0",
}
IL2CPP_SPLIT = {
    "lib/arm64-v8a/libil2cpp.so": b"\x7fELF",
    "lib/arm64-v8a/libunity.so": b"\x7fELF",
}


class ApkInspectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, data: bytes) -> Path:
        p = self.dir / name
        p.write_bytes(data)
        return p

    def test_il2cpp_split_apks_in_a_folder(self):
        self.write("base.apk", make_apk(IL2CPP_BASE))
        self.write("split_config.arm64_v8a.apk", make_apk(IL2CPP_SPLIT))
        r = apk_inspect.inspect(self.dir)
        self.assertEqual(r["backend"], "il2cpp")
        self.assertEqual(r["abis"], ["arm64-v8a"])
        self.assertEqual(r["metadata"]["version"], 29)
        self.assertTrue(r["metadata"]["magic_ok"])
        self.assertEqual(r["unity_version"], "2021.3.21f1")
        self.assertEqual(r["asset_counts"]["resource_files"], 1)
        self.assertIn("Cpp2IL", apk_inspect.describe(r))

    def test_xapk_bundle_is_opened_recursively(self):
        bundle = make_apk({"base.apk": make_apk(IL2CPP_BASE), "config.arm64_v8a.apk": make_apk(IL2CPP_SPLIT),
                           "manifest.json": b"{}"})
        r = apk_inspect.inspect(self.write("game.xapk", bundle))
        self.assertEqual(len(r["apks"]), 2)
        self.assertEqual(r["backend"], "il2cpp")

    def test_mono_build(self):
        files = {"assets/bin/Data/Managed/Assembly-CSharp.dll": b"MZ",
                 "assets/bin/Data/Managed/UnityEngine.dll": b"MZ",
                 "lib/armeabi-v7a/libmonobdwgc-2.0.so": b"\x7fELF"}
        r = apk_inspect.inspect(self.write("mono.apk", make_apk(files)))
        self.assertEqual(r["backend"], "mono")
        self.assertIn("Assembly-CSharp.dll", r["managed_assemblies"])
        self.assertIn("ILSpy", apk_inspect.describe(r))

    def test_bad_metadata_magic_is_reported_not_guessed(self):
        files = dict(IL2CPP_BASE)
        files["assets/bin/Data/Managed/Metadata/global-metadata.dat"] = b"\x12\x34\x56\x78" + b"\0" * 60
        r = apk_inspect.inspect(self.write("odd.apk", make_apk({**files, **IL2CPP_SPLIT})))
        self.assertFalse(r["metadata"]["magic_ok"])
        self.assertIsNone(r["metadata"]["version"])
        self.assertIn("BAD MAGIC", apk_inspect.describe(r))


class RoundTripGateTest(unittest.TestCase):
    def test_raw_codec_passes(self):
        codec = roundtrip.load_codec("raw")
        self.assertIsNone(roundtrip.check(codec, b"\x00\x01save\xff"))

    def test_lossy_codec_fails_with_offset(self):
        lossy = types.SimpleNamespace(parse=lambda d: d.decode("latin-1").strip(),
                                      serialize=lambda s: s.encode("latin-1"))
        reason = roundtrip.check(lossy, b"abc  ")
        self.assertIn("differs at byte 0x3", reason)

    def test_crashing_codec_is_a_failure(self):
        bad = types.SimpleNamespace(parse=lambda d: 1 / 0, serialize=lambda o: b"")
        self.assertIn("ZeroDivisionError", roundtrip.check(bad, b"x"))


if __name__ == "__main__":
    unittest.main()
