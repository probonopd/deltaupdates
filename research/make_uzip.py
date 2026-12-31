#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Write an image in mkuzip's format with zstd clusters, for experiments where
mkuzip does not exist. Do not ship its output: it has not been checked with the
kernel's uzip driver."""
import argparse
import hashlib
import struct

import zstandard

import imagelib as il


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image")
    p.add_argument("out")
    p.add_argument("-s", "--cluster", default="1044480")
    p.add_argument("-C", "--level", type=int, default=19)
    p.add_argument("-d", "--dedup", action="store_true")
    a = p.parse_args()
    size = il.parse_size(a.cluster)
    r = il.MapReader(a.image)
    count = (r.size + size - 1) // size
    head = b"#!/bin/sh\n# zstd uzip written by make_uzip.py\n".ljust(128, b"\0")
    z = zstandard.ZstdCompressor(level=a.level)
    toc, seen = [], {}
    with open(a.out, "wb") as f:
        f.write(head + struct.pack(">II", size, count))
        f.write(bytes(8 * (count + 1)))
        for i in range(count):
            c = bytes(r.read(i * size, size))
            c += bytes(size - len(c))
            key = hashlib.sha256(c).digest()
            if c.count(0) == size:
                toc.append(f.tell())
            elif a.dedup and key in seen:
                toc.append(seen[key])
            else:
                seen[key] = f.tell()
                toc.append(f.tell())
                f.write(z.compress(c))
        toc.append(f.tell())
        f.write(bytes(-f.tell() % 512))
        f.seek(136)
        f.write(struct.pack(">%dQ" % len(toc), *toc))


if __name__ == "__main__":
    main()
