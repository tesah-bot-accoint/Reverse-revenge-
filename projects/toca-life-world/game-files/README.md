# game-files/

Put files from **your own installed copy** here. Everything in this folder except this README is ignored by git, because the repository is public.

Expected layout (create what you have):

```
game-files/
  apk/        base.apk and any split APKs (split_config.arm64_v8a.apk, ...) pulled from your device
  saves/      save or data files copied from your device, for the round-trip tests
```

Pulling the APK from your own Android device with `adb` (USB debugging on):

```bash
adb shell pm list packages | grep -i toca     # find the package name; do not guess it
adb shell pm path <package>                   # lists base.apk and split APKs
adb pull <each path printed> game-files/apk/
```

Do not download the APK from mirror sites: they are a common source of tampered builds.
