# Log

One dated entry per session. Each finding says where it came from: tool output, a Ghidra address, or a round-trip result. Anything else is marked *unverified*.

## Build under study

Fill this in from `tools/apk_inspect.py` before recording any other finding:

| Field | Value |
| --- | --- |
| App version (from the device's app info) | |
| Package name (from `adb shell pm list packages`) | |
| Unity version | |
| Scripting backend | |
| IL2CPP metadata version | |
| ABIs | |

## Entries

### 2026-11-29

- Project set up: inspector, round-trip gate, offline tests (7 passing). No game files yet.
