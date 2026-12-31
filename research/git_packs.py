#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""How much of a git pack changes between two commits, raw and after compression
in clusters? Give two clones, or a repository and two revisions, which are then
fetched as shallow clones (depth 1) into a temporary directory."""
import argparse
import glob
import os
import subprocess
import tempfile

import blockmatch


def packs(repo):
    names = sorted(glob.glob(os.path.join(repo, ".git/objects/pack/*.pack"))
                   or glob.glob(os.path.join(repo, "objects/pack/*.pack")))
    if not names:
        raise SystemExit("no pack files in %s (a local clone may need 'git gc')" % repo)
    out = b""
    for n in names:
        with open(n, "rb") as f:
            out += f.read()
    return out


def shallow(url, rev, where):
    git = ["git", "-C", where]
    subprocess.run(["git", "init", "-q", where], check=True)
    # keep the objects as one pack, as a clone does
    subprocess.run(git + ["-c", "fetch.unpackLimit=1", "fetch", "-q", "--depth", "1",
                          "--no-tags", "--", url, rev], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("args", nargs="+", metavar="ARG",
                   help="OLD_CLONE NEW_CLONE, or with --url: OLD_REV NEW_REV")
    p.add_argument("--url", help="repository to fetch the two revisions from")
    p.add_argument("-b", "--block", type=int, default=2048)
    p.add_argument("--cluster", type=int, default=1044480)
    p.add_argument("--level", type=int, default=19)
    a = p.parse_args()
    if len(a.args) != 2:
        p.error("two clones or two revisions")
    with tempfile.TemporaryDirectory() as tmp:
        repos = a.args
        if a.url:
            repos = [os.path.join(tmp, x) for x in ("old", "new")]
            for rev, where in zip(a.args, repos):
                shallow(a.url, rev, where)
        old, new = (packs(r) for r in repos)
    need = len(blockmatch.missing_blocks(old, new, a.block)) * a.block
    print("pack %.3f MB, raw: %.3f MB not in the older one"
          % (len(new) / 1e6, min(need, len(new)) / 1e6))
    try:
        total, need, _, _ = blockmatch.compressed_delta(old, new, a.cluster, a.level, a.block)
    except ImportError:
        print("install zstandard for the compressed figure")
        return
    print("in clusters of %d: compressed %.3f MB, to download %.3f MB"
          % (a.cluster, total / 1e6, need / 1e6))


if __name__ == "__main__":
    main()
