#!/bin/sh
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
#
# Run a real zsync client against a local server: update OLD to NEW, check the
# result byte by byte and say how many bytes the server sent.
set -eu

usage() {
    cat >&2 <<EOT
usage: zsync_trial.sh [-b blocksize] [-c client] [-w workdir] OLD NEW
  -b  block size for zsyncmake (default: zsyncmake's choice)
  -c  client, "zsync" (default) or a path to zsync2
  -w  directory for temporary files (needs room for NEW; default: \$TMPDIR)
EOT
    exit 2
}

BLOCK='' CLIENT=zsync WORKROOT=${TMPDIR:-/tmp}
while getopts b:c:w:h opt; do
    case $opt in
        b) BLOCK=$OPTARG ;;
        c) CLIENT=$OPTARG ;;
        w) WORKROOT=$OPTARG ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))
[ $# -eq 2 ] || usage

HERE=$(cd "$(dirname "$0")" && pwd)
OLD=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
NEW=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
WORKROOT=$(cd "$WORKROOT" && pwd)
WORK=$(mktemp -d "$WORKROOT/zsync-trial.XXXXXX")
PID=''
trap '[ -z "$PID" ] || kill "$PID" 2>/dev/null; rm -rf "$WORK"' EXIT

mkdir "$WORK/www" "$WORK/run"
ln -s "$NEW" "$WORK/www/new.img"
# shellcheck disable=SC2086
zsyncmake ${BLOCK:+-b $BLOCK} -u new.img -o "$WORK/www/new.img.zsync" "$NEW" >/dev/null

python3 "$HERE/rangeserver.py" "$WORK/www" -p 0 --port-file "$WORK/port" \
    --stats "$WORK/stats" &
PID=$!
n=0
while [ ! -s "$WORK/port" ]; do
    n=$((n + 1))
    [ $n -lt 100 ] || { echo "server did not start" >&2; exit 1; }
    sleep 0.1
done
URL=http://127.0.0.1:$(cat "$WORK/port")/new.img.zsync

# the server is local: a proxy from the environment must not be used
(cd "$WORK/run" && env -u http_proxy -u HTTP_PROXY \
    "$CLIENT" -i "$OLD" -o "$WORK/run/out.img" "$URL") >"$WORK/client.log" 2>&1 ||
    { cat "$WORK/client.log" >&2; exit 1; }

if cmp -s "$WORK/run/out.img" "$NEW"; then
    echo "result: identical to NEW"
else
    echo "result: DIFFERS from NEW ($(wc -c <"$WORK/run/out.img") vs $(wc -c <"$NEW") bytes)"
    STATUS=1
fi
awk -v total="$(wc -c <"$NEW")" '
    $1 ~ /\.zsync$/ { control += $2; next }
    { data += $2 }
    END { printf "control file: %d bytes\ndata: %d bytes of %d = %.1f%%\n",
                 control, data, total, total ? 100 * data / total : 0 }' "$WORK/stats"
exit "${STATUS:-0}"
