#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""What a cluster size and zstd level cost: compressed size of the whole image
(estimated from samples) and the time to decompress one cluster. Takes a file
system image, a uzip image or an ISO with one inside. Needs zstandard."""
import argparse
import statistics
import time

import zstandard

import imagelib as il


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image")
    p.add_argument("--inner", help="file system image inside an ISO")
    p.add_argument("--cluster", default="1044480,524288,262144,131072,65536,32768")
    p.add_argument("--level", default="19")
    p.add_argument("--samples", type=int, default=200)
    p.add_argument("--span", default="1044480", help="bytes taken per sample")
    a = p.parse_args()
    r = il.open_block(a.image, a.inner)
    span = min(il.parse_size(a.span), r.size)
    n = a.samples
    where = [(r.size - span) * i // max(1, n - 1) for i in range(n)]
    data = [bytes(r.read(o, span)) for o in where]
    print("%8s %5s %14s %18s" % ("cluster", "level", "estimated MB", "median decomp. ms"))
    for level in (int(x) for x in a.level.split(",")):
        for size in (il.parse_size(x) for x in a.cluster.split(",")):
            c, d = zstandard.ZstdCompressor(level=level), zstandard.ZstdDecompressor()
            raw = packed = 0
            times = []
            for s in data:
                for i in range(0, len(s), size):
                    z = c.compress(s[i:i + size])
                    raw += len(s[i:i + size])
                    packed += len(z)
                    t = time.perf_counter()
                    d.decompress(z)
                    times.append(time.perf_counter() - t)
            print("%8d %5d %14.3f %18.3f" % (size, level, packed / raw * r.size / 1e6,
                                             statistics.median(times) * 1e3), flush=True)


if __name__ == "__main__":
    main()
