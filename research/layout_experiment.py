#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Try file orders, alignment rules, cluster sizes and compression levels on two
versions of a file tree, without building images.

MODEL, not a file system: the file contents are put one after the other, each
from a 4 KiB boundary (first a directory's files, then its subdirectories).
There are no inodes, directories or free-space rules. Confirm the choice with a
real image."""
import argparse
import itertools
import math
import os

import blockmatch
import imagelib as il


def load(path, inner):
    """{path: (mtime, contents)} of the regular files"""
    return {e.path: (e.mtime, b"".join(e.chunks()))
            for e in il.entries(path, inner) if e.type == "file"}


def arrange(tree, order, since):
    """The paths in the order they are written."""
    total, fresh, files, dirs = {}, {}, {}, {}
    for path, (mtime, data) in tree.items():
        parts = path.strip("/").split("/")
        d = ""
        for i, name in enumerate(parts):
            child = d + "/" + name
            (files if i == len(parts) - 1 else dirs).setdefault(d, set()).add(child)
            total[child] = total.get(child, 0) + len(data) + 1
            if since is not None and mtime > since:
                fresh[child] = fresh.get(child, 0) + len(data) + 1
            d = child

    def key(path):
        if order == "age":
            return (round(fresh.get(path, 0) / total[path], 6), path)
        return path

    out, todo = [], [""]
    while todo:
        d = todo.pop()
        out.extend(sorted(files.get(d, ()), key=key))
        todo.extend(sorted(dirs.get(d, ()), key=key, reverse=True))
    return out


def starts_group(paths, tree, rule):
    """The files before which the next file starts on a cluster boundary."""
    if rule == "none":
        return set()
    kind, _, arg = rule.partition(":")
    if kind == "files":
        return {p for p in paths if len(tree[p][1]) >= il.parse_size(arg)}
    size = {}
    for p in paths:
        d = os.path.dirname(p)
        while d != "/":
            size[d] = size.get(d, 0) + len(tree[p][1])
            d = os.path.dirname(d)
    if kind == "eachdir":
        wanted = set(size)
    elif kind == "subtree":
        wanted = {d for d, s in size.items() if s >= il.parse_size(arg)}
    else:
        raise SystemExit("unknown rule " + rule)
    out, seen = set(), set()
    for p in paths:
        d = os.path.dirname(p)
        while d != "/":
            if d in wanted and d not in seen:
                seen.add(d)
                out.add(p)
            d = os.path.dirname(d)
    return out


def lay_out(tree, order, since, rule, cluster):
    paths = arrange(tree, order, since)
    groups = starts_group(paths, tree, rule)
    out = bytearray()
    for p in paths:
        if p in groups:
            out += bytes(math.ceil(len(out) / cluster) * cluster - len(out))
        data = tree[p][1]
        out += data
        out += bytes(-len(data) % 4096)
    return bytes(out), len(groups)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("old", help="directory or image of the older build")
    p.add_argument("new", help="directory or image of the newer build")
    p.add_argument("--inner", help="file system image inside an ISO")
    p.add_argument("--order", default="name", help="name and/or age, comma separated")
    p.add_argument("--since", type=int,
                   help="for age: files modified after this time (epoch seconds) are new")
    p.add_argument("--rule", default="none",
                   help="none, subtree:SIZE, files:SIZE, eachdir; comma separated")
    p.add_argument("--cluster", default="1044480", help="comma separated")
    p.add_argument("--level", default="19", help="zstd levels, comma separated")
    p.add_argument("--block", type=int, default=2048, help="zsync block size")
    a = p.parse_args()
    if "age" in a.order.split(",") and a.since is None:
        p.error("--order age needs --since")
    old, new = load(a.old, a.inner), load(a.new, a.inner)
    had = {il.hashlib.sha256(d).digest() for _, d in old.values()}
    import zstandard
    alone = sum(len(zstandard.compress(d, 19)) for _, d in new.values()
                if il.hashlib.sha256(d).digest() not in had)
    print("changed contents, each file compressed alone (level 19): %.3f MB" % (alone / 1e6))
    print("%-5s %-14s %8s %5s %6s %12s %11s %11s"
          % ("order", "rule", "cluster", "level", "groups", "image MB", "packed MB", "download MB"))
    for order, rule, cluster, level in itertools.product(
            a.order.split(","), a.rule.split(","),
            [il.parse_size(x) for x in a.cluster.split(",")],
            [int(x) for x in a.level.split(",")]):
        x, _ = lay_out(old, order, a.since, rule, cluster)
        y, groups = lay_out(new, order, a.since, rule, cluster)
        total, need, _, _ = blockmatch.compressed_delta(x, y, cluster, level, a.block)
        print("%-5s %-14s %8d %5d %6d %12.3f %11.3f %11.3f"
              % (order, rule, cluster, level, groups, len(y) / 1e6, total / 1e6, need / 1e6),
              flush=True)


if __name__ == "__main__":
    main()
