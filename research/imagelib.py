# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Read-only access to ISO9660 images, mkuzip (uzip) images, UFS2 images and
directory trees, shared by the tools next to this file. Needs Python 3.9+;
"zstandard" only for zstd-compressed uzip images."""
import collections
import hashlib
import lzma
import mmap
import os
import stat
import struct
import zlib

UFS2_MAGIC = 0x19540119
SBLOCK = 65536
CHUNK = 1 << 20

# type is "file", "dir", "link" or "other"; chunks() yields the contents.
Entry = collections.namedtuple(
    "Entry", "path type mode uid gid size mtime nlink ident chunks")


def parse_size(text):
    """'2048', '256K', '1M' -> bytes"""
    text = text.strip().upper()
    mult = {"K": 1 << 10, "M": 1 << 20, "G": 1 << 30}.get(text[-1:], 1)
    return int(text[:-1] if mult > 1 else text) * mult


class MapReader:
    """A file, or a part of it, mapped into memory."""

    def __init__(self, path, offset=0, size=None):
        with open(path, "rb") as f:
            total = os.fstat(f.fileno()).st_size
            self.map = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) if total else b""
        self.offset = offset
        self.size = total - offset if size is None else size

    def read(self, off, n):
        n = max(0, min(n, self.size - off))
        return self.map[self.offset + off:self.offset + off + n]


def iso_files(path):
    """{name: [(byte offset, length), ...]} of the files in an ISO9660 image.
    Uses Rock Ridge names where present."""
    r = MapReader(path)
    pvd = r.read(16 * 2048, 2048)
    if pvd[1:6] != b"CD001":
        raise ValueError("%s: not an ISO9660 image" % path)

    def rock_name(su):
        name, pos = b"", 0
        while pos + 4 <= len(su):
            sig, ln = su[pos:pos + 2], su[pos + 2]
            if ln < 4 or pos + ln > len(su):
                break
            if sig == b"NM":
                name += su[pos + 5:pos + ln]
            elif sig == b"CE":
                lba, off, size = (struct.unpack_from("<I", su, pos + i)[0]
                                  for i in (4, 12, 20))
                su, pos = r.read(lba * 2048 + off, size), 0
                continue
            pos += ln
        return name.decode("utf-8", "replace")

    out, seen = {}, set()

    def walk(lba, size, prefix):
        if lba in seen:
            return
        seen.add(lba)
        data, pos = r.read(lba * 2048, size), 0
        while pos < len(data):
            ln = data[pos]
            if ln == 0:
                pos = (pos // 2048 + 1) * 2048
                continue
            rec = data[pos:pos + ln]
            pos += ln
            ext, length = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
            flags, nlen = rec[25], rec[32]
            raw = rec[33:33 + nlen]
            if raw in (b"\x00", b"\x01"):
                continue
            name = rock_name(rec[33 + nlen + (1 - nlen % 2):])
            name = name or raw.decode("ascii", "replace").split(";")[0].rstrip(".")
            if flags & 2:
                walk(ext, length, prefix + name + "/")
            else:
                out.setdefault(prefix + name, []).append((ext * 2048, length))

    root = pvd[156:190]
    walk(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0], "/")
    return out


def decompress(block, size):
    if block[:4] == b"\x28\xb5\x2f\xfd":
        import zstandard
        return zstandard.ZstdDecompressor().decompressobj().decompress(block)
    if block[:6] == b"\xfd7zXZ\x00":
        return lzma.LZMADecompressor().decompress(block)
    if block[:1] == b"\x78":
        return zlib.decompressobj().decompress(block)
    raise ValueError("unknown cluster compression %r" % bytes(block[:4]))


class UzipReader:
    """The uncompressed contents of a mkuzip image: a 128 byte header, cluster
    size and count (32 bit, big endian), then count+1 offsets (64 bit). A cluster
    of zeros takes no room; with "mkuzip -d" a repeated cluster has the offset
    of its first copy."""

    def __init__(self, reader, cache=64):
        self.r = reader
        self.cluster, self.count = struct.unpack(">II", reader.read(128, 8))
        toc = struct.unpack(">%dQ" % (self.count + 1), reader.read(136, 8 * (self.count + 1)))
        starts = sorted(set(toc))
        after = dict(zip(starts, starts[1:]))
        self.clusters = []  # (offset, compressed length, 0 = all zeros)
        end = toc[0]
        for i in range(self.count):
            off = toc[i]
            if off < end:                      # repeat of an earlier cluster
                self.clusters.append((off, after[off] - off))
            elif toc[i + 1] == off:            # all zeros
                self.clusters.append((off, 0))
            else:
                # the next larger offset is where the next stored cluster starts
                self.clusters.append((off, after[off] - off))
                end = after[off]
        self.size = self.cluster * self.count
        self.cache = collections.OrderedDict()
        self.cache_max = cache

    def stored(self, i):
        off, ln = self.clusters[i]
        return self.r.read(off, ln)

    def block(self, i):
        if i in self.cache:
            self.cache.move_to_end(i)
            return self.cache[i]
        ln = self.clusters[i][1]
        data = decompress(self.stored(i), self.cluster) if ln else b""
        data += bytes(self.cluster - len(data))
        self.cache[i] = data
        if len(self.cache) > self.cache_max:
            self.cache.popitem(last=False)
        return data

    def read(self, off, n):
        n = max(0, min(n, self.size - off))
        out = bytearray()
        while len(out) < n:
            i, skip = divmod(off + len(out), self.cluster)
            out += self.block(i)[skip:skip + n - len(out)]
        return bytes(out)


class UFS2:
    """Little-endian UFS2, as written by "makefs -B little -o version=2"."""

    def __init__(self, reader):
        self.r = reader
        sb = reader.read(SBLOCK, 1376)
        if len(sb) < 1376 or struct.unpack_from("<i", sb, 1372)[0] != UFS2_MAGIC:
            raise ValueError("no little-endian UFS2 superblock")
        f = lambda off: struct.unpack_from("<i", sb, off)[0]
        self.iblkno, self.bsize, self.fsize = f(16), f(48), f(52)
        self.ipg, self.fpg = f(184), f(188)

    def inode(self, ino):
        group, rest = divmod(ino, self.ipg)
        return self.r.read((group * self.fpg + self.iblkno) * self.fsize + rest * 256, 256)

    def pointers(self, node, size):
        need = (size + self.bsize - 1) // self.bsize
        out = list(struct.unpack_from("<12q", node, 112))[:need]
        per = self.bsize // 8

        def indirect(block, level):
            table = (struct.unpack("<%dq" % per, self.r.read(block * self.fsize, self.bsize))
                     if block else [0] * per)
            for p in table:
                if len(out) >= need:
                    return
                if level:
                    indirect(p, level - 1)
                else:
                    out.append(p)

        for level, block in enumerate(struct.unpack_from("<3q", node, 208)):
            if len(out) < need:
                indirect(block, level)
        return out

    def chunks(self, ino):
        node = self.inode(ino)
        mode, size = struct.unpack_from("<H", node)[0], struct.unpack_from("<Q", node, 16)[0]
        if stat.S_ISLNK(mode) and size < 120:
            yield node[112:112 + size]
            return
        left = size
        for p in self.pointers(node, size):
            n = min(self.bsize, left)
            yield self.r.read(p * self.fsize, n) if p else bytes(n)
            left -= n

    def entries(self):
        todo = [(2, "")]
        while todo:
            ino, path = todo.pop()
            data, pos = b"".join(self.chunks(ino)), 0
            while pos + 8 <= len(data):
                n, reclen, _, namlen = struct.unpack_from("<IHBB", data, pos)
                if reclen == 0:
                    break
                name = data[pos + 8:pos + 8 + namlen].decode("utf-8", "surrogateescape")
                pos += reclen
                if n == 0 or name in (".", ".."):
                    continue
                node = self.inode(n)
                mode, nlink, uid, gid = struct.unpack_from("<HHII", node)
                size = struct.unpack_from("<Q", node, 16)[0]
                mtime = struct.unpack_from("<q", node, 40)[0]
                kind = ("file" if stat.S_ISREG(mode) else "dir" if stat.S_ISDIR(mode)
                        else "link" if stat.S_ISLNK(mode) else "other")
                full = path + "/" + name
                yield Entry(full, kind, stat.S_IMODE(mode), uid, gid, size, mtime,
                            nlink, n, lambda n=n: self.chunks(n))
                if kind == "dir":
                    todo.append((n, full))


def dir_entries(root):
    def chunks(path, kind):
        if kind == "link":
            yield os.fsencode(os.readlink(path))
            return
        with open(path, "rb") as f:
            while True:
                b = f.read(CHUNK)
                if not b:
                    return
                yield b

    for base, dirs, files in os.walk(root):
        for name in sorted(dirs + files):
            full = os.path.join(base, name)
            s = os.lstat(full)
            kind = ("file" if stat.S_ISREG(s.st_mode) else "dir" if stat.S_ISDIR(s.st_mode)
                    else "link" if stat.S_ISLNK(s.st_mode) else "other")
            yield Entry(full[len(root.rstrip("/")):], kind, stat.S_IMODE(s.st_mode),
                        s.st_uid, s.st_gid, s.st_size, int(s.st_mtime), s.st_nlink,
                        (s.st_dev, s.st_ino), lambda f=full, k=kind: chunks(f, k))


def open_block(path, inner=None):
    """A reader for the bytes of a file system: a raw image, a uzip image, or the
    one (the largest *.uzip, or the file named 'inner') inside an ISO."""
    r = MapReader(path)
    if r.read(16 * 2048 + 1, 5) == b"CD001":
        files = iso_files(path)
        names = [inner] if inner else sorted(
            (n for n in files if n.endswith(".uzip")), key=lambda n: -files[n][0][1])
        if not names or names[0] not in files:
            raise ValueError("%s: no %s inside" % (path, inner or "*.uzip"))
        off, size = files[names[0]][0]
        r = MapReader(path, off, size)
    if r.read(0, 10) == b"#!/bin/sh\n" and is_uzip(r):
        return UzipReader(r)
    return r


def is_uzip(r):
    head = r.read(128, 8)
    if len(head) < 8:
        return False
    cluster, count = struct.unpack(">II", head)
    return cluster >= 512 and cluster % 512 == 0 and 0 < count and 136 + 8 * count <= r.size


def entries(path, inner=None):
    """The files of a directory, or of the UFS2 file system in an image."""
    if os.path.isdir(path):
        return dir_entries(path)
    return UFS2(open_block(path, inner)).entries()


def digest(chunks):
    h = hashlib.sha256()
    for c in chunks:
        h.update(c)
    return h.hexdigest()
