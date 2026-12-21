# Verification record

Tested on 21 December 2026. These results cover the prototype and do not certify a production release.

| Check | Result | Scope |
| --- | --- | --- |
| Android clean debug build | 164 tests passed in 25 suites | Includes 29 clipboard tests. The 164 tests cover the whole Android app. |
| Android follow-up | 29 tests passed | Recompiled the clipboard sources after a Kotlin preference edit and rechecked the targeted lint rule. |
| GSConnect | 139 assertions passed | Simulated GNOME selection, D-Bus and LAN. Includes reconnect, cancellation, permission changes, mixed-format copies and timeouts. |
| Native C++ | 18 compile-time boundary assertions passed | Size, dimensions and configured limits |
| Native integration | One CTest target passed, then passed ten repeated runs after a test warning fix | Offscreen clipboard and test device. Test limits and image transfer plus setup and teardown. |
| Interoperability | Android parsed a header and accepted the exact PNG captured from the native test | This did not exercise a physical LAN connection. |

Android lint allowed the build to complete with existing findings. The report contained 424 errors, one fatal finding and 173 warnings. Comparing reported locations to changed lines identified two missing translations for the new preference and one Kotlin style warning. The style warning was fixed in the source patch. A full base-branch lint comparison was not run.

## Device checks

On Ubuntu 26.10 with patched GSConnect 74 and a Galaxy A52 running the modified Android debug app, the tester reported ten passes. The checks covered screenshot paste, browser copy, rapidly replacing an image, following an image with text, reconnecting Wi-Fi, disabling images while retaining text, copying a file, pasting a large screenshot, unlocking the phone and restarting both devices. The demonstration used Samsung Notes. The exact size of the large screenshot was not recorded.

## Signed Android beta

KDE Connect Plus `1.37.6-image.1` (version code 2) built successfully. Its debug-variant test run passed all 164 tests in 25 suites with zero skips. The release APK passed signature and alignment checks. The app ID and certificate matched the earlier Clipboard Bridge beta.

Google Play Protect blocked the signed APK during installation with a sensitive-data warning. Its manifest retains the upstream SMS permissions, notification listener and accessibility service. The image clipboard change introduced none of those declarations. The signed APK has no successful device test recorded. The video and ten device checks above refer to the development build.

## Reproduction

From the repository root, run `python3 gsconnect/test.py` on a compatible GNOME installation. The test uses disposable copies. Two intentional timeouts may emit warnings.

Run `bash kde-desktop/verify.sh` for offline C++ checks or `bash kde-desktop/verify.sh --native` on a prepared workstation to fetch the pinned sources, build the daemon and run the offscreen test. The Ubuntu 26.10 build disabled X11, Bluetooth and PulseAudio and skipped the unrelated mousepad plugin because the system libei was too old. The optional `--ubuntu` mode asks APT to install build dependencies system-wide. Neither native mode installs or starts the daemon.

On the Android checkout, run `./gradlew --max-workers=2 assembleDebug lintDebug testDebugUnitTest`. Review the lint report independently of the Gradle exit code.
