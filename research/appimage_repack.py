#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Repack two versions of a type-2 AppImage with other squashfs settings and run
a real zsync update from the old to the new one, for each setting. Prints one
JSON line per setting. The AppImages are read, never run.

A setting is comp[:level][:block][:nofrag], e.g. zstd:15:128K, gzip:9:1M,
xz:128K, zstd:22:1M:nofrag, or "asis" for the files as published. Needs
squashfs-tools, zsync and zsyncmake."""
import argparse
import json
import os
import shutil
import struct
import subprocess
import tempfile

from zsync_measure import measure

COMPRESSORS = {1: "gzip", 2: "lzma", 3: "lzo", 4: "xz", 5: "lz4", 6: "zstd"}


def info(path):
    """Where the squashfs starts in an AppImage, and how it was packed."""
    with open(path, "rb") as f:
        head = f.read(64)
        if head[:6] != b"\x7fELF\x02\x01":
            raise ValueError("%s: not a 64-bit little-endian ELF" % path)
        shoff = struct.unpack_from("<Q", head, 40)[0]
        entsize, num = struct.unpack_from("<HH", head, 58)
        offset = shoff + entsize * num
        f.seek(offset)
        sb = f.read(96)
    if sb[:4] != b"hsqs":
        raise ValueError("%s: no squashfs after the runtime (DwarFS?)" % path)
    block, _, comp = struct.unpack_from("<IIH", sb, 12)
    return {"offset": offset, "comp": COMPRESSORS.get(comp, str(comp)), "block": block}


def options(setting):
    """'zstd:15:128K' -> mksquashfs arguments"""
    comp, *rest = setting.split(":")
    args = ["-comp", comp]
    for word in rest:
        if word == "nofrag":
            args.append("-no-fragments")
        elif word[-1] in "KM":
            args += ["-b", word]
        else:
            args += ["-Xcompression-level", str(int(word))]
    return args


def extract(path, directory):
    offset = info(path)["offset"]
    root = os.path.join(directory, "root")
    subprocess.run(["unsquashfs", "-no-progress", "-o", str(offset), "-d", root, path],
                   check=True, capture_output=True)
    with open(path, "rb") as f, open(os.path.join(directory, "runtime"), "wb") as out:
        out.write(f.read(offset))


def repack(directory, setting, out):
    squash = out + ".sqfs"
    subprocess.run(["mksquashfs", os.path.join(directory, "root"), squash, "-noappend",
                    "-no-progress", "-root-owned", *options(setting)],
                   check=True, capture_output=True)
    with open(out, "wb") as o:
        for part in (os.path.join(directory, "runtime"), squash):
            with open(part, "rb") as i:
                shutil.copyfileobj(i, o, 1 << 22)
    os.remove(squash)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("-s", "--settings", default="asis,zstd:15:128K,zstd:15:1M,zstd:22:128K",
                   help="comma-separated (default: %(default)s)")
    p.add_argument("-b", "--block", type=int, help="zsync block size (default: zsyncmake's)")
    p.add_argument("-w", "--workdir", help="needs room for both trees and both images")
    a = p.parse_args()
    with tempfile.TemporaryDirectory(dir=a.workdir) as work:
        sides = {"old": a.old, "new": a.new}
        settings = a.settings.split(",")
        if any(s != "asis" for s in settings):
            for side, path in sides.items():
                os.mkdir(os.path.join(work, side))
                extract(path, os.path.join(work, side))
        for setting in settings:
            images = dict(sides)
            if setting != "asis":
                for side in sides:
                    images[side] = os.path.join(work, side + ".AppImage")
                    repack(os.path.join(work, side), setting, images[side])
            result = measure(images["old"], images["new"], a.block, work)
            result["setting"] = setting
            print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
