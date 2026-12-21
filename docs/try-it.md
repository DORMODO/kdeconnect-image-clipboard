# Testing with a second person

The demo shows a modified desktop sender paired to a modified Android receiver. Installing a phone app alone will not add support to a stock desktop.

## Compatibility

- The tested combination is GNOME 51 on Ubuntu 26.10, a user-installed GSConnect 74 and a Samsung Galaxy A52.
- Only use the GSConnect installer if its check passes. It verifies expected files before writing changes. Do not force it against a newer version.
- The Qt sender passed offscreen tests. It has not been tested with a phone. Do not replace a working GSConnect setup to try it.
- Other platforms, such as Windows, macOS and iOS, have no device test results here.

## Before testing

Use a trusted pair of devices and non-sensitive examples. Check the other paired devices first. Automatic text or image sync may send new clipboard content to more than one enabled peer. An update to the desktop extension may replace the modified files.

Use a separate application ID and a private, backed-up release key for any distributable Android build. Keep private keys and passwords outside version control. Include the exact build source, change history, build instructions, license and dependency notices with the binary. A prototype signed with the public development key should stay on a test device.

## Five-minute test

1. Pair the intended devices. Confirm text sync with a harmless phrase.
2. Enable sending images on the desktop. Verify that images do not arrive while image reception is disabled on the phone.
3. Enable reception. Take a fresh screenshot and paste it into a blank note. Copy a different PNG from Firefox and paste again.
4. Copy an image followed immediately by text. Check that the latest clipboard content wins.
5. Turn off image reception and verify text still works. Disable all automatic sharing on the test pairing when finished.

To restore the GSConnect extension, run `python3 gsconnect/manage.py rollback` from the project root while the matching backup is available, then log out and back in. If the check reports a conflict, stop before replacing unrelated local changes.
