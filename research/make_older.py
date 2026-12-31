#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Make up an older version of a file tree, to try layouts when only one build is
at hand. Files that the build rewrites (newer than --since, or listed) are
changed, all others stay as they are, dates included:

  git pack files      a few ranges replaced (most objects stay)
  other binary files  one byte in every 700 flipped (no 2 KiB stay the same)
  text files          a few bytes in the middle replaced

With --sizes (JSON from "compare_files.py --json" of a real older build) each
file gets the size it really had. This is a guess about the changes, not a
measurement: check it against a pair of real builds when you have one."""
import argparse
import json
import os
import random
import shutil


def older(path, data, size, rng):
    b = bytearray(data)
    if path.endswith(".pack"):
        for _ in range(max(1, len(b) // 2000000)):
            if b:
                i = rng.randrange(len(b))
                n = min(30000, len(b) - i, max(64, len(b) // 20))
                b[i:i + n] = rng.randbytes(n)
    elif b"\0" in data[:4096]:
        for i in range(0, len(b), 700):
            b[i] ^= 1
    elif b:
        i = len(b) // 2
        b[i:i + 40] = b"x" * len(b[i:i + 40])
    if size < len(b):
        cut = min(len(b) // 3, size)
        del b[cut:cut + len(b) - size]
    elif size > len(b):
        b += rng.randbytes(size - len(b))
    return bytes(b)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("new", help="directory with the newer tree")
    p.add_argument("out", help="directory to create")
    p.add_argument("--since", type=int, help="files modified after this time are changed")
    p.add_argument("--changed-list", help="file with the paths that changed, one per line")
    p.add_argument("--sizes", help="JSON of the older build: path -> {size}")
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    if (a.since is None) == (a.changed_list is None):
        p.error("give one of --since and --changed-list")
    listed = set(open(a.changed_list).read().splitlines()) if a.changed_list else None
    sizes = json.load(open(a.sizes)) if a.sizes else {}
    rng = random.Random(a.seed)
    shutil.copytree(a.new, a.out, symlinks=True, copy_function=shutil.copy2)
    count = total = 0
    for base, _, files in os.walk(a.out):
        for name in sorted(files):
            full = os.path.join(base, name)
            rel = full[len(a.out.rstrip("/")):]
            s = os.lstat(full)
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            if not (rel in listed if listed is not None else s.st_mtime > a.since):
                continue
            with open(full, "rb") as f:
                data = f.read()
            data = older(rel, data, sizes.get(rel, {}).get("size", len(data)), rng)
            mode = s.st_mode & 0o7777
            os.chmod(full, mode | 0o200)
            with open(full, "wb") as f:
                f.write(data)
            os.chmod(full, mode)
            os.utime(full, (s.st_atime, s.st_mtime))
            count += 1
            total += len(data)
    print("changed %d files, %.3f MB, in %s" % (count, total / 1e6, a.out))


if __name__ == "__main__":
    main()
