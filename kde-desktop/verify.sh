#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
# Default to offline checks. Native modes use a disposable desktop checkout.
set -euo pipefail
if (( $# > 1 )); then
    echo "Usage: $0 [unpatched-kdeconnect-kde-checkout | --native | --ubuntu]" >&2
    exit 2
fi
here="$(cd -- "$(dirname -- "$0")" && pwd)"
patch="$here/kdeconnect-clipboard-image.patch"
case ${1:-} in
    --native|--ubuntu)
        # Keep compiler output off the laptop's RAM-backed /tmp.
        work="$(mktemp -d "$here/.native-XXXXXXXX")"
        mkdir "$work/tmp"
        export TMPDIR="$work/tmp"
        ;;
    *) work="$(mktemp -d)" ;;
esac
trap 'rm -rf -- "$work"' EXIT

git -C "$work" apply --whitespace=error --include=plugins/clipboard/clipboardimage.h "$patch"
"${CXX:-c++}" -std=c++20 -Wall -Wextra -Werror -I"$work" -x c++ -fsyntax-only - <<'CPP'
#include "plugins/clipboard/clipboardimage.h"
#include <limits>

using namespace ClipboardImage;
constexpr auto MiB = 1024 * 1024;
static_assert(validDimensions(1, 1));
static_assert(validDimensions(3840, 2160));
static_assert(validDimensions(4096, 2048));
static_assert(validDimensions(2048, 4096));
static_assert(!validDimensions(0, 200));
static_assert(!validDimensions(200, -1));
static_assert(!validDimensions(4097, 1));
static_assert(!validDimensions(1, 4097));
static_assert(!validDimensions(4096, 2049));
static_assert(!validDimensions(std::numeric_limits<int>::max(), 4096));
static_assert(validSize(1, 8));
static_assert(validSize(8 * MiB, 8));
static_assert(validSize(8 * MiB, 1'000'000));
static_assert(!validSize(8 * MiB + 1, 1'000'000));
static_assert(!validSize(1, 0));
static_assert(!validSize(-1, 50));
static_assert(!validSize(0, 50));
static_assert(!validSize(2 * MiB + 1, 2));
CPP
echo 'PASS  18 C++ sender limit assertions (no Qt plugin build)'

# Build in a fresh directory. Never install a daemon or use the live clipboard.
build_native() {
    local rev=7c150e50d4e9bf657d7394649bfacc1aaac79fed
    local src="$work/src" build="$work/build"
    git init -q "$src"
    git -C "$src" fetch --depth=1 https://invent.kde.org/network/kdeconnect-kde.git "$rev" ||
        git -C "$src" fetch --depth=1 https://github.com/KDE/kdeconnect-kde.git "$rev"
    git -C "$src" checkout -q --detach "$rev"
    git -C "$src" apply --check --whitespace=error "$patch"
    git -C "$src" apply --whitespace=error "$patch"

    if [[ $1 == --ubuntu ]]; then
        install_build_dependencies
    fi
    # Ubuntu 26.10 has libei 1.5. Only the unrelated mousepad requires 1.6.
    if ! pkg-config --atleast-version=1.6 libei-1.0; then
        echo 'Excluding mousepad in the disposable checkout (libei < 1.6)'
        sed -i '/^add_subdirectory(mousepad)$/d' "$src/plugins/CMakeLists.txt"
    fi
    cmake -S "$src" -B "$build" -G Ninja -DBUILD_TESTING=ON \
        -DWITH_X11=OFF -DWITH_PULSEAUDIO=OFF -DBLUETOOTH_ENABLED=OFF \
        -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
    cmake --build "$build" --target kdeconnectd clipboardimagetest --parallel 2
    mkdir -p "$work/home" "$work/runtime"
    chmod 700 "$work/runtime"
    (
        export HOME="$work/home" XDG_RUNTIME_DIR="$work/runtime"
        unset XDG_CONFIG_HOME XDG_DATA_HOME XDG_CACHE_HOME DISPLAY WAYLAND_DISPLAY
        export QT_QPA_PLATFORM=offscreen QT_PLUGIN_PATH="$build/bin"
        dbus-run-session -- ctest --test-dir "$build" -R '^clipboardimagetest$' \
            --no-tests=error --timeout 90 --output-on-failure --verbose | tee "$work/ctest.log"
        grep -Eq 'PASS +: ClipboardImageTest::testImageTransfer\(' "$work/ctest.log" || {
            echo 'Native clipboard transfer test did not run to completion.' >&2
            exit 1
        }
    )
}

install_build_dependencies() {
    local packages=(
        build-essential cmake ninja-build extra-cmake-modules git pkg-config gettext dbus-daemon
        qt6-base-dev qt6-base-private-dev qt6-declarative-dev qt6-multimedia-dev
        qt6-wayland-dev qt6-wayland-private-dev qml6-module-qtquick-particles
        libwayland-dev wayland-protocols libxkbcommon-dev libdbus-1-dev libssl-dev libei-dev
        libkirigami-dev kirigami-addons-dev libkf6qqc2desktopstyle-dev
        libkf6package-dev libkf6solid-dev libkf6statusnotifieritem-dev libkf6i18n-dev
        libkf6dbusaddons-dev libkf6iconthemes-dev libkf6notifications-dev libkf6kio-dev
        libkf6colorscheme-dev libkf6service-dev libkf6people-dev libkf6windowsystem-dev
        libkf6guiaddons-dev libkf6crash-dev libkf6itemmodels-dev libkf6widgetsaddons-dev
    )
    sudo apt-get --no-remove --no-install-recommends install "${packages[@]}"
}

case ${1:-} in
    --native|--ubuntu) build_native "$1" ;;
    "") ;;
    *)
        git -C "$1" apply --check --whitespace=error "$patch"
        echo 'PASS  patch applies to the supplied source tree'
        ;;
esac
