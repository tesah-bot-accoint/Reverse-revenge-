# Toca Life World: a learning reverse-engineering project

A private learning project: understand how Toca Life World (Toca Boca, Unity, mobile) is put together, using a copy installed on our own device. No game files are stored here.

## How we decide something is "done"

Every entry in this repository's list answers "how do you know it is correct?", so this project does too. A Unity mobile game cannot be byte-matched: IL2CPP has already turned the C# into C++ and compiled it to ARM, and we do not have that build setup. So correctness is decided at two levels:

| Level | What it means | What decides it |
| --- | --- | --- |
| **Mapped** | A class or system is named and described in `notes/` | Its addresses and names come from the Cpp2IL or Il2CppDumper output for *our* build, recorded with the build's Unity and metadata version |
| **Understood** | A file format can be read and written by our own code | `tools/roundtrip.py` passes: parse, re-serialize, and get **identical bytes** back on every real file we have |

A claim in `notes/` with no source (dump output, Ghidra address, or a passing round-trip) is marked *unverified*.

## Ground rules

- **Our own copy only.** The APK comes from our own device with `adb` (see `game-files/README.md`), never from a mirror site.
- **Nothing from the game is committed.** `game-files/` and `work/` are git-ignored, and so are APKs, `.so` libraries, metadata, assets and dumps. This repository is public, and pushing counts as sharing. Notes describe what we learned in our own words. They don't contain pasted decompiled code or extracted assets.
- **Offline analysis only.** We don't touch Toca Boca's servers or accounts, and we don't modify a running game that is online. We don't unlock purchases, bypass payments or redistribute paid content. Toca Life World is a children's game with live services, and staying offline keeps this a learning exercise.

## Workflow

### Step 0: get the files (on your computer, not here)

Pull the APK and any split APKs into `game-files/apk/` (`game-files/README.md` has the `adb` commands).

### Step 1: identify the build

```bash
python3 tools/apk_inspect.py game-files/apk/
```

This reports the scripting backend (IL2CPP or Mono), the CPU ABIs, the IL2CPP metadata version and the Unity version, and suggests the next step. Record the output in `notes/LOG.md`. Each later finding is tied to this exact build.

### Step 2: recover names and structure

**IL2CPP (expected for a current mobile Unity game):**
- **Cpp2IL** (github.com/SamboyCoding/Cpp2IL) or **Il2CppDumper** (github.com/Perfare/Il2CppDumper). Give them `lib/arm64-v8a/libil2cpp.so` and `global-metadata.dat`. You get every class, field and method name with its address, as dummy DLLs you can browse in ILSpy, and as a script that labels a Ghidra project.
- If `apk_inspect.py` reports **BAD MAGIC**, the metadata is encrypted or modified. Stop and record it in `notes/` rather than pushing on blind.

**Mono:** open `Assembly-CSharp.dll` in **ILSpy** or **dnSpyEx**. The code decompiles almost to source.

All output goes into `work/`, which is git-ignored.

### Step 3: read the code

- **Ghidra** (free, needs Java 17+): import `libil2cpp.so` and run the Il2CppDumper `ghidra_with_struct.py` script, or Cpp2IL's equivalent. Functions then carry their C# names.
- For agent-assisted work, an MCP bridge such as **OGhidra** (listed in this repository under Tooling & MCP) lets an AI query the same Ghidra database you use. Its claims are checked against the dump output before they go into `notes/`.

### Step 4: understand a format end to end

1. Pick one file format, for example a save or a data file from `game-files/saves/`.
2. Find the code that reads and writes it (step 2's names make that a search).
3. Write `tools/codecs_tlw/<format>.py` with `parse()` and `serialize()`, using `raw.py` as the template.
4. Run the gate: `python3 tools/roundtrip.py --codec <format> game-files/saves/*`. It is done when it reports N/N byte-exact.
5. Describe the format in `notes/formats.md`.

### Step 5: explore assets (optional, local only)

**AssetRipper** or **AssetStudio** opens scenes, prefabs and textures so we can see how characters and locations are assembled. Its output stays in `work/` and never gets committed.

## Layout

```
README.md             this file
tools/apk_inspect.py  step 1: identify the build (standard library only)
tools/roundtrip.py    the acceptance gate for file formats
tools/codecs_tlw/     one codec per understood format (raw.py is the template)
tests/                offline tests on synthetic APKs: python3 -m unittest discover -s tests -v
notes/LOG.md          dated log: build identified, tools run, findings
notes/formats.md      formats that have passed the round-trip gate
game-files/           your own copy's files (git-ignored)
work/                 dumps, Ghidra projects, extracted output (git-ignored)
```

## Status

- [ ] Step 1: build identified (Unity version, backend, metadata version)
- [ ] Step 2: names recovered
- [ ] Step 3: Ghidra project labelled
- [ ] Step 4: first format round-trips
