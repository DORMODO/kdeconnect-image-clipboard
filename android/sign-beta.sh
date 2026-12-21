#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
umask 077
cd "${1:?Supply the path to the built KDE Connect Plus source}"
sdk="${ANDROID_HOME:-$HOME/Android/Sdk}/build-tools/36.0.0"
artifacts=(build/outputs/apk/release/*-unsigned.apk)
[[ ${#artifacts[@]} == 1 && -s ${artifacts[0]} ]] || { echo 'Expected one unsigned release APK.' >&2; exit 1; }
apk=${artifacts[0]}
badging=$("$sdk/aapt" dump badging "$apk")
grep -Fq "package: name='io.github.dormodo.clipboardbridge' versionCode='2' versionName='1.37.6-image.1'" <<<"$badging"
grep -Fq "application-label:'KDE Connect Plus'" <<<"$badging"
if grep -q 'application-debuggable' <<<"$badging"; then echo 'Debug APK rejected.' >&2; exit 1; fi
"$sdk/zipalign" -c 4 "$apk"
# Keep the existing private signing identity across the launcher rename.
dir="$HOME/.local/share/clipboard-bridge-signing"
key="$dir/clipboard-bridge.p12"
[[ ! -L "$dir" && ! -L "$key" ]] || exit 1
mkdir -p "$dir"
chmod 700 "$dir"
if [[ ${PLUS_UPDATE_ONLY:-0} == 1 && ( ! -s "$key" || ! -s "$dir/certificate.sha256" ) ]]; then
    echo 'Restore the existing signing key and certificate fingerprint from backup.' >&2
    exit 1
fi
if [[ ! -e "$key" ]]; then
    [[ ! -e "$dir/certificate.sha256" ]] || { echo 'Restore your existing key from backup.' >&2; exit 1; }
    echo "New signing key. Pick a strong password, save it privately and repeat it when asked."
    keytool -genkeypair -keyalg RSA -keysize 3072 -validity 10000 -storetype PKCS12 \
        -keystore "$key" -alias clipboard-bridge -dname "CN=KDE Connect Plus"
fi
echo "Enter your existing signing key password to sign KDE Connect Plus."
out="$PWD/build/plus"
mkdir -p "$out"
tmp=$(mktemp -d "$out/.sign.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
name=KDE-Connect-Plus-1.37.6-image.1.apk
"$sdk/apksigner" sign --ks "$key" --ks-key-alias clipboard-bridge --v4-signing-enabled false --out "$tmp/$name" "$apk"
"$sdk/apksigner" verify --verbose --print-certs "$tmp/$name" > "$tmp/verification.txt"
"$sdk/zipalign" -c 4 "$tmp/$name"
awk '/^Signer #1 certificate SHA-256 digest:/ {print $NF}' "$tmp/verification.txt" > "$tmp/certificate.sha256"
grep -Exq '[0-9a-fA-F]{64}' "$tmp/certificate.sha256"
if [[ -f "$dir/certificate.sha256" ]]; then
    cmp "$tmp/certificate.sha256" "$dir/certificate.sha256"
else
    cp "$tmp/certificate.sha256" "$dir/"
fi
mv "$tmp/verification.txt" "$tmp/certificate.sha256" "$out/"
mv "$tmp/$name" "$out/"
echo "Verified signed APK saved at $out/$name"
echo "Back up $key privately. Do not share it."
