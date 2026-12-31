---
name: measure-delta-updates
description: Measure how much zsync/zsync2 must download between two builds of an ISO or image, find out why, and try file order, alignment and cluster sizes without CI builds. Use when delta updates are large or before changing an image layout.
---
<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Measure delta updates

Tools are in `research/` (Python 3.9+, numpy, zstandard; see its README). Work on
copies in a scratch directory with room for the images.

1. **Real client, real builds.**
   `research/zsync_trial.sh -b 2048 old.iso new.iso` (and `-b 4096`; `-c
   /path/to/zsync2`). It checks the result and counts the bytes served.
2. **Which files of the ISO differ, which files inside?**
   `research/compare_files.py old.iso new.iso --changed-list changed.txt --json new.json`
   Note "changed" against "new date only". Look at core dumps and repeated files.
3. **Where does the difference come from?**
   `research/block_delta.py old.iso new.iso` for the ISO. Extract both root file
   systems (`inspect_image.py extract img dir`) and compare with step 2: a small
   file difference with a large download means layout.
4. **Without a second build**, make up an older version:
   `research/make_older.py newdir olddir --changed-list changed.txt` (or
   `--since <time>`). This is a guess; use real data for anything with its own
   structure, such as git packs (`research/git_packs.py`). Say "estimated".
5. **Try layouts and cluster sizes** without building images:
   `research/layout_experiment.py olddir newdir --order name,age --since <time>
   --rule none,subtree:4M,subtree:1M,subtree:256K --cluster 1015808,524288`
   and `research/cluster_size.py image` for size and read time.
6. **Confirm with real images**: build both with the chosen layout
   (`order_image.sh`, then `mkuzip`, or `make_uzip.py` for experiments only).
7. **Check that all files read back intact**:
   `research/inspect_image.py verify image dir` must report 0 bad, 0 missing.
8. **Report** the pair of builds, block size, tool, download in MB and percent,
   image size, and which figures are measured or estimated.
