<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Other image formats

Only squashfs was measured here. This page maps the principles to other formats;
check each with `research/compare_files.py`, `research/block_delta.py` and a real
zsync run. (`compare_files.py` reads only ISO9660, uzip, UFS2 and directories:
extract or mount other images first.)

## squashfs (measured without options for order)

Two versions of the example system in squashfs differ by 10.9 MB of 793 MB with
128 KB blocks and by 20.4 MB of 730 MB with 1 MB blocks, see
[results](results.md). No ordering, alignment or patch was needed. AppImages were
measured in more detail: see [zsync-friendly squashfs AppImages](appimage.md),
which also tried fragments and fixed file times. `-sort` was not tried.

- Data is compressed block by block per file (`-b`, default 128 KB, up to 1 MB),
  so a file that only moves keeps its compressed bytes and zsync should find
  them. Order should matter much less than with a compressed block device image.
- Small files and file tails are packed together into fragment blocks, where a
  change does affect neighbors. Consider `-no-fragments`, or control the order.
- `-sort <file>` gives files priorities for placement: a place to apply "old
  first, new last".
- Fix times (`-mkfs-time`, `-all-time`) and check that builds are reproducible.
- We know of no option to align files to a boundary; with per-file compression
  there is little need.

## EROFS (untested)

- Compression works per file into fixed-size output clusters, so changes should
  stay within the file. `-C` sets the largest cluster.
- Features that share data between files (fragments, deduplication) couple files
  to each other; measure with and without.
- Fix the time (`-T`) and the UUID (`-U`).

## Uncompressed ext4 or UFS images (untested)

- zsync finds moved blocks, so placement matters little for the data itself.
- Fix the UUID, hash seed (`mke2fs -U`, `-E hash_seed=`), times and image size.
- If the image is compressed for distribution as one stream, updates break; use
  a seekable or chunked form, or `--rsyncable` compression (gzip, zstd), and
  measure.

## Compressed block device images (cloop, uzip and similar)

This is the case measured here: order and alignment matter most.

## ISO9660 (only the outer ISO of the example was looked at)

- Files start at 2048-byte sectors, matching a 2048-byte zsync block well.
- Files that did not change should be byte-identical: in the example everything
  in the ISO except the root image was.
- `mkisofs -sort` or xorriso's sort weights control placement.
- Volume descriptors and directory records hold dates; small cost.
