<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Results, method and limits

## Measured with zsync and zsync2

Two consecutive builds before any change (969 MB ISO):

| zsync block | To download | Control file |
|---|---|---|
| 2048 | 735 MB (76%) | 3.8 MB |
| 4096 | 748 MB | 1.9 MB |

One zsync2 run with 4096-byte blocks gave an output 2048 bytes short; not
investigated.

## Measured on real data

| Case | To download |
|---|---|
| Contents of the two builds above, ordered by age, zstd 19 | 113 MB |
| Same, zstd 12 | 86 MB |
| Two real CI builds with the new order; differences only in rebuilt base libraries, package database and git metadata (26 MB of files) | 6.1 MB (0.6%) |

## Estimated with a model

Changing part only, 373 MB, 309 MB after removing the core dump.

| Layout | To download |
|---|---|
| Order only | 68 MB |
| Trees of 4 MB and more aligned | 24 MB |
| 1 MB and more | 13.6 MB |
| 256 KB and more | 11.2 MB |

Details and variants: [alignment](alignment.md).

How the model works: files are put one after another, each from a 4 KiB
boundary; the result is compressed in clusters as `mkuzip` does; 2 KiB blocks of
the new compressed data are searched for at any offset of the old.

The older version was made up: real file sizes, rebuilt binaries wholly
different, git data from real commits.

## Full-size alignment

Both versions of the complete system (70,000 entries, 2.6 GB of files), written
with the patched makefs, trees of 256 KB and more aligned, 1,015,808-byte
clusters, zstd level 19:

| | |
|---|---|
| To download | 16.0 MB |
| Clusters of the new image not in the old | 274 of 3964 (64.3 MB; three quarters of it found inside old clusters) |
| Compressed file system | 878 MB, against 885 MB without alignment and with 1,044,480-byte clusters |
| Uncompressed image | 4.0 GB; the gaps are zeros |
| Directories aligned | 767 |
| Files that did not read back intact | none |

The images are real, the older version is made up as described in
the previous section. The difference to the 11.2 MB of the model is what the
model leaves out, such as inodes and directories.

## Limits

- One project, one OS, one file system writer, zstd.
- Few pairs of builds; how much changes between builds varies widely.
- The model has no inodes, directories or allocation rules.
- The made-up older version is a guess; "wholly different" binaries is
  pessimistic.
- The comparison tools are not zsync; confirm with a real client.
- Effects on boot time and read speed of alignment were not measured.
- squashfs, EROFS, ext4 and other formats were not measured at all.
