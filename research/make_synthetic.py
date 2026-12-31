#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Make a small pair of file trees, old and new, to try the tools on. "base" is
identical in both and older than --since; "apps" and "Developer" are rebuilt:
newer dates, and some of their files differ. Random data, no meaning."""
import argparse
import os
import random

BASE_TIME, BUILD_TIME = 1700000000, 1800000000


def write(path, data, mtime):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    os.utime(path, (mtime, mtime))


def blob(rng, n, binary=True):
    """compresses to roughly half"""
    words = [rng.randbytes(8).hex().encode() for _ in range(64)]
    out = bytearray(b"\0\0\0\0" if binary else b"")
    while len(out) < n:
        out += rng.choice(words) if rng.random() < 0.5 else rng.randbytes(8)
    return bytes(out[:n])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", help="directory to create, gets old/ and new/")
    p.add_argument("--scale", type=int, default=1, help="size factor (1 = about 14 MB)")
    a = p.parse_args()
    rng = random.Random(7)
    plan = []  # (path, size, rebuilt, differs, grows)
    for i in range(12):
        for j in range(8):
            plan.append(("base/pkg%02d/file%d" % (i, j), 80000, False, False, 0))
    for i in range(6):
        for j in range(5):
            plan.append(("apps/App%d/res/file%d" % (i, j), 60000, True, j == 0, 0))
    for i in range(20):
        plan.append(("Developer/src/file%02d.c" % i, 30000, True, i % 7 == 3, 5000 if i == 3 else 0))
    for path, size, rebuilt, differs, grows in plan:
        data = blob(rng, size * a.scale, not path.endswith(".c"))
        write(os.path.join(a.out, "old", path), data, BUILD_TIME - 1000 if rebuilt else BASE_TIME)
        if differs:
            data = blob(rng, size * a.scale + grows, not path.endswith(".c"))
        write(os.path.join(a.out, "new", path), data, BUILD_TIME + 1000 if rebuilt else BASE_TIME)
    print("wrote %s/old and %s/new; files newer than %d are rebuilt"
          % (a.out, a.out, BUILD_TIME - 2000))


if __name__ == "__main__":
    main()
