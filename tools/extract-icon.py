#!/usr/bin/env python3
"""Extract the application icon from a Windows PE file into a hicolor icon tree.

Usage: extract-icon.py <winisd.exe> <icon-root>

Writes <icon-root>/<N>x<N>/apps/winisd.png for every size embedded in the file.
Requires Pillow (python3-pil).
"""
import io
import os
import struct
import sys

from PIL import Image


def pe_resources(path):
    data = open(path, "rb").read()
    lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    if data[lfanew:lfanew + 4] != b"PE\0\0":
        raise ValueError("not a PE file")

    coff = lfanew + 4
    nsec = struct.unpack_from("<H", data, coff + 2)[0]
    opt_size = struct.unpack_from("<H", data, coff + 16)[0]
    opt = coff + 20
    magic = struct.unpack_from("<H", data, opt)[0]
    dirs = opt + (96 if magic == 0x10B else 112)
    res_rva = struct.unpack_from("<I", data, dirs + 2 * 8)[0]

    sections = []
    sec_off = opt + opt_size
    for i in range(nsec):
        off = sec_off + i * 40
        vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", data, off + 8)
        sections.append((vaddr, max(vsize, rawsize), rawptr, rawsize))

    def rva_to_off(rva):
        for vaddr, size, rawptr, rawsize in sections:
            if vaddr <= rva < vaddr + size:
                return rawptr + (rva - vaddr)
        raise ValueError("RVA not mapped: 0x%x" % rva)

    base = rva_to_off(res_rva)

    def walk(dir_off, level, path=()):
        found = []
        named, ids = struct.unpack_from("<HH", data, base + dir_off + 12)
        for i in range(named + ids):
            off = base + dir_off + 16 + i * 8
            name_id, sub = struct.unpack_from("<II", data, off)
            if name_id & 0x80000000:
                continue
            if level < 2:
                found += walk(sub & 0x7FFFFFFF, level + 1, path + (name_id,))
            else:
                data_rva, size = struct.unpack_from("<II", data, base + sub)
                found.append((path + (name_id,), rva_to_off(data_rva), size))
        return found

    return data, walk(0, 0)


def build_ico_from_group(data, group_off, icons):
    count = struct.unpack_from("<H", data, group_off + 4)[0]
    items = []
    for i in range(count):
        w, h, colors, _, planes, bits, size, icon_id = struct.unpack_from(
            "<BBBBHHIH", data, group_off + 6 + i * 14)
        if icon_id in icons:
            _, off, _ = icons[icon_id]
            items.append((w, h, colors, planes, bits, off, size))

    header = struct.pack("<HHH", 0, 1, len(items))
    entries = b""
    payload = b""
    offset = 6 + 16 * len(items)
    for w, h, colors, planes, bits, off, size in items:
        entries += struct.pack("<BBBBHHII", w, h, colors, 0, planes, bits, size, offset)
        payload += data[off:off + size]
        offset += size
    return header + entries + payload


def build_ico_from_icons(data, icons):
    """Build an ICO when the PE has no RT_GROUP_ICON, reading each DIB header."""
    items = []
    for _, (_, off, size) in sorted(icons.items()):
        if data[off:off + 8] == b"\x89PNG\r\n\x1a\n":
            raise ValueError("PNG-compressed icons are not supported")
        width, height = struct.unpack_from("<ii", data, off + 4)
        planes, bits = struct.unpack_from("<HH", data, off + 12)
        width = 0 if width >= 256 else width
        height = height // 2
        height = 0 if height >= 256 else height
        items.append((width, height, planes, bits, off, size))

    header = struct.pack("<HHH", 0, 1, len(items))
    entries = b""
    payload = b""
    offset = 6 + 16 * len(items)
    for w, h, planes, bits, off, size in items:
        entries += struct.pack("<BBBBHHII", w, h, 0, 0, planes, bits, size, offset)
        payload += data[off:off + size]
        offset += size
    return header + entries + payload


def ico_sizes(ico):
    count = struct.unpack_from("<H", ico, 4)[0]
    return sorted({ico[6 + i * 16] or 256 for i in range(count)})


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: extract-icon.py <winisd.exe> <icon-root>")
    exe, icon_root = sys.argv[1], sys.argv[2]

    data, resources = pe_resources(exe)
    groups = [r for r in resources if r[0][0] == 14]
    icons = {}
    for path, off, size in resources:
        if path[0] == 3:
            icons[path[1]] = (path, off, size)
    if groups:
        ico = build_ico_from_group(data, groups[0][1], icons)
    elif icons:
        ico = build_ico_from_icons(data, icons)
    else:
        sys.exit("no icon resources found in %s" % exe)

    for size in ico_sizes(ico):
        image = Image.open(io.BytesIO(ico))
        image.size = (size, size)
        image.load()
        target = os.path.join(icon_root, "%dx%d" % (size, size), "apps")
        os.makedirs(target, exist_ok=True)
        image.save(os.path.join(target, "winisd.png"))
        print("icon: %dx%d" % (size, size))


if __name__ == "__main__":
    main()
