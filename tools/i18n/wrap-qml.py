#!/usr/bin/env python3
"""One-off helper: wrap user-visible string literals in QML files in qsTr().
Skips icons, ids, colours, URLs, comparisons and brand names. Review the diff!"""
import re, sys

SKIP_KEYS = re.compile(r'\b(icon(\.name)?|source|id|font\.family|color|objectName|role|state|name\s*:\s*"[a-z]|textRole|valueRole)\s*:\s*$')
BRANDS = {"Kiwi Linux", "Kiwi Welcome", "Kiwi Orchard", "Orchard", "Debian", "Flathub", "Flatpak", "GRUB",
          "systemd-boot", "Btrfs", "ext4", "Kinstaller", "kiwiinstall", "LUKS", "UEFI", "BIOS"}
LIT = re.compile(r'"((?:[^"\\]|\\.)*)"')

def visible(s):
    if not s or s in BRANDS or s.startswith(("#", "image:", "qrc:", "file:", "http")):
        return False
    if re.fullmatch(r"[a-z0-9_.\-/]+", s):          # identifiers, icon names, ids
        return False
    return bool(re.search(r"[A-Za-z]{2,}", s))

for path in sys.argv[1:]:
    out = []
    for line in open(path, encoding="utf-8"):
        if line.lstrip().startswith(("import ", "//")):
            out.append(line); continue
        res, pos = "", 0
        for m in LIT.finditer(line):
            before = line[:m.start()]
            prev = before.rstrip()
            wrap = (visible(m.group(1)) and not prev.endswith(("qsTr(", "===", "!==", "==", "!=", "["))
                    and not SKIP_KEYS.search(before) and "artDir" not in prev[-12:])
            res += line[pos:m.start()] + (f'qsTr({m.group(0)})' if wrap else m.group(0))
            pos = m.end()
        out.append(res + line[pos:])
    open(path, "w", encoding="utf-8").write("".join(out))
