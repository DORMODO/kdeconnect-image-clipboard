#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-check}" in
    check|install|rollback) ;;
    *) echo 'Usage: bash desktop.sh [check|install|rollback]' >&2; exit 2 ;;
esac
if (( EUID == 0 )); then echo 'Run as your desktop user without sudo.' >&2; exit 1; fi
for tool in python3 git glib-compile-schemas; do
    command -v "$tool" >/dev/null || { echo "Missing: $tool" >&2; exit 1; }
done
manager=gsconnect/manage.py
if [[ ! -f $manager ]]; then manager=project/gsconnect/manage.py; fi
exec python3 -B "$manager" "${1:-check}"
