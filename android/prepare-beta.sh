#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Build a separate, reproducible tree without copying any local credentials.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=46dcdb12b122b3a57d91432c25213378f35d15ce
destination=${1:?Supply a new destination directory}
checkout=${2:-"$here/kdeconnect-android"}
if [[ -e "$destination" || -L "$destination" ]]; then
    echo "Choose a new path. Existing files will be left alone." >&2
    exit 1
fi
git -C "$checkout" cat-file -e "$base^{commit}"
tmp=$(mktemp -d -- "$(dirname "$destination")/.bridge.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
git -C "$checkout" archive "$base" | tar --exclude=debug.keystore -xC "$tmp"
(
    cd "$tmp"
    for patch in android-clipboard-image.patch kde-connect-plus.patch; do
        git apply --no-index --whitespace=error "$here/$patch"
    done
    test ! -e debug.keystore
)
mv -T -- "$tmp" "$destination"
echo "Prepared KDE Connect Plus in $destination"
