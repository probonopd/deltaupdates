<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Git data

Images that ship source trees with their repositories carry pack files. Packs
are compressed inside, and a fresh clone is not byte-identical to the previous
one. It is still far from new data.

Measured:

- Shallow clones of two neighboring commits: packs of 27 MB shared all but about
  3 MB once compressed in clusters.
- Raw packs of 43 MB, six commits apart, shared all but 0.5 MB, as fetched.
  Repacking (`-F`, `--window=0`) brought no relevant gain.

So fetch shallow and leave the pack as it comes. Keep each repository on its own
cluster boundary (the size rule for [alignment](alignment.md) does that for large
ones).

A lesson for measuring: a first test set modeled rebuilt git packs as wholly new
data. It gave 112.6 MB for order only and 53.9 MB with the 256 KB rule, where the
corrected set gave 68 and 11.2 MB (the latter set also lacked a core dump). Use
real data for anything with structure of its own.

Repeat with `research/git_packs.py`.
