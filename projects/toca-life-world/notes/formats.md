# Formats

A format is listed here only once `tools/roundtrip.py` passes on every real file we have. Formats still being worked out go in `LOG.md`.

For each format, record:

- **What it is** and where the game keeps it (path on the device).
- **Codec:** `tools/codecs_tlw/<name>.py`.
- **Evidence:** the classes and methods that read and write it (from the dump), and the round-trip result (`N/N byte-exact`, date, app version).
- **Layout:** fields in order, in our own words. Don't paste decompiled code.

_None yet._
