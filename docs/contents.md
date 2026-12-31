<!-- SPDX-License-Identifier: BSD-2-Clause -->
# What to look for in the contents

Before tuning layouts, list what differs between two builds
(`research/compare_files.py`).

- **Stray files.** A 66 MB core dump had been committed to a source tree by
  mistake and shipped in the image. It cost image space and download for
  nothing. Look for core dumps, logs, caches, build directories and editor
  leftovers.
- **Repeated files.** The same large file stored twice costs image space, and a
  change to it may be downloaded twice. Libraries installed under two names
  instead of a link are a common source.
- **Rebuilt but identical files.** Here 300 MB had identical contents and new
  dates.
- **Files that differ for no reason.** Embedded build times, paths, random
  identifiers, unsorted lists. Reproducible build practices pay off here.
- **Databases and indexes** regenerated at build time (package databases, caches
  of fonts or desktop entries) often differ in their byte order although their
  meaning is the same.
