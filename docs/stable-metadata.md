<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Stable metadata

Data blocks are not all that moves. These follow from the contents unless fixed:

| What | Why it matters | With makefs (UFS2) |
|---|---|---|
| Image size | number and place of allocation groups and their tables | round up generously (`-R 256m`) or set it (`-s`) |
| Inode density and count | size of the inode tables, and so the place of all data behind them | `-o density=16384` |
| Inode numbers | stored in directory entries; one file more renumbers all that follow | the alignment patch starts aligned directories at a new block of inodes |
| Generation numbers | random in every inode by default, so every inode block differs | the patch derives them from the inode number (only with `align`) |
| Modification times | a new inode for unchanged contents | taken from the manifest; keep them for unchanged files |
| Label, identifiers | superblocks, volume descriptors | fixed label; check for random UUIDs and build times |

Empty space costs next to nothing in a compressed image, so rounding the image
size up is cheap. It is not a guarantee: a change that crosses the rounding step
still changes the layout.

Generation numbers derived from inode numbers make them predictable. That is of
no concern for a read-only image, but the option should not be used for file
systems where they protect something, such as ones exported over NFS.
