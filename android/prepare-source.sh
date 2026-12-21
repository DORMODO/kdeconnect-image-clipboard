#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# In the project this script lives alongside the Android patch.
set -euo pipefail
cd "$(dirname "$0")"
base=46dcdb12b122b3a57d91432c25213378f35d15ce
patch=$PWD/android-clipboard-image.patch
if [[ -e kdeconnect-android ]]; then
    if git -C kdeconnect-android apply --reverse --check "$patch" 2>/dev/null; then
        echo "Existing source already contains the image patch."
        exit 0
    fi
    echo "Found another source tree. Use a clean checkout of this repository to keep your changes safe." >&2
    exit 1
fi
tmp=$(mktemp -d "$PWD/.prepare.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
git clone --no-checkout https://invent.kde.org/network/kdeconnect-android.git "$tmp/android"
# Only change a branch in this brand-new temporary clone. A local mirror can
# already have the feature branch as its default branch.
git -C "$tmp/android" switch -C feature/receive-clipboard-png "$base"
git -C "$tmp/android" apply --check --whitespace=error "$patch"
git -C "$tmp/android" apply "$patch"
mv -T "$tmp/android" kdeconnect-android
echo "Android sources prepared at $base."
