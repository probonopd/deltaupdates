#!/bin/sh
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
#
# Builds FreeBSD's makefs (UFS only) on Linux, with align.patch. No FreeBSD
# source is part of this repository: it is fetched with git.
# Needs: git, gcc, libbsd-dev, patch.
set -eu

usage() {
    cat >&2 <<EOT
usage: build.sh [-b branch] [-r repository] [-s usr/src] [-n] <output-makefs>
  -b  FreeBSD branch or tag (default releng/15.1)
  -r  repository (default https://git.freebsd.org/src.git)
  -s  use this FreeBSD source tree instead of fetching (it is not modified)
  -n  do not apply align.patch
EOT
    exit 2
}

BRANCH=releng/15.1
REPO=https://git.freebsd.org/src.git
SRC=
PATCH=1
while getopts b:r:s:nh opt; do
    case $opt in
        b) BRANCH=$OPTARG ;;
        r) REPO=$OPTARG ;;
        s) SRC=$OPTARG ;;
        n) PATCH=0 ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))
[ $# -eq 1 ] || usage

HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
PARTS="usr.sbin/makefs contrib/mtree contrib/mknod lib/libnetbsd sys/ufs"

if [ -z "$SRC" ]; then
    SRC=$WORK/fetch
    git clone -q --depth 1 --filter=blob:none --sparse --branch "$BRANCH" "$REPO" "$SRC"
    # shellcheck disable=SC2046
    git -C "$SRC" sparse-checkout set --no-cone \
        $(for p in $PARTS; do echo "/$p/"; done) /sys/sys/queue.h
    git -C "$SRC" log -1 --format='FreeBSD source %H'
fi

# A private copy, so the patch and the edits do not touch the source tree.
mkdir -p "$WORK/src/sys/sys" "$WORK/include/sys" "$WORK/o"
for p in $PARTS; do
    mkdir -p "$WORK/src/$(dirname "$p")"
    cp -R "$SRC/$p" "$WORK/src/$p"
done
cp "$SRC/sys/sys/queue.h" "$WORK/include/sys/queue.h"
ln -s "$WORK/src/sys/ufs" "$WORK/include/ufs"
cd "$WORK/src"
[ $PATCH -eq 0 ] || patch -s -p1 < "$HERE/align.patch"
# Linux has no file flags in struct stat.
sed -i 's/\(HAVE_STRUCT_STAT_ST_FLAGS[[:space:]]*\)1/\10/' usr.sbin/makefs/makefs.h

M=usr.sbin/makefs
n=0
for f in $M/ffs.c $M/makefs.c $M/mtree.c $M/walk.c $M/ffs/*.c \
    sys/ufs/ffs/ffs_tables.c lib/libnetbsd/strsuftoll.c lib/libnetbsd/efun.c \
    "$HERE/shims/shims.c"; do
    n=$((n + 1))
    # Only a missing declaration matters: it cuts large numbers and pointers short.
    "${CC:-gcc}" -c -O2 -Wno-all -Werror=implicit-function-declaration -std=gnu11 -DHAVE_STRUCT_STAT_ST_FLAGS=0 \
        -include "$HERE/shims/compat.h" -I"$HERE/shims" -I"$WORK/include" \
        -I$M -I$M/ffs -Icontrib/mtree -Icontrib/mknod -Ilib/libnetbsd \
        "$f" -o "$WORK/o/$n.o" 2>"$WORK/log" || { cat "$WORK/log" >&2; exit 1; }
done
"${CC:-gcc}" -o "$OUT" "$WORK"/o/*.o -lbsd
echo "wrote $OUT"
