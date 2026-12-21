# Image clipboard for KDE Connect

Copy a screenshot on Linux and paste it straight into an Android app. I built this because I could already copy text from my laptop to my phone, and wanted the same workflow for images.

[![An image of Aswan copied in Firefox on Ubuntu and pasted into Samsung Notes on a Galaxy A52](docs/demo.jpg)](docs/demo.mp4)

[Watch the 28-second demo](docs/demo.mp4) · [Protocol](docs/protocol.md) · [Test results](docs/testing.md) · [Build from source](docs/development.md)

The silent demo shows a screenshot, a browser image and a text selection. It uses a modified GSConnect 74 installation on Ubuntu 26.10 with GNOME 51 on Wayland and the Android development build on a Samsung Galaxy A52.

## What changed

Both devices must enable image sharing. The desktop sends a PNG over the existing paired connection using a proposed `kdeconnect.clipboard.image` packet. Android checks the PNG and puts a content URI on the clipboard. The receiving app must support pasting images.

| Component | Implementation | Verification |
| --- | --- | --- |
| [Android receiver](android/android-clipboard-image.patch) · Kotlin | Validates incoming images, handles timeouts and publishes the latest copy | 29 clipboard tests in a 164-test suite, plus physical device checks |
| [GNOME sender](gsconnect/gsconnect-74-upstream.patch) · JavaScript | Checks consent per device and selects a single representation when an app offers both text and PNG | 139 assertions with a simulated clipboard and network, plus the phone demo |
| [Native desktop sender](kde-desktop/kdeconnect-clipboard-image.patch) · C++ / Qt | Implements the same protocol in the KDE Connect desktop clipboard plugin | 18 boundary assertions and a repeated offscreen integration test. Physical pairing still needs testing |

**What happens if you copy text while an image is in flight?** The new clipboard event supersedes the pending image. The Android receiver checks again before publishing, so a slow transfer cannot overwrite the newer copy. Reconnecting also requires fresh consent from the receiver.

## Scope and status

- The prototype supports **desktop to Android**. Both ends need compatible changes. Image sync can be disabled independently of text sync.
- Static, non-interlaced PNGs are limited to 8 MiB, 4,096 pixels per edge and 8,388,608 pixels total. See the [packet and validation notes](docs/protocol.md).
- Once enabled, new screenshots may reach every paired device that opted in. Review pairings and use non-sensitive examples for [manual testing](docs/try-it.md).

> **Android beta** · Google Play Protect blocked installation of the separately branded [KDE Connect Plus build](docs/beta.md) with a sensitive-data warning. The signed build has not passed the phone checklist. Keep device protections enabled. This repository contains source patches, tests and the demo. It distributes no APKs or signing keys.

## Reproduce the work

The [development guide](docs/development.md) covers the Android checkout, GSConnect installation and rollback. For a quick local check, run `bash kde-desktop/verify.sh` with Git and a C++20 compiler. On a compatible GNOME installation, `python3 gsconnect/test.py` exercises the sender using temporary copies.

| Upstream base | Contents |
| --- | --- |
| [KDE Connect Android · 46dcdb12](https://invent.kde.org/network/kdeconnect-android/-/tree/46dcdb12b122b3a57d91432c25213378f35d15ce) | [Feature patch, optional branding and build scripts](android/) |
| [GSConnect · v74](https://github.com/GSConnect/gnome-shell-extension-gsconnect/tree/v74) | [Source and installed-layout patches, installer and tests](gsconnect/) |
| [KDE Connect desktop · 7c150e50](https://invent.kde.org/network/kdeconnect-kde/-/tree/7c150e50d4e9bf657d7394649bfacc1aaac79fed) | [Qt patch, fixture and verification script](kde-desktop/) |

## Credits

This is an independent prototype by Youssef Badr built on KDE Connect and GSConnect. The image protocol is a proposal. These patches have not been merged upstream.

I relied heavily on AI for implementation, review, test development and debugging. I tested the development build on my own devices and recorded the demo. The [verification record](docs/testing.md) distinguishes those checks from automated tests and lists outstanding issues.

Original authors retain their copyrights. See each file’s SPDX header and the [license texts](LICENSES/).
