#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""Optional real Qt 6 codec check. No KDE session or real clipboard is accessed."""
import argparse
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QT_VERSION_STR
from PyQt6.QtGui import QImage

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", nargs="?", type=Path, help="save the synthetic RGBA image to a new PNG file")
args = parser.parse_args()

for fmt in (QImage.Format.Format_RGB32, QImage.Format.Format_Indexed8, QImage.Format.Format_ARGB32):
    image = QImage(32, 16, fmt)
    if fmt == QImage.Format.Format_Indexed8:
        image.setColorTable([0xFF0033FF, 0xFFAA5500])
        image.fill(1)
        image.setPixel(0, 0, 0)
    else:
        image.fill(0x8030B990)
        image.setPixel(0, 0, 0xFF104FA0)
    image.setText("Title", "do-not-send")

    # Exercise the Qt APIs used in the patch, including the pixel-only view.
    pixels = QImage(image.constBits(), image.width(), image.height(), image.bytesPerLine(), image.format())
    if image.colorCount():
        pixels.setColorTable(image.colorTable())
    encoded = QBuffer()
    assert encoded.open(QIODevice.OpenModeFlag.WriteOnly)
    assert pixels.save(encoded, "PNG")
    encoded.close()
    payload = QBuffer()
    payload.setData(encoded.data())
    assert payload.open(QIODevice.OpenModeFlag.ReadOnly)
    png = bytes(payload.readAll())
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and png[28] == 0 and b"do-not-send" not in png
    restored = QImage.fromData(png, "PNG")
    assert restored.size() == image.size() and not restored.textKeys()
    for y in range(image.height()):
        for x in range(image.width()):
            assert restored.pixel(x, y) == image.pixel(x, y)
    print(f"PASS  Qt {QT_VERSION_STR} {fmt.name}, {len(png)} bytes")
    if args.output and fmt == QImage.Format.Format_ARGB32:
        with args.output.open("xb") as output:
            output.write(png)
