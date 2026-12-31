#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Which files differ between two builds? Takes two ISOs, uzip or UFS2 images or
directories. Also lists what should perhaps not be there at all: core dumps and
large files that are stored more than once."""
import argparse
import collections
import json

import imagelib as il


def scan(path, inner):
    out = {}
    for e in il.entries(path, inner):
        if e.type not in ("file", "link"):
            continue
        core = False
        h = il.hashlib.sha256()
        for n, c in enumerate(e.chunks()):
            if n == 0 and c[:4] == b"\x7fELF" and len(c) > 17:
                core = c[16:18] in (b"\x04\x00", b"\x00\x04")   # ET_CORE
            h.update(c)
        out[e.path] = {"size": e.size, "mtime": e.mtime, "hash": h.hexdigest(),
                       "core": core, "ident": str(e.ident)}
    return out


def outer(old, new):
    """ISOs only: the files of the ISO itself."""
    a, b = il.iso_files(old), il.iso_files(new)
    ra, rb = il.MapReader(old), il.MapReader(new)
    print("Files of the ISO:")
    for name in sorted(set(a) | set(b)):
        ha, hb = (il.digest(r.read(o + i, min(il.CHUNK, n - i))
                            for o, n in f.get(name, []) for i in range(0, n, il.CHUNK))
                  for f, r in ((a, ra), (b, rb)))
        state = ("new" if name not in a else "removed" if name not in b
                 else "same" if ha == hb else "differs")
        size = sum(n for _, n in (b if name in b else a)[name])
        print("  %-8s %12d  %s" % (state, size, name))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--inner", help="file system image inside the ISOs")
    p.add_argument("--depth", type=int, default=3, help="directory depth of the summary")
    p.add_argument("--top", type=int, default=15, help="how many files to list")
    p.add_argument("--big", default="1M", help="report repeated files from this size on")
    p.add_argument("--changed-list", help="write the paths of changed and new files here")
    p.add_argument("--json", help="write the file list of the new image here")
    a = p.parse_args()

    def is_iso(x):
        import os
        return os.path.isfile(x) and il.MapReader(x).read(16 * 2048 + 1, 5) == b"CD001"

    if is_iso(a.old) and is_iso(a.new):
        outer(a.old, a.new)
    old, new = scan(a.old, a.inner), scan(a.new, a.inner)

    total = collections.Counter()
    groups = collections.defaultdict(collections.Counter)
    changed = []
    for path, n in new.items():
        o = old.get(path)
        state = ("new" if o is None else "changed" if o["hash"] != n["hash"]
                 else "new date only" if o["mtime"] != n["mtime"] else "same")
        total[state] += n["size"]
        total[state + " files"] += 1
        key = "/".join(path.split("/")[:-1][:a.depth + 1]) or "/"
        groups[key]["size"] += n["size"]
        if state in ("new", "changed"):
            groups[key][state] += n["size"]
            changed.append((n["size"], state, path))
    removed = [p for p in old if p not in new]

    print("\nFiles of the file system (new build):")
    for s in ("same", "new date only", "changed", "new"):
        print("  %-14s %7d files %12.1f MB" % (s, total[s + " files"], total[s] / 1e6))
    print("  %-14s %7d files %12.1f MB (old build)"
          % ("removed", len(removed), sum(old[p]["size"] for p in removed) / 1e6))
    print("\nDirectories with changes (changed or new MB of all MB):")
    rank = sorted(groups.items(), key=lambda kv: -(kv[1]["changed"] + kv[1]["new"]))
    for key, g in rank[:a.top]:
        if g["changed"] + g["new"]:
            print("  %9.1f of %9.1f  %s" % ((g["changed"] + g["new"]) / 1e6, g["size"] / 1e6, key))
    print("\nLargest changed or new files:")
    for size, state, path in sorted(changed, reverse=True)[:a.top]:
        print("  %-8s %12d  %s" % (state, size, path))

    cores = [(n["size"], p) for p, n in new.items() if n["core"]]
    print("\nCore dumps: %d" % len(cores))
    for size, path in sorted(cores, reverse=True):
        print("  %12d  %s" % (size, path))
    same = collections.defaultdict(dict)
    for path, n in new.items():
        if n["size"] >= il.parse_size(a.big):
            same[n["hash"]].setdefault(n["ident"], (n["size"], path))   # hard links count once
    dups = sorted((v for v in same.values() if len(v) > 1),
                  key=lambda v: -next(iter(v.values()))[0] * (len(v) - 1))
    print("\nRepeated files of at least %s: %d" % (a.big, len(dups)))
    for v in dups[:a.top]:
        paths = sorted(v.values())
        print("  %12d x %d  %s" % (paths[0][0], len(v), "  ".join(x[1] for x in paths[:4])))

    if a.changed_list:
        with open(a.changed_list, "w") as f:
            f.writelines(path + "\n" for _, _, path in sorted(changed, key=lambda c: c[2]))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(new, f)


if __name__ == "__main__":
    main()
