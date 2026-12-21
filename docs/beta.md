# KDE Connect Plus · 1.37.6-image.1

An independent Android build for testing the image clipboard feature. Play Protect blocked installation on the test device. Keep protections enabled. See the [test record](testing.md#signed-android-beta) and [Arabic kit notes](start-ar.md). The existing phone demonstration used the development app. Repeat the device checks after installing this beta.

| Property | Value |
| --- | --- |
| Application ID | `io.github.dormodo.clipboardbridge` |
| Version code | 2 |
| Android source | KDE Connect Android 1.37.6 at `46dcdb12b122b3a57d91432c25213378f35d15ce` |
| Feature | `android/android-clipboard-image.patch` |
| Personal distribution changes | `android/kde-connect-plus.patch` |
| Desktop used for device tests | GSConnect 74 with the installed-layout patch |

Version 2 keeps the application ID and signing identity of Clipboard Bridge 1.0.0-beta.1 (code 1). The public certificate may still display the old name. Install over that beta to retain its settings. The official and development packages have different IDs and require separate pairing.

The personal patch adds a plus badge to the KDE Connect launcher artwork, labels the app KDE Connect Plus and identifies this build as unofficial in About. It uses a separate application ID from upstream. It uses the active package for file sharing and notification filtering. The Kotlin namespace stays the same. The beta removes the upstream debug signing configuration and omits the public development keystore. The personal changes are separate from the feature proposed to KDE.

## Rebuild from the patch project

Use Linux with Git, GNU tar, JDK 21, Android SDK 37 and Android Build Tools 36.0.0. Set `ANDROID_HOME` if the SDK is outside `$HOME/Android/Sdk`. The first build requires internet access for dependencies.

```sh
bash android/prepare-source.sh
bash android/prepare-beta.sh android/beta-source
bash android/build-beta.sh android/beta-source
```

The first command creates the development checkout. The second exports the pinned Git revision to a new directory and applies the two patches in order. It ignores uncommitted files and refuses to overwrite an existing destination. To reuse an existing KDE Connect Android checkout, skip the first command and supply its path as the second argument to `prepare-beta.sh`.

## Rebuild from the complete source bundle

The bundle already contains a patched Android source tree. Run this from the extracted root.

```sh
bash project/android/build-beta.sh android-source
```

To test and build without signing, run the following inside the Android source directory.

```sh
bash gradlew --no-daemon --no-parallel --max-workers=2 -Pci \
  '-Dorg.gradle.jvmargs=-Xmx2048m -XX:ActiveProcessorCount=2' \
  -Pkotlin.compiler.execution.strategy=in-process testDebugUnitTest assembleRelease
```

The tests use the debug variant. The release build uses R8 and resource shrinking. The output is under `build/outputs/apk/release/`. The upstream configuration skips release lint. Review lint and repeat the phone tests before treating a build as stable.

## Signing and updates

For an update to the previous beta, prefix the build or signing command with `PLUS_UPDATE_ONLY=1`. This requires the existing private key and saved fingerprint. A fresh build without that flag can generate a new key if none exists. Do not use a fresh key for an update.

After a successful build, `build-beta.sh` runs `sign-beta.sh`. The signing tools ask for the password in your terminal. Keep the private key under `~/.local/share/clipboard-bridge-signing/` and make a separate secure backup. Never send this directory to testers. A rebuild signed with a different key cannot update the supplied beta in place. Distributors should keep their own key, choose a unique application ID, and increase the version code for updates.

The verified APK and public signing certificate fingerprint go into `build/plus/`. If signing was interrupted, run `bash project/android/sign-beta.sh android-source` from the bundle root. Check the APK fingerprint against a trusted copy from the distributor. The checksum file inside the archive detects accidental changes. Verify the archive hash over a trusted channel before running scripts.

## Changes and attribution

Modified 21 December 2026. This build adds opt-in image reception, PNG validation, handling for newer clipboard content, and personal branding to KDE Connect Android. The included GSConnect patch adds an opt-in sender for GNOME. The Qt patch is separate and is supplied for development only. Original copyright, author and license information remains in the sources. See `android-source/COPYING`, `android-source/LICENSES/`, `project/LICENSES/` and the generated third-party notices in the signed kit. Report issues with this beta to the person who shared it.
