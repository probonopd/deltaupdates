# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Which fixed-size blocks of new data occur at any offset of old data - the
question zsync asks. This is a model, not zsync: a rolling checksum finds
candidates, MD5 confirms them, and unlike zsync it never asks for two
consecutive blocks to match. Needs numpy."""
import hashlib

import numpy as np

WINDOW = 2 << 20


def _roll(data, k, step):
    x = np.frombuffer(data, np.uint8).astype(np.uint64)
    if len(x) < k:
        return np.zeros(0, np.uint64)
    zero = np.zeros(1, np.uint64)
    s = np.concatenate((zero, np.cumsum(x)))
    t = np.concatenate((zero, np.cumsum(x * np.arange(len(x), dtype=np.uint64))))
    i = np.arange(0, len(x) - k + 1, step, dtype=np.int64)
    a = s[i + k] - s[i]
    b = t[i + k] - t[i] - i.astype(np.uint64) * a
    return (b << np.uint64(20)) ^ a


def _mix(h):
    return (h * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(40)


def missing_blocks(old, new, k):
    """old, new: bytes-like. Returns the offsets of the k-byte blocks of 'new'
    that are nowhere in 'old'; a short last block is padded with zeros."""
    old_len, new_len = len(old), len(new)

    def block(i):
        b = bytes(new[i:i + k])
        return b + bytes(k - len(b))

    wanted = {}
    for i in range(0, new_len, k):
        wanted.setdefault(hashlib.md5(block(i)).digest(), []).append(i)
    # the cheap pass first: blocks of old at block boundaries
    for i in range(0, old_len - k + 1, k):
        wanted.pop(hashlib.md5(old[i:i + k]).digest(), None)
    if wanted and old_len >= k:
        weak = np.unique(np.concatenate(
            [_roll(block(v[0]), k, 1) for v in wanted.values()]))
        table = np.zeros(1 << 24, bool)
        table[_mix(weak)] = True
        for start in range(0, old_len - k + 1, WINDOW):
            data = bytes(old[start:start + WINDOW + k - 1])
            h = _roll(data, k, 1)
            where = np.nonzero(table[_mix(h)])[0]
            where = where[np.isin(h[where], weak)]
            for o in where.tolist():
                wanted.pop(hashlib.md5(data[o:o + k]).digest(), None)
            if not wanted:
                break
    return sorted(i for v in wanted.values() for i in v)


def clusters(data, size):
    for i in range(0, len(data), size):
        yield data[i:i + size]


def compressed_delta(old, new, cluster, level, block=2048):
    """Compress old and new in independent clusters as mkuzip does, then count
    what of the compressed new data is not in the compressed old data. Returns
    (compressed size of new, bytes to download, new clusters, all clusters).
    Only clusters that differ are searched."""
    import zstandard
    z = zstandard.ZstdCompressor(level=level)
    old_hash = {hashlib.md5(c).digest() for c in clusters(old, cluster)}
    new_hash = {hashlib.md5(c).digest() for c in clusters(new, cluster)}
    total = count = fresh = 0
    changed_new, changed_old = bytearray(), bytearray()
    for c in clusters(new, cluster):
        zc = z.compress(bytes(c))
        total += len(zc)
        count += 1
        if hashlib.md5(c).digest() not in old_hash:
            fresh += 1
            changed_new += zc
    for c in clusters(old, cluster):
        if hashlib.md5(c).digest() not in new_hash:
            changed_old += z.compress(bytes(c))
    need = len(missing_blocks(changed_old, changed_new, block)) * block
    return total, min(need, len(changed_new)), fresh, count
