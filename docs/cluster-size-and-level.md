<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Cluster size and compression level

## Without alignment, smaller clusters did not help

Earlier test set (git packs treated as wholly new, so compare rows, not absolute
values), zstd level 19. Download measured with a block comparison tool, image
size and time estimated from 200 samples.

| Cluster | Download | Image larger by | Median decompression per cluster |
|---|---|---|---|
| 1 MB | 112.6 MB | - | 1.36 ms |
| 512 KB | 113.9 MB | 3% | 0.55 ms |
| 256 KB | 114.0 MB | 5% | 0.28 ms |
| 128 KB | 116.4 MB | 7% | 0.20 ms |
| 64 KB | 117.5 MB | 9% | 0.08 ms |
| 32 KB | 115.3 MB | 12% | 0.05 ms |

A shift changes every cluster behind it, whatever its size.

With alignment (estimate, newer test set): 256 KB trees with 524,288-byte
clusters gave 11.4 MB against 11.2 MB with large clusters, and a compressed size
of 111 instead of 108 MB.

## Level

- Level 15 instead of 19: 5% less download, 6.5% larger image.
- Level 22: no gain.

## Image size and read speed

The cluster is also the compressor's window, so large clusters compress better.
Measured in an earlier study on a different, older root image of the same kind:

| Level, cluster | Compressed | Compression time |
|---|---|---|
| 19, 128 KB | 2.031 GB | 188 s |
| 15, 128 KB | 2.055 GB | 69 s |
| 15, 1 MB | 2.000 GB | 48 s |
| 19, 1 MB | 1.859 GB | 155 s |

Every read decompresses a whole cluster. In that study the median was 0.08 ms
for 128 KB and 0.62 ms for 1 MB clusters (another machine than the table above).

`mkuzip` needs the worst-case compressed cluster to fit in the kernel's maximum
I/O size, so the largest cluster for a 1 MiB limit is 1,044,480 bytes.
