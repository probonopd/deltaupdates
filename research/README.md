<!-- SPDX-License-Identifier: BSD-2-Clause -->
# Tools

Python 3.9+ with `numpy` and `zstandard`. No test data is included;
`make_synthetic.py` makes some. Each tool has `--help` or a usage text.

| Tool | Purpose |
|---|---|
| `inspect_image.py` | list ISO files and uzip figures, list, extract and verify the file system |
| `compare_files.py` | files that differ between two builds; core dumps; repeated files |
| `block_delta.py` | blocks of one file not found at any offset of another, optionally after clustering |
| `layout_experiment.py` | model of file order, alignment, cluster size and level |
| `cluster_size.py` | estimated compressed size and decompression time per cluster size |
| `make_older.py` | make up an older version of a tree |
| `git_packs.py` | how much of a git pack changes between two commits |
| `check_ufs.py` | consistency check of a raw UFS2 image, for systems without `fsck_ffs` |
| `order_image.sh` | UFS2 image in age order, with aligned directories (needs bsdtar, makefs) |
| `zsync_trial.sh` | run zsync or zsync2 against a local server and check the result |
| `zsync_measure.py` | run zsync against a local server; bytes, requests and ranges as JSON |
| `appimage_repack.py` | repack two AppImages with chosen squashfs settings and measure each (needs squashfs-tools) |
| `rangeserver.py` | local HTTP server with range requests |
| `make_uzip.py` | write mkuzip's format on systems without mkuzip, for experiments |
| `make_synthetic.py` | small synthetic pair of trees |
| `imagelib.py`, `blockmatch.py` | shared code |
| `makefs-linux/` | build FreeBSD's makefs on Linux (fetches the sources), with `align.patch` |

## Try it

    ./make_synthetic.py /tmp/syn
    makefs-linux/build.sh /tmp/makefs
    for v in old new; do
        ./order_image.sh -t 1799998000 -m /tmp/makefs /tmp/syn/$v /tmp/$v.ufs
        ./make_uzip.py -d /tmp/$v.ufs /tmp/$v.uzip
        ./inspect_image.py verify /tmp/$v.uzip /tmp/syn/$v
    done
    ./compare_files.py /tmp/old.uzip /tmp/new.uzip
    ./zsync_trial.sh /tmp/old.uzip /tmp/new.uzip

`verify` compares owners; images made from a tree you do not own as root keep
your user and group.

## What has been run

On Linux (x86-64, gcc 13, bsdtar 3.7, zsync 0.6.2, zsync2), with synthetic input: all of
the above and every tool in the table. The makefs build used FreeBSD
releng/15.1. In addition, the uzip and UFS2 reader read a real live ISO made by
`mkuzip` and `makefs`: all clusters decompressed and the checksums of its 26 git
packs matched.

Not run: `git_packs.py` against a remote server
(only a local `file://` repository); the output of `make_uzip.py` with the
FreeBSD kernel.

## Limits

- UFS2 little-endian only. ISO9660 names from Rock Ridge or the plain records.
- `block_delta.py` and friends model zsync: no requirement of consecutive
  matches, so they may find a little more than zsync does.
- The tools hold much in memory; `layout_experiment.py` needs several times the
  size of the trees.
- Read only images you trust as much as their source; `extract` refuses unsafe
  names but the readers are not hardened against malformed images.
