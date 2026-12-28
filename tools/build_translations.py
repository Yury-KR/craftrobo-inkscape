"""Compile locale/*/LC_MESSAGES/craftrobo.po to .mo and check that nothing is missing.

Usage: python tools/build_translations.py
"""
import ast
import pathlib
import struct
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent


def source_strings():
    """All translatable strings of the dialog and of the program."""
    found = set()
    for node in ast.walk(ast.parse((ROOT / "craftrobo.py").read_text("utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_":
            found.add(ast.literal_eval(node.args[0]))
    for elem in ET.parse(ROOT / "craftrobo.inx").iter():
        tag = elem.tag.split("}")[-1]
        if tag in ("name", "label", "option"):
            found.add(elem.text.strip())
        if tag == "submenu":
            found.add(elem.get("name"))
        if elem.get("gui-text"):
            found.add(elem.get("gui-text"))
    return found


def read_po(path):
    entries, current = [], None
    for line in path.read_text("utf-8").splitlines():
        if line.startswith("msgid "):
            entries.append({"id": "", "str": ""})
            current = "id"
        elif line.startswith("msgstr "):
            current = "str"
        elif not line.startswith('"'):
            continue
        entries[-1][current] += ast.literal_eval(line[line.index('"'):])
    return {e["id"]: e["str"] for e in entries}


def write_mo(path, catalog):
    keys = sorted(catalog, key=lambda k: k.encode())
    start = 28 + 16 * len(keys)
    tables, blob = [], b""
    for texts in (keys, [catalog[k] for k in keys]):
        for text in texts:
            raw = text.encode()
            tables += [len(raw), start + len(blob)]
            blob += raw + b"\0"
    head = struct.pack("<7I", 0x950412DE, 0, len(keys), 28, 28 + 8 * len(keys), 0, start)
    path.write_bytes(head + struct.pack(f"<{len(tables)}I", *tables) + blob)


failed = False
for po in ROOT.glob("locale/*/LC_MESSAGES/craftrobo.po"):
    catalog, wanted = read_po(po), source_strings()
    missing = {s for s in wanted if not catalog.get(s)}
    unused = set(catalog) - wanted - {""}
    for title, items in (("missing", missing), ("unused", unused)):
        for item in sorted(items):
            print(f"{po.relative_to(ROOT)}: {title}: {item!r}")
            failed = True
    write_mo(po.with_suffix(".mo"), catalog)
    print(f"{po.relative_to(ROOT)}: {len(catalog) - 1} strings")
sys.exit(failed)
