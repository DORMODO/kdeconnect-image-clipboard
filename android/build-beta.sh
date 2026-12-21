#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
cd "${1:?Supply the path to the prepared KDE Connect Plus source}"
[[ -f build.gradle.kts ]] && grep -Fq 'applicationId = "io.github.dormodo.clipboardbridge"' build.gradle.kts || {
    echo "Expected the separate KDE Connect Plus source." >&2
    exit 1
}
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
log="$PWD/build-plus.log"
bash ./gradlew --no-daemon --no-parallel --max-workers=2 --console=plain -Pci \
    '-Dorg.gradle.jvmargs=-Xmx2048m -XX:ActiveProcessorCount=2' \
    -Pkotlin.compiler.execution.strategy=in-process \
    testDebugUnitTest assembleRelease 2>&1 | tee "$log"
bash "$here/sign-beta.sh" "$PWD"
