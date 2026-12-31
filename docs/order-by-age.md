<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Ordering by age

Write first what is older than the moment the unchanged base was finished, and
last what is newer. No file names are listed anywhere, so the rule needs no
upkeep:

- Record the time when the base (OS, packages) is complete and the build of the
  changing part begins.
- A file is new if its modification time is later.
- A directory's files stay together. Directories are ordered by the share of new
  contents in them (by size), then by name.

With `makefs` the order is that of the entries in an mtree manifest; see
`research/order_image.sh`.

## Results

| Case | Download |
|---|---|
| Name order, two real builds (zsync, 2048-byte blocks) | 735 MB |
| Same contents, ordered by age, zstd 19 | 113 MB |
| Same, zstd 12 | 86 MB |
| Two real CI builds with the new order, differing in rebuilt base libraries, package database and git metadata (26 MB of files) | 6.1 MB (0.6%) |

All measured; the second and third row on images rebuilt from the real contents
of the two builds. The last row is a favorable case: the changing part of the
system was almost unchanged between those builds.

## Limits

- The rule depends on trustworthy modification times. Archive extraction and
  package managers may preserve old dates, or stamp everything new.
- Files that stay new at every build still sit together at the end, and a change
  among them moves those behind it: see [alignment](alignment.md).
