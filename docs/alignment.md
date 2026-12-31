<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Aligning directories to clusters

If a directory tree starts exactly where a compression cluster starts, a change
in front of it no longer changes its clusters: it may move in the image, but by
whole clusters, or not at all, and zsync finds its compressed bytes again.

Which trees? No names are needed: every directory that holds, with all below it,
at least a given number of bytes. The padding in front of it is zeros, which
compress to almost nothing. It does take room in the uncompressed image.

## Estimates

Model: files laid out one after another, no real file system. Test set: the
changing part only (309 MB after removing a 66 MB core dump), older version made
up at real file sizes, rebuilt binaries assumed wholly different, git data from
real commits.

| Layout | Download |
|---|---|
| Order only | 68 MB |
| Trees of 4 MB and more aligned, 1,044,480-byte clusters | 24 MB |
| Trees of 1 MB and more | 13.6 MB |
| Trees of 1 MB and more, 1,015,808-byte clusters | 13.9 MB |
| Trees of 256 KB and more | 11.2 MB |
| Trees of 256 KB and more, 524,288-byte clusters | 11.4 MB (compressed size 111 MB) |

The compressed size was unchanged by alignment with the large clusters (107.8 to
107.9 MB).

## Which rule? An earlier ranking

This run used an earlier test set that wrongly treated git packs as wholly new.
The absolute numbers are too high; use them only to compare rules.

| Rule (start a new cluster at ...) | Download | Uncompressed size |
|---|---|---|
| nowhere (order only) | 112.6 MB | 390 MB |
| each application bundle or source repository (by name) | 89.8 MB | 455 MB |
| each file of 4 MB / 1 MB / 256 KB and more | 80.2 / 71.0 / 57.6 MB | 395 / 399 / 448 MB |
| each directory at depth 5 | 70.0 MB | 899 MB |
| trees of 4 MB / 1 MB / 256 KB and more | 67.1 / 56.4 / 53.9 MB | 410 / 453 / 541 MB |
| every directory | 53.3 MB | 2113 MB |
| best combined rules | 52.6 MB | 656 to 895 MB |
| (lower bound: changed files compressed one by one) | 50.1 MB | - |

Trees by size get close to the best result with little padding and no names.

## Making a real file system do it

Padding the data is not enough in UFS:

- blocks are allocated first fit within a cylinder group,
- small files fill holes left earlier,
- directories contain inode numbers,
- inode generation numbers are random.

The patch for FreeBSD's `makefs` (`research/makefs-linux/align.patch`, option
`-o align=<bytes>`, manifest keyword `tags=align`) closes all free space before a
tagged directory, fills the file system strictly in order from there, rounds
inode numbers up to a block of inodes and derives generation numbers from them.
When all files are written, the gaps are freed again, so that the file system can
also be used read-write.

The boundary must be a multiple of the file system block size. 1,044,480, the
largest cluster `mkuzip` accepts, is no multiple of 32 KB, so 1,015,808 (31
blocks) is used for both `align` and the cluster size.

**Watch the image size.** The patch budgets room for the gaps, but in a run on a
small synthetic tree (about 14 MB) `makefs` failed with "read error for sector"
when the image size was rounded up to 16 MB or less, and worked with 256 MB, or
with four times as many inodes: rounding inode numbers uses up inodes. The patch
now stops with a message that says so. In the full-size image about half of the
inodes were used. Keep generous rounding (`-R`) and check the exit status.

## Full size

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
[results](results.md). The difference to the 11.2 MB of the model is what the
model leaves out, such as inodes and directories.

On other file systems the same idea needs a writer that lets you control
placement; see [other formats](other-systems.md).
