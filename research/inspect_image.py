#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Look into an ISO, uzip or UFS2 image, extract it, or check that all files
read back as they are in a directory."""
import argparse
import os
import sys

import imagelib as il


def cmd_info(a):
    r = il.MapReader(a.image)
    if r.read(16 * 2048 + 1, 5) == b"CD001":
        for name, ext in sorted(il.iso_files(a.image).items()):
            print("%12d  at %12d  %s" % (sum(n for _, n in ext), ext[0][0], name))
    b = il.open_block(a.image, a.inner)
    if isinstance(b, il.UzipReader):
        stored = dict(b.clusters)
        print("uzip: %d clusters of %d bytes, %d all zeros, %d stored, %d bytes compressed"
              % (b.count, b.cluster, sum(1 for _, n in b.clusters if not n),
                 sum(1 for n in stored.values() if n), sum(stored.values())))
        if a.check_clusters:
            for i, (_, n) in enumerate(b.clusters):
                if not n:
                    continue
                got = len(il.decompress(b.stored(i), b.cluster))
                # the last cluster may hold less: the image need not fill it
                if got != b.cluster and not (i == b.count - 1 and got < b.cluster):
                    sys.exit("cluster %d decompresses to %d bytes, not %d" % (i, got, b.cluster))
            print("all clusters decompress; the last one to %d bytes"
                  % (len(il.decompress(b.stored(b.count - 1), b.cluster))
                     if b.clusters[-1][1] else b.cluster))


def cmd_ls(a):
    for e in il.entries(a.image, a.inner):
        print("%-5s %04o %5d %5d %12d %11d %s"
              % (e.type, e.mode, e.uid, e.gid, e.size, e.mtime, e.path))


def cmd_extract(a):
    if os.path.exists(a.directory) and os.listdir(a.directory):
        sys.exit("%s is not empty" % a.directory)
    os.makedirs(a.directory, exist_ok=True)
    links, dirs, made = {}, [], set()
    for e in il.entries(a.image, a.inner):
        parts = e.path.strip("/").split("/")
        # names come from the image: refuse anything that could leave the target
        if any(p in ("", ".", "..") for p in parts):
            sys.exit("unsafe name in image: %r" % e.path)
        parent = "/".join(parts[:-1])
        if parent and parent not in made:
            sys.exit("parent is not a directory: %r" % e.path)
        out = os.path.join(a.directory, *parts)
        if e.type == "dir":
            os.mkdir(out)
            made.add("/".join(parts))
            dirs.append((out, e))
            continue
        if e.type == "link":
            os.symlink(b"".join(e.chunks()), os.fsencode(out))
        elif e.type == "file":
            if e.ident in links:
                os.link(links[e.ident], out)
                continue
            with open(out, "xb") as f:
                for c in e.chunks():
                    f.write(c)
            os.chmod(out, e.mode & 0o777)
            links[e.ident] = out
        else:
            continue
        os.utime(out, (e.mtime, e.mtime), follow_symlinks=False)
    for out, e in reversed(dirs):
        os.utime(out, (e.mtime, e.mtime))


def cmd_verify(a):
    have = {e.path: e for e in il.dir_entries(a.directory)}
    seen, bad = set(), 0
    for e in il.entries(a.image, a.inner):
        seen.add(e.path)
        d = have.get(e.path)
        why = []
        if d is None:
            why.append("not in the directory")
        else:
            if e.type != d.type:
                why.append("type")
            elif e.type in ("file", "link") and il.digest(e.chunks()) != il.digest(d.chunks()):
                why.append("contents")
            if e.type != "link" and e.mode != d.mode:
                why.append("mode")
            if not a.no_owner and (e.uid, e.gid) != (d.uid, d.gid):
                why.append("owner")
            if not a.no_times and e.mtime != d.mtime:
                why.append("mtime")
            if e.type == "file" and e.nlink != d.nlink:
                why.append("link count")
        if why:
            bad += 1
            print("BAD %s: %s" % (e.path, ", ".join(why)))
    missing = sorted(set(have) - seen)
    for p in missing:
        print("MISSING in image: %s" % p)
    print("%d entries, %d bad, %d missing" % (len(seen), bad, len(missing)))
    sys.exit(1 if bad or missing else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inner", help="file system image inside the ISO, e.g. /rootfs.uzip")
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("info", help="files of the ISO and cluster figures")
    c.add_argument("image")
    c.add_argument("--check-clusters", action="store_true", help="decompress every cluster")
    c.set_defaults(fn=cmd_info)
    c = s.add_parser("ls", help="list the files of the file system")
    c.add_argument("image")
    c.set_defaults(fn=cmd_ls)
    c = s.add_parser("extract", help="write the files into an empty directory")
    c.add_argument("image")
    c.add_argument("directory")
    c.set_defaults(fn=cmd_extract)
    c = s.add_parser("verify", help="compare the image with a directory")
    c.add_argument("image")
    c.add_argument("directory")
    c.add_argument("--no-owner", action="store_true")
    c.add_argument("--no-times", action="store_true")
    c.set_defaults(fn=cmd_verify)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
