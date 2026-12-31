<!-- SPDX-License-Identifier: BSD-2-Clause -->
# zsync-friendly squashfs AppImages

Measured with the real zsync 0.6.2 client on eight applications, two releases of
each. The images were unpacked, repacked old and new with the same `mksquashfs`
settings, and updated against a local server.

## Recommendations

**1. Use zstd with 128 KB blocks.** This is what appimagetool does by default, at
level 15, so there is nothing to set. Larger blocks or other compressors can make
updates smaller, but reading gets slower (see the times below).

Level 22 reads as fast and gives about 1% smaller updates (LibreOffice 3.8%,
Krita none) and images under 1% smaller, but packing takes 3 to 4 times as long:

    appimagetool --mksquashfs-opt -Xcompression-level --mksquashfs-opt 22 AppDir

If slower reads are acceptable, add 256 KB blocks:

    appimagetool --mksquashfs-opt -Xcompression-level --mksquashfs-opt 22 \
                 --mksquashfs-opt -b --mksquashfs-opt 256K AppDir

Against level 15 with 128 KB blocks this gave 3% less download and 4% smaller
images (geometric means of eight; ImHex 6% less download). A block then takes
about 1.8 times as long to decompress (0.42 against 0.23 ms).

**2. If you publish gzip, switch to zstd.** With level 15 and 128 KB blocks
QOwnNotes gets 9% less download and a 9% smaller image, LibreOffice 14% and 8%.
Check the runtime first: it must be able to
read zstd. LibreOffice's published runtime is an older one (it needs
libfuse 2) that shows no zstd support, so it must be replaced too.

**3. If you must stay with gzip, use 128 KB blocks.** 1 MB blocks cost up to 25%
more download (Krita 53 against 43 MB, Prism 10.5 against 8.5).

**4. Use 1 MB blocks only if nearly everything changes each release.** With zstd
22 they help ImHex (96 against 105 MB) and PhotoCraft (215 against 226), and hurt
Krita (39.8 against 36.2) and LibreOffice (153 against 145). Each block takes
about 1.5 ms to decompress.

**5. xz: smallest, but check the runtime.** xz with 128 KB blocks downloaded 3%
less than zstd 15 on average, with 8% smaller images, but LibreOffice and FreeCAD
got worse, and a block takes 7 times as long to decompress. The current static
runtime lists only zlib and zstd among its libraries, so an xz image will
probably not mount with it (not tried). `appimagetool --comp xz` picks 16 KB
blocks, which lose the advantage: 6% more download and 6% larger images than zstd
15 with 128 KB. If you publish that, moving to zstd gains on both.

**6. Do not use lz4 or lzo.** Images are 17 to 28% larger than with zstd. A few
downloads are smaller (PhotoCraft with lzo and 1 MB: 191 MB), at a large cost for
first downloads.

**7. Leave the zsync block size alone.** `zsyncmake`'s choice (2 or 4 KB) was
within 1.5% of the best of 1 to 128 KB on all eight. 128 KB blocks cost up to 64%
more (FreeCAD).

**8. Not worth it for download size:** `-no-fragments` (within 1% on average,
images 2% larger) and fixed file times (no difference in six applications).

**9. Know the limit set by the contents.** Packing cannot help if the files
really change. ImHex changed 65% of its bytes between patch releases,
LibreOffice 68%, PhotoCraft nearly 100% (two Rust binaries). PhotoCraft still
needed 75% of its size with no compression at all, and its published update from
0.24.5 to 0.24.6 downloaded 97%. For such projects, look at the build: compare
two releases file by file before tuning the image. Which build options make
binaries more stable was not tested.

## The applications

| Application | Old, new | Published as | Changed bytes in files | Published update downloads |
|---|---|---|---:|---:|
| neovim | 0.12.6, 0.12.7 | zstd, 128 KB | 32% | 4.9 of 11.5 MB (43%) |
| QOwnNotes | 26.12.10, 26.12.11 | gzip, 128 KB | 10% | 8.5 of 67 MB (13%) |
| Prism Launcher | 11.1.0, 11.1.1 | zstd, 1 MB | 13% | 7.7 of 108 MB (7%) |
| PhotoCraft | 0.24.6, 0.25.0 | zstd, 128 KB | ~100% | 234 of 239 MB (98%) |
| ImHex | 1.38.0, 1.38.1 | zstd, 128 KB | 65% | 112 of 190 MB (59%) |
| LibreOffice basic | 26.8.3.1, 26.8.4.1 | gzip, 128 KB | 68% | 175 of 303 MB (58%) |
| Krita | 5.3.4.1, 5.3.5 | zstd, 128 KB | 24% | 36 of 382 MB (10%) |
| FreeCAD | 1.1.3, 1.1.4 | zstd 22, 128 KB | 7% | 24 of 821 MB (3%) |

"Changed bytes" counts whole files whose contents are not in the old release.
LibreOffice comes from appimages.libreitalia.org, Krita from download.kde.org
(it publishes a zsync file for the latest release; for the older one it was made
here), the others from the projects' GitHub releases.

## Download in MB (data and .zsync file)

| Setting | neovim | QOwnNotes | Prism | PhotoCraft | ImHex | LibreOffice | Krita | FreeCAD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| zstd22-256K | 4.9 | 7.5 | 7.5 | 226.1 | 105.1 | 144.8 | 36.2 | 23.8 |
| zstd22-128K | 4.9 | 7.6 | 7.6 | 232.9 | 110.9 | 145.1 | 36.5 | 24.1 |
| zstd22-1M | 5.1 | 6.9 | 8.2 | 215.3 | 95.7 | 152.6 | 39.8 | 24.4 |
| zstd15-16K | 4.9 | 8.3 | 7.9 | 264.7 | 129.0 | 167.9 | 39.2 | 27.4 |
| zstd15-64K | 4.9 | 8.0 | 7.7 | 242.3 | 117.3 | 152.8 | 37.1 | 25.6 |
| zstd15-128K | 4.9 | 7.7 | 7.7 | 233.6 | 112.0 | 150.6 | 36.4 | 24.3 |
| zstd15-256K | 4.9 | 7.5 | 7.6 | 226.9 | 106.2 | 150.5 | 36.6 | 24.3 |
| zstd15-1M | 5.5 | 7.3 | 7.7 | 230.5 | 105.8 | 153.6 | 39.3 | 23.9 |
| gzip9-16K | 5.1 | 8.9 | 8.5 | 278.6 | 140.1 | 188.7 | 43.2 | - |
| gzip9-64K | 5.1 | 8.6 | 8.3 | 260.8 | 131.1 | 174.7 | 42.0 | - |
| gzip9-128K | 5.2 | 8.5 | 8.5 | 257.2 | 130.0 | 174.6 | 42.7 | 30.5 |
| gzip9-256K | 5.4 | 8.4 | 8.8 | 255.6 | 129.4 | 177.2 | 44.3 | - |
| gzip9-1M | 5.8 | 8.4 | 10.5 | 254.3 | 130.6 | 193.0 | 53.4 | 37.2 |
| xz-16K | 4.6 | 8.0 | 7.5 | 253.0 | 123.4 | 192.1 | 37.5 | 26.6 |
| xz-128K | 4.3 | 7.1 | 7.1 | 217.1 | 102.6 | 178.9 | 34.4 | 25.6 |
| xz-1M | 4.7 | 6.5 | 8.1 | 199.9 | 87.6 | 177.4 | 40.5 | 28.9 |
| lz4-128K | 5.5 | 8.8 | 8.8 | 256.5 | 153.0 | 175.3 | 42.9 | 28.8 |
| lz4-1M | 5.4 | 7.5 | 8.5 | 204.1 | 142.2 | 166.9 | 41.5 | - |
| lzo-128K | 5.0 | 8.0 | 8.2 | 230.7 | 140.9 | 162.0 | 39.1 | 26.4 |
| lzo-1M | 5.0 | 6.9 | 8.0 | 191.5 | 133.0 | 155.0 | 38.1 | - |
| zstd15-128K-nofrag | 4.8 | 7.7 | 7.6 | 233.6 | 111.5 | 150.0 | 36.3 | 24.2 |
| zstd15-16K-nofrag | 4.9 | 8.3 | 7.9 | 264.7 | 129.0 | 167.7 | 39.1 | - |
| zstd15-128K-time0 | 4.9 | 7.7 | 7.7 | 233.6 | 112.0 | 150.6 | - | - |
| uncompressed-128K | 8.6 | 14.8 | 17.5 | 418.2 | 312.6 | 416.3 | - | - |

## Image size in MB

| Setting | neovim | QOwnNotes | Prism | PhotoCraft | ImHex | LibreOffice | Krita | FreeCAD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| zstd22-256K | 11.1 | 58.6 | 103.8 | 231.3 | 179.4 | 272.6 | 367.3 | 794.0 |
| zstd22-128K | 11.4 | 60.6 | 105.6 | 237.8 | 187.9 | 278.5 | 378.6 | 820.8 |
| zstd22-1M | 10.6 | 53.1 | 101.1 | 220.1 | 164.6 | 261.4 | 344.5 | 748.2 |
| zstd15-16K | 12.8 | 68.1 | 112.0 | 270.3 | 216.4 | 303.0 | 422.2 | 951.9 |
| zstd15-64K | 11.9 | 63.8 | 108.7 | 247.8 | 199.4 | 288.3 | 395.6 | 867.1 |
| zstd15-128K | 11.5 | 61.1 | 106.1 | 239.2 | 189.7 | 280.2 | 381.7 | 828.5 |
| zstd15-256K | 11.2 | 59.1 | 104.3 | 232.5 | 181.1 | 274.2 | 370.0 | 801.1 |
| zstd15-1M | 11.5 | 58.6 | 107.6 | 236.3 | 185.2 | 280.9 | 373.8 | 818.9 |
| gzip9-16K | 13.3 | 71.8 | 115.7 | 283.8 | 232.2 | 318.7 | 446.1 | - |
| gzip9-64K | 12.5 | 67.9 | 112.7 | 265.3 | 218.2 | 305.9 | 423.3 | - |
| gzip9-128K | 12.3 | 67.0 | 111.9 | 261.3 | 215.2 | 303.2 | 418.4 | 935.1 |
| gzip9-256K | 12.3 | 66.6 | 111.6 | 259.4 | 213.7 | 301.8 | 415.8 | - |
| gzip9-1M | 12.2 | 66.3 | 111.3 | 257.9 | 212.5 | 300.7 | 414.0 | 921.4 |
| xz-16K | 12.5 | 63.6 | 106.9 | 258.4 | 204.3 | 292.7 | 405.3 | 911.8 |
| xz-128K | 10.8 | 55.1 | 99.5 | 221.9 | 171.8 | 263.1 | 355.9 | 760.5 |
| xz-1M | 10.0 | 48.0 | 95.3 | 204.1 | 149.2 | 246.1 | 321.9 | 688.9 |
| lz4-128K | 14.8 | 79.2 | 125.1 | 293.4 | 258.8 | 349.7 | 481.9 | 1115.0 |
| lz4-1M | 14.3 | 76.7 | 123.0 | 284.4 | 250.3 | 341.7 | 469.0 | - |
| lzo-128K | 13.8 | 73.8 | 119.1 | 278.6 | 239.0 | 329.0 | 452.1 | 1035.6 |
| lzo-1M | 13.6 | 72.5 | 118.0 | 273.4 | 234.5 | 324.9 | 444.7 | - |
| zstd15-128K-nofrag | 12.2 | 61.5 | 106.4 | 239.3 | 192.1 | 285.2 | 390.2 | 839.5 |
| zstd15-16K-nofrag | 13.1 | 68.3 | 112.1 | 270.3 | 217.1 | 305.1 | 423.8 | - |
| zstd15-128K-time0 | 11.5 | 61.1 | 106.1 | 239.2 | 189.7 | 280.2 | - | - |
| uncompressed-128K | 37.3 | 182.0 | 211.8 | 555.5 | 627.1 | 736.0 | - | - |

The number is the zstd or gzip level. xz used `mksquashfs` defaults (xz-16K with
`-Xdict-size 100%`, as appimagetool does), lz4 `-Xhc`, lzo its defaults.

## Time to decompress one block

Median over 120 samples of Krita's files, one core of a 2.1 GHz Xeon, using
Python libraries, not the runtime; lzo was not timed. Compare rows, not absolute
values. Application start-up was not measured.

| Compressor | 128 KB | 256 KB | 1 MB |
|---|---:|---:|---:|
| lz4 high compression | 0.05 ms | 0.11 ms | 0.53 ms |
| zstd 15 | 0.23 ms | 0.42 ms | 1.24 ms |
| zstd 22 | 0.24 ms | 0.42 ms | 1.51 ms |
| gzip 9 | 0.61 ms | 1.17 ms | 4.58 ms |
| xz | 1.74 ms | 3.34 ms | 12.66 ms |

## How it was checked

- Every zsync output was compared byte by byte with the new image.
- Repacking with each project's own settings gave the same download as the
  published files (to 0.1 MB), so the repacks stand for the real images.
- For zstd 22 with 256 KB, each new image was extracted again and its contents
  compared with the originals. Owners were set to root, as appimagetool does.

## Limits

- One pair of releases per application (PhotoCraft's patch pair only as
  published). Another pair can behave differently.
- No repacked AppImage was mounted or started.
- zsync2 was not tried. The server was local, so the cost of range requests over
  a network was not measured.
- File order (`-sort`), EROFS and DwarFS were not tried.

## Repeat it

    research/zsync_measure.py old.AppImage new.AppImage
    research/appimage_repack.py old.AppImage new.AppImage \
        -s asis,zstd:22:256K,zstd:22:128K,xz:128K

All figures: [settings](../research/data/appimage-settings.jsonl),
[zsync block sizes](../research/data/appimage-zsync-blocksize.jsonl).
