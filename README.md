# Small delta updates for large images

zsync and [zsync2](https://github.com/AppImageCommunity/zsync2) update a large file by downloading only the blocks the user
does not already have. For live ISOs and other system images this can save most
of the download - or almost nothing, if the image is built without regard to it.
This repository collects how to build images so that it works, what each measure
gains and costs, and tools to repeat the measurements.

The examples come from a NextBSD live ISO (969 MB, mostly a compressed UFS2 root
file system). The principles apply to any OS; the text says what was not tried.

## Why a small change causes a large download

- zsync finds unchanged blocks at any offset. A file that merely moved costs
  little - as long as its bytes in the image are the same.
- Images are often compressed in fixed-size clusters. A cluster's compressed
  bytes depend on everything in it. If one file grows, every file behind it
  moves to other clusters, and all of them compress to different bytes.
- File system writers place files by name or directory order. A tree that
  changes with every build and sorts early shifts nearly the whole image.
- Image size, inode count and inode numbers often follow from the contents, so
  metadata changes too.

In the worked example, only 63 MB of 2.6 GB of files differed between two
builds, yet the update was 735 MB (76% of the ISO).

## Principles

1. Put what does not change first, what changes at every build last.
2. Contain changes: start large directory trees on a compression cluster
   boundary, so that a change does not move what follows.
3. Keep metadata stable: fixed or generously rounded image size, inode density,
   inode numbers, generation numbers, identifiers.
4. Do not ship what changes for no reason or does not belong there.
5. Measure on two real builds before and after.

## Effect and cost

Measured means a real build or real data; estimated means a model, see
[results](docs/results.md).

| Measure | Effect on the download | Cost | Status |
|---|---|---|---|
| Order files by age | 735 MB to 113 MB | a sorted manifest | measured on images rebuilt from two real builds |
| Same, two CI builds differing in rebuilt base libraries, package database and git metadata | 6.1 MB (0.6%) | - | measured |
| Align directory trees of 4 MB and more to clusters | changing part: 68 MB to 24 MB | patched file system writer, padding | estimated |
| Same, 1 MB and more | 68 MB to 13.6 MB | more padding | estimated |
| Same, 256 KB and more | 68 MB to 11.2 MB, compressed size unchanged | more padding | estimated |
| 256 KB and more, complete system written with the patched makefs | 16.0 MB in all | compressed size 878 instead of 885 MB | measured, against a made-up older version |
| Same, two real CI builds a few commits apart | 29.8 MB of 929 MB (3.2%), with zsync2 from the release server | - | measured |
| The same change in a squashfs image, 128 KB blocks, no ordering or alignment | 10.9 MB of 793 MB (1.4%) | none | measured, against a made-up older version |
| Smaller clusters, no alignment | none | image 3 to 12% larger | download measured on a test set, size estimated |
| zstd level 15 instead of 19 | 5% less | image 6.5% larger | same |

## Checklist

- [ ] Compare two consecutive builds file by file. Is what differs expected?
- [ ] No core dumps, logs, caches or large duplicates in the image.
- [ ] The unchanged base comes first in the image, fresh build output last.
- [ ] Directory order does not depend on names alone.
- [ ] Image size and inode count do not follow small changes.
- [ ] No random values or build times in places that need none.
- [ ] Large trees start on cluster boundaries (if the writer can).
- [ ] Cluster size and level chosen with download, image size and read speed in view.
- [ ] Every file reads back intact from the new image.
- [ ] A real zsync run from the old image gives a byte-identical new one.

## Contents

- [How zsync matches](docs/how-zsync-matches.md)
- [Clusters and small changes](docs/clusters-and-small-changes.md)
- [Ordering by age](docs/order-by-age.md)
- [Aligning directories to clusters](docs/alignment.md)
- [Stable metadata](docs/stable-metadata.md)
- [Cluster size and compression level](docs/cluster-size-and-level.md)
- [Git data](docs/git-data.md)
- [What to look for in the contents](docs/contents.md)
- [What is still large](docs/what-is-still-large.md)
- [Results, method and limits](docs/results.md)
- [zsync-friendly squashfs AppImages](docs/appimage.md): recommendations from
  measurements on eight applications
- [Other image formats](docs/other-systems.md)
- Skills: [build a delta-friendly ISO](skills/build-delta-friendly-iso/SKILL.md),
  [measure delta updates](skills/measure-delta-updates/SKILL.md)
- [Tools](research/README.md)
