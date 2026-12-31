---
name: build-delta-friendly-iso
description: Build a live ISO or other large system image so that zsync/zsync2 updates from the previous build stay small. Use when setting up or changing an image build, or when delta downloads are unexpectedly large.
---
<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Build a delta-friendly ISO

Background: `docs/` of this repository. Measure before and after with the
`measure-delta-updates` skill; never claim a gain you have not measured.

## Steps

1. **Look at the contents.** Compare two builds with
   `research/compare_files.py`. Remove core dumps, logs, caches and accidental
   duplicates. Find out why unexpected files differ.
2. **Note the time** when the unchanged base is complete, just before the
   changing part is built. Keep it in the build.
3. **Write in age order**: older files first, newer last, directories by their
   share of new contents. No file lists. For UFS2 use `research/order_image.sh`
   (`-t <time>`), which writes an mtree manifest for `makefs`.
4. **Keep metadata stable**: round the image size up generously, set the inode
   density, keep labels and times fixed.
5. **Align large trees** if the writer can: build makefs with
   `research/makefs-linux/build.sh <out>` (or apply `align.patch` on FreeBSD),
   then `order_image.sh -m <out> -a 262144 -c 1015808`. Use the same figure as
   the compression cluster size. It must be a multiple of the block size.
6. **Compress**, for UFS on FreeBSD: `mkuzip -A zstd -C 19 -s 1015808 -d`.
7. **Verify** that every file reads back intact:
   `research/inspect_image.py verify <image> <rootfs>`. Boot the image.
8. **Measure** against the previous published image, then publish the `.zsync`
   file (`zsyncmake`) with a checksum of the image.

## Cautions

- Check the exit status of `makefs`. With alignment, too little rounding can run
  out of inodes ("no inode ..., use a lower density").
- Alignment grows the uncompressed image; check kernel and medium limits.
- The first update after a layout change is as large as before. The gain shows
  from the second build with the new layout.
- Do not change cluster size or level without measuring download, image size and
  read time together.
