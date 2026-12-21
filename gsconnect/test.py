#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise both patches in temporary copies, without a real clipboard or device."""

import argparse
from contextlib import redirect_stdout
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from manage import BACKUP, EXTENSION, FILES, ORIGINAL, PATCH, copy_files, hashes, previous_service, run as manage


def run(command, root):
    with redirect_stdout(None):
        manage(command, root)


def fails(command, root):
    try:
        run(command, root)
    except ValueError:
        return
    raise AssertionError(f"{command} should refuse a conflicting file")


def check_upstream(base, original, installed):
    def path(name):
        if name.startswith("schemas/"):
            return base / "data" / Path(name).name
        return base / "src" / name
    for name in ORIGINAL:
        path(name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / name, path(name))
    patch = PATCH.with_name("gsconnect-74-upstream.patch")
    subprocess.run(["git", "apply", "--no-index", "--whitespace=error", str(patch)],
                   cwd=base, check=True)
    for name in ORIGINAL:
        assert path(name).read_bytes() == (installed / name).read_bytes()
    print("PASS upstream v74 and installed v74 patches produce identical sources.", flush=True)


def test_sender(original, root):
    # Use the real GSConnect plugin lifecycle, packet class and transfer class.
    for name in ["config.js", "service/core.js", "service/plugin.js", "service/utils/dbus.js"]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / name, root / name)
    (root / "service/device.js").write_text("export default {};")
    (root / "service/components/index.js").write_text(
        "export const acquire = () => globalThis.fakeClipboard; export const release = () => null;")
    (root / "service/plugins/index.js").write_text("export default {};")
    # Extract only the menu, so its real Gio model and actions can be tested headlessly.
    panel = subprocess.check_output([
        "gresource", "extract", str(original / "org.gnome.Shell.Extensions.GSConnect.gresource"),
        "/org/gnome/Shell/Extensions/GSConnect/ui/preferences-device-panel.ui",
    ])
    menu = ET.fromstring(panel).find("menu[@id='clipboard-sync-menu']")
    (root / "menu.ui").write_bytes(b"<interface>" + ET.tostring(menu) + b"</interface>")
    preferences = (root / "preferences/device.js").read_text()
    actions = preferences.split("settings = this.pluginSettings('clipboard');", 1)[1].split(
        "settings = this.pluginSettings('contacts');", 1)[0]
    (root / "setup-menu.js").write_text("export function setup(settings, _) {" + actions + "}")
    shutil.copy2(Path(__file__).with_name("sender-test.js"), root)
    env = dict(os.environ, GSETTINGS_BACKEND="memory", DBUS_SESSION_BUS_ADDRESS="disabled:",
               WAYLAND_DISPLAY="", DISPLAY="", G_DEBUG="fatal-criticals")
    if env.get("CLIPBOARD_TEST_OUT"):
        output = Path(env["CLIPBOARD_TEST_OUT"]).resolve()
        output.mkdir(parents=True, exist_ok=True)
        env["CLIPBOARD_TEST_OUT"] = str(output)
    mutter = sorted(Path("/usr/lib").glob("*/mutter-*/Meta-*.typelib"))
    if mutter:
        for key in ["GI_TYPELIB_PATH", "LD_LIBRARY_PATH"]:
            env[key] = os.pathsep.join(filter(None, [str(mutter[-1].parent), env.get(key)]))
    subprocess.run(["gjs", "-m", "sender-test.js"], cwd=root, env=env, check=True, timeout=45)


def main(extension):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        original = extension
        if (extension / BACKUP).exists():
            # Verify both the active extension and its backup before using either.
            # Do not restore the user's extension, even temporarily.
            run("check", extension)
            original = base / "original"
            copy_files(extension / BACKUP, original)
            for name in ["metadata.json", "config.js", "service/core.js", "service/plugin.js",
                         "service/utils/dbus.js", "org.gnome.Shell.Extensions.GSConnect.gresource"]:
                (original / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(extension / name, original / name)
        root = base / "GSConnect test copy"
        copy_files(original, root)
        shutil.copy2(original / "metadata.json", root / "metadata.json")
        before = hashes(root)
        run("check", root)
        assert hashes(root) == before and not (root / BACKUP).exists()
        run("install", root)
        assert all(hashes(root)[key] != before[key] for key in FILES)
        if original != extension:
            live = hashes(extension)
            previous = previous_service(live)
            if previous:
                assert live == {**hashes(root), **previous}
                upgrade = base / "upgrade"
                copy_files(extension, upgrade)
                shutil.copy2(extension / "metadata.json", upgrade / "metadata.json")
                shutil.copytree(extension / BACKUP, upgrade / BACKUP)
                run("install", upgrade)
                assert hashes(root) == hashes(upgrade)
                run("rollback", upgrade)
                assert hashes(upgrade) == before
                print("PASS update of both service files from the installed revision and rollback in a copy.")
            else:
                assert hashes(root) == live, "Active patch differs from this kit"
        run("install", root)
        check_upstream(base / "upstream", original, root)
        test_sender(original, root)
        target = root / "shell/clipboard.js"
        patched = target.read_bytes()
        target.write_bytes(patched + b"// unrelated edit\n")
        fails("rollback", root)
        target.write_bytes(patched)
        run("rollback", root)
        assert hashes(root) == before and not (root / BACKUP).exists()
        target.write_bytes(b"// local edits\n")
        fails("install", root)
        assert not (root / BACKUP).exists()
        print("PASS temporary install, idempotency, conflict protection and byte-for-byte rollback.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extension", type=Path, default=EXTENSION)
    main(parser.parse_args().extension)
