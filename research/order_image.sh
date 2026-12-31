#!/bin/sh
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
#
# Make a UFS2 image of a directory so that two builds have as much in common as
# possible: what is older than SINCE is written first, what is newer last, and
# large directories start on a cluster boundary. No file is named here.
#
# makefs writes the files in the order of the manifest, so every file that grows
# or shrinks moves all that follow. A directory's files stay together, therefore
# directories are ordered by the share of new contents in them, then by name.
# Needs bsdtar, awk and, for -a, a makefs with align.patch (makefs-linux/).
set -eu

usage() {
    cat >&2 <<EOT
usage: order_image.sh -t since [options] <rootfs> <image>
  -t  epoch seconds: the moment the build of the changing part began
  -m  makefs to use (default: makefs)
  -a  align directory trees of at least this many bytes (default 262144, 0 = off)
  -c  boundary, the compression cluster size, a multiple of the UFS block size
      (default 1015808 = 31 blocks of 32768)
  -d  bytes per inode (default 16384)
  -r  round the image size up to a multiple of this, makefs -R (default 256m)
  -l  file system label (default rootfs)
  -M  keep the manifest here
EOT
    exit 2
}

SINCE='' MAKEFS=makefs ALIGN_FROM=262144 CLUSTER=1015808 DENSITY=16384 ROUND=256m
LABEL=rootfs KEEP=''
while getopts t:m:a:c:d:r:l:M:h opt; do
    case $opt in
        t) SINCE=$OPTARG ;;
        m) MAKEFS=$OPTARG ;;
        a) ALIGN_FROM=$OPTARG ;;
        c) CLUSTER=$OPTARG ;;
        d) DENSITY=$OPTARG ;;
        r) ROUND=$OPTARG ;;
        l) LABEL=$OPTARG ;;
        M) KEEP=$OPTARG ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))
[ $# -eq 2 ] && [ -n "$SINCE" ] || usage

ROOTFS=$1
IMAGE=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
MANIFEST=$IMAGE.mtree
case $MAKEFS in */*) MAKEFS=$(cd "$(dirname "$MAKEFS")" && pwd)/$(basename "$MAKEFS") ;; esac
[ -z "$KEEP" ] || KEEP=$(cd "$(dirname "$KEEP")" && pwd)/$(basename "$KEEP")

cd "$ROOTFS"

# A path in the manifest is encoded and has no blanks. The sort key repeats, for
# each directory on the way to a file, its share of new contents and its name.
# \001 and \002 sort before everything a name can hold and in this order, so a
# directory is followed by all that is in it.
bsdtar -cf "$MANIFEST.unsorted" --format=mtree --one-file-system \
    --options '!all,type,uid,gid,mode,flags,link,time,size' .
awk -v since="$SINCE" -v align_from="$ALIGN_FROM" '
    /^#/ { next }
    {
        size = time = 0
        type = ""
        line = $1
        for (i = 2; i <= NF; i++) {
            if ($i ~ /^size=/) { size = substr($i, 6); continue }
            if ($i ~ /^time=/) time = substr($i, 6) + 0
            if ($i ~ /^type=/) type = substr($i, 6)
            line = line " " $i
        }
        if (type == "socket") next
        paths[++count] = $1
        lines[count] = line
        if (type == "dir") { directory[$1]; next }
        for (path = $1; path != "."; sub(/\/[^\/]*$/, "", path)) {
            total[path] += size + 1
            if (time > since) fresh[path] += size + 1
        }
    }
    END {
        for (n = 1; n <= count; n++) {
            depth = split(paths[n], names, "/")
            path = names[1]
            key = ""
            for (i = 2; i <= depth; i++) {
                path = path "/" names[i]
                rank = (path in fresh) ? 1 + fresh[path] / total[path] : 0
                key = key "\002" sprintf("%.6f", rank) names[i]
            }
            if (align_from > 0 && (path in directory) && total[path] >= align_from)
                lines[n] = lines[n] " tags=align"
            print key "\001" lines[n]
        }
    }' "$MANIFEST.unsorted" >"$MANIFEST.keyed"
LC_ALL=C sort -o "$MANIFEST.keyed" "$MANIFEST.keyed"
{ echo "#mtree"; cut -d "$(printf '\001')" -f 2- "$MANIFEST.keyed"; } >"$MANIFEST"
rm "$MANIFEST.unsorted" "$MANIFEST.keyed"
[ -z "$KEEP" ] || cp "$MANIFEST" "$KEEP"

OPTIONS=version=2,label=$LABEL,density=$DENSITY
[ "$ALIGN_FROM" -eq 0 ] || OPTIONS=$OPTIONS,align=$CLUSTER
# By default the size of the image and the number of inodes follow from the
# contents, and with them the place of everything. Rounding up and a fixed
# density damp that; empty space compresses to next to nothing.
"$MAKEFS" -t ffs -B little -R "$ROUND" -o "$OPTIONS" "$IMAGE" "$MANIFEST"
rm "$MANIFEST"
