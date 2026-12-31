<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Clusters and small changes

A compressed live system typically is a file system image cut into pieces of a
fixed uncompressed size, each compressed on its own, so that it can be read at
random. In the worked example: `makefs` writes a UFS2 image of 3.2 GB,
`mkuzip` compresses it with zstd level 19 in clusters of 1,044,480 bytes into
`rootfs.uzip` (913 MB), which sits in a 969 MB ISO. All other files of the ISO
were byte-identical between builds.

Between two consecutive builds:

- 63 MB of 2.6 GB of files really differed.
- Another 300 MB were rebuilt with identical contents and new dates.
- 96.5% of the 2 KiB blocks of the uncompressed image existed in the old one -
  but shifted.
- zsync had to download 735 MB (76%).

The writer put files in name order. `/Developer`, holding sources that change at
every build, came first, so everything behind it shifted. Each cluster then held
a different piece of data and compressed to different bytes, although nearly all
the data was old. By default, image size and inode density also followed the
contents.

The same happens with any "writer places files one after another, then fixed
input clusters are compressed" combination. The remedies are order
([by age](order-by-age.md)), containment ([alignment](alignment.md)) and
[stable metadata](stable-metadata.md).

A date alone matters too: a rebuilt file with identical contents keeps its data
blocks but gets a new inode. Where the build allows it, keep or normalize
modification times of unchanged contents.
