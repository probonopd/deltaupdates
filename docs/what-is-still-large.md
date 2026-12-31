<!-- SPDX-License-Identifier: BSD-2-Clause -->
# What is still large

- **Changed base packages.** When the OS or packages the image is built from
  change, the new data must be downloaded, wherever it is placed. Updating the
  base less often, or in step, gives more small updates. No figure for an update
  of all base packages was measured.
- **Rebuilt binaries.** A rebuilt program may differ all over, even for a small
  source change. The estimates here assume exactly that.
- **Data that is new** costs about its compressed size: in the earlier test set,
  compressing only the changed files one by one gave 50.1 MB, the floor for any
  layout.
- **Metadata** of the file system and clusters at the edges of changes.
- **The control file** itself: 1.9 to 3.8 MB for a 969 MB image.

Full-size result with alignment: 16.0 MB, see
[alignment](alignment.md).
