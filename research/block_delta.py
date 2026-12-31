#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""How much of NEW is not at any offset of OLD, for one or more zsync block
sizes? With --cluster, both are first compressed in clusters like mkuzip does.
An estimate of what zsync downloads; see blockmatch.py for the differences."""
import argparse

import blockmatch
import imagelib as il


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("-b", "--block", default="2048", help="block sizes, e.g. 2048,4096")
    p.add_argument("--cluster", help="compress in clusters of this size first, e.g. 1015808")
    p.add_argument("--level", type=int, default=19, help="zstd level for --cluster")
    a = p.parse_args()
    old, new = il.MapReader(a.old), il.MapReader(a.new)
    old, new = (memoryview(r.map)[:r.size] for r in (old, new))
    for block in (il.parse_size(x) for x in a.block.split(",")):
        if a.cluster:
            total, need, fresh, count = blockmatch.compressed_delta(
                old, new, il.parse_size(a.cluster), a.level, block)
            print("block %d: %d of %d clusters differ, compressed %.3f MB, to download %.3f MB = %.1f%%"
                  % (block, fresh, count, total / 1e6, need / 1e6, 100 * need / max(1, total)))
        else:
            need = min(len(blockmatch.missing_blocks(old, new, block)) * block, len(new))
            print("block %d: %.3f MB of %.3f MB to download = %.1f%%"
                  % (block, need / 1e6, len(new) / 1e6, 100 * need / max(1, len(new))))


if __name__ == "__main__":
    main()
