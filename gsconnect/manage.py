#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check, install or reverse the clipboard patch for one user-owned GSConnect 74."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

UUID = "gsconnect@andyholmes.github.io"
EXTENSION = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "gnome-shell/extensions" / UUID
PATCH = Path(__file__).resolve().with_name("gsconnect-74.patch")
# These upstream v74 files are identical in the installed extension.
ORIGINAL = {
    "preferences/device.js": "0574c80dd3b5e78d5b3ba6442893f18390fa6bf41905482e5bcd2de549087cb0",
    "schemas/org.gnome.Shell.Extensions.GSConnect.gschema.xml": "da1f41163f5f50c15153fdb1e170cd9f8acb22423109cd71d43ec83251cf2ef7",
    "service/components/clipboard.js": "a14aed565a98131815654cbeae185b14a68c2d61854dfbf4cd63dac8b5a3f984",
    "service/plugins/clipboard.js": "3c786590d4cb793bfa4ce9bfe11f78f0a2a18edf75fe7714d7c014c99f05d6dd",
    "shell/clipboard.js": "a199ee63d7e520a4738014568b6d5f20f1dafc436e7244e08f39955139b74a5b",
}
FILES = ("schemas/gschemas.compiled", *ORIGINAL)
BACKUP = ".clipboard-png-backup-v74"
PREVIOUS_SERVICES = ({
    "service/components/clipboard.js": "d01ae828e281d163c1e71bd42c10c35bd44d05ad3f6f178f0e7c702417a254de",
    "service/plugins/clipboard.js": "0da3fcc40b1d3bf4e8bf1e76ba79a33cb5c77ef46081c572ff368786a7e9f91f",
}, {
    "service/components/clipboard.js": "197ccf59df37433269d25deaf63f902850defba477c5b20f65e014970126fb03",
    "service/plugins/clipboard.js": "443f8e87945b0e0ba578363b81ee9c20364bb41bfe6d2b72db9e973f87da2a4f",
})


def previous_service(live):
    return next((revision for revision in PREVIOUS_SERVICES
                 if all(live[name] == digest for name, digest in revision.items())), None)


def hashes(root):
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in FILES}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(root):
    require(not root.is_symlink() and root.stat().st_uid == os.getuid(),
            "Expected a user-owned extension directory, not a symlink.")
    metadata = json.loads((root / "metadata.json").read_text())
    require(metadata.get("uuid") == UUID and metadata.get("version") == 74,
            "Expected GSConnect version 74.")
    for name in FILES:
        p = root / name
        require(p.resolve() == p and p.is_file() and p.stat().st_uid == os.getuid(),
                f"Expected a regular user-owned file at {p}.")
    require(not (root / BACKUP).is_symlink(), "Unexpected symlink in backup location.")
    require({p.name for p in (root / "schemas").glob("*.xml")} ==
            {"org.gnome.Shell.Extensions.GSConnect.gschema.xml"} and
            not list((root / "schemas").glob("*.gschema.override")),
            "Unexpected extra settings definitions. Refusing to replace the compiled schema.")


def copy_files(source, target):
    for name in FILES:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, target / name)


def apply(source, target, expected):
    # Check all files before doing any work. Each individual replacement is atomic.
    require(hashes(target) == expected, "Extension changed during preparation. Stopping.")
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        stage = Path(tmp)
        copy_files(source, stage)
        for name in FILES:
            os.replace(stage / name, target / name)
    require(hashes(target) == hashes(source), "Could not verify the installed files.")


def prepare(original, target):
    copy_files(original, target)
    subprocess.run(["git", "apply", "--no-index", "--whitespace=error", str(PATCH)],
                   cwd=target, check=True)
    subprocess.run(["glib-compile-schemas", "--strict", "schemas"], cwd=target, check=True)


def update_service(root, live, backup, saved, previous):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        staged = Path(tmp)
        prepare(backup, staged)
        updated = hashes(staged)
        require(live == {**updated, **previous}, "Unrecognized extension version. No changes made.")
        require(hashes(root) == live, "GSConnect changed during preparation.")
        # Mark both revisions before switching individual files so rollback also
        # works after an interruption at either replacement.
        saved["previous"] = live
        saved["patched"] = updated
        record = staged / "hashes.json"
        record.write_text(json.dumps(saved))
        os.replace(record, backup / "hashes.json")
        for name in previous:
            require(hashes(root)[name] == live[name], "File changed during update. Stopping.")
            os.replace(staged / name, root / name)
        require(hashes(root) == updated, "Could not verify the update. Run rollback.")
    print("GSConnect clipboard service updated. Reload GSConnect to apply.")


def run(command, root):
    root = root.expanduser().absolute()
    validate(root)
    live = hashes(root)
    backup = root / BACKUP
    if backup.exists():
        saved = json.loads((backup / "hashes.json").read_text())
        require(hashes(backup) == saved["original"] and
                all(saved["original"][name] == digest for name, digest in ORIGINAL.items()),
                "Backup does not match the original. Stopping.")
        if command == "rollback":
            for name in FILES:
                require(live[name] in {saved["patched"][name], saved["original"][name],
                        saved.get("previous", {}).get(name)},
                        f"{name} changed since installation. Refusing to overwrite it.")
            apply(backup, root, live)
            shutil.rmtree(backup)
            print("GSConnect 74 restored. Sign out and back in to reload GNOME Shell.")
            return
        require(live == saved["patched"], "Incomplete installation or local changes. Try rollback.")
        previous = previous_service(live)
        if previous:
            if command == "check":
                print("GSConnect 74 earlier image patch detected. Service update available.")
            else:
                update_service(root, live, backup, saved, previous)
            return
        print("GSConnect 74 clipboard patch already installed.")
        return

    require(command != "rollback", "No clipboard patch backup found.")
    for name, digest in ORIGINAL.items():
        require(live[name] == digest, f"{name} differs from GSConnect v74. No changes made.")
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp)
        prepare(root, staged)
        if command == "check":
            print("GSConnect 74 matches. Patch and schema compilation succeeded in a temporary copy.")
            return

        with tempfile.TemporaryDirectory(dir=root) as tmp:
            original = Path(tmp) / "original"
            copy_files(root, original)
            require(hashes(original) == live, "Extension changed during backup. Stopping.")
            (original / "hashes.json").write_text(json.dumps({"original": live, "patched": hashes(staged)}))
            original.rename(backup)
        try:
            apply(staged, root, live)
        except BaseException:
            print("Backup retained. Run rollback to restore the original files.", file=sys.stderr)
            raise
    print("GSConnect patched. Sign out and back in to reload GNOME Shell.")
    print("For the paired device, enable Sharing > Clipboard Sync > To Device and Send PNG Images.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "install", "rollback"])
    parser.add_argument("--extension", type=Path, default=EXTENSION)
    args = parser.parse_args()
    try:
        run(args.command, args.extension)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"GSConnect: {error}")
