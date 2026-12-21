# Development setup

Run these commands from the repository root. Use only trusted test devices.

## Android

The following instructions are for a development environment. Build the Android receiver from its pinned source with JDK 21 and Android SDK 37 configured. The helper creates a separate checkout and applies the patch. It never installs the APK.

```sh
bash android/prepare-source.sh
cd android/kdeconnect-android
./gradlew --max-workers=2 assembleDebug testDebugUnitTest
```

Use a test device for the debug build. It uses the project's public debug key. Do not distribute that APK. Keep signing keys outside the repository.

## GNOME

For GNOME, return to the repository root and check your user-installed GSConnect 74 extension before applying any changes.

```sh
python3 gsconnect/manage.py check
python3 gsconnect/test.py
```

If the exact extension version matches, `python3 gsconnect/manage.py install` applies the local patch and preserves a backup. Sign out and back in to reload the extension. An extension update may overwrite these changes. Use `python3 gsconnect/manage.py rollback` to restore matching originals while the backup is available.

1. Pair the phone with GSConnect.
2. In the device's GSConnect sharing preferences, enable **Clipboard Sync → To Device** and **Send PNG Images**.
3. On Android enable **Receive clipboard images** for that computer.
4. Copy a fresh screenshot and paste into a blank note. Disable image sharing and check that text still transfers.

The second GSConnect patch targets the original upstream directory layout. Do not apply both patches to one installation.

## KDE Connect desktop

Run `bash kde-desktop/verify.sh` for local C++20 boundary checks. The [native test instructions](testing.md#reproduction) describe the optional Qt build. Only run one desktop sender at a time.
