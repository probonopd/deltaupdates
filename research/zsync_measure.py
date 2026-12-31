#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Run the real zsync client from OLD to NEW for one or more block sizes, against
a local server, and report what went over the wire as one JSON line each. The
result is compared with NEW byte by byte."""
import argparse
import filecmp
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def measure(old, new, block=None, workdir=None, client="zsync"):
    """block None: zsyncmake's own choice. Sizes are bytes."""
    old, new = os.path.abspath(old), os.path.abspath(new)
    with tempfile.TemporaryDirectory(dir=workdir) as work:
        www, run = os.path.join(work, "www"), os.path.join(work, "run")
        os.mkdir(www)
        os.mkdir(run)
        os.symlink(new, os.path.join(www, "new.img"))
        control = os.path.join(www, "new.img.zsync")
        cmd = ["zsyncmake", "-u", "new.img", "-o", control]
        if block:
            cmd += ["-b", str(block)]
        subprocess.run(cmd + [new], check=True, capture_output=True)
        with open(control, "rb") as f:
            head = dict(line.decode().split(": ", 1) for line in
                        f.read(1024).split(b"\n\n")[0].splitlines())
        stats, portfile = os.path.join(work, "stats"), os.path.join(work, "port")
        server = subprocess.Popen(
            [sys.executable, os.path.join(HERE, "rangeserver.py"), www, "-p", "0",
             "--port-file", portfile, "--stats", stats])
        try:
            for _ in range(100):
                if os.path.exists(portfile) and os.path.getsize(portfile):
                    break
                time.sleep(0.1)
            else:
                raise RuntimeError("server did not start")
            with open(portfile) as f:
                url = "http://127.0.0.1:%s/new.img.zsync" % f.read().strip()
            env = {k: v for k, v in os.environ.items()
                   if k.lower() not in ("http_proxy", "https_proxy")}
            out = os.path.join(run, "out.img")
            start = time.monotonic()
            subprocess.run([client, "-i", old, "-o", out, url], check=True,
                           cwd=run, env=env, capture_output=True)
            seconds = time.monotonic() - start
            identical = filecmp.cmp(out, new, shallow=False)
        finally:
            server.terminate()
            server.wait()
        data = requests = ranges = 0
        if os.path.exists(stats):
            with open(stats) as f:
                for line in f:
                    path, n, r = line.rsplit(" ", 2)
                    if not path.endswith(".zsync"):
                        data, requests, ranges = data + int(n), requests + 1, ranges + int(r)
        return {"block": int(head["Blocksize"]), "hash_lengths": head["Hash-Lengths"],
                "size": os.path.getsize(new), "control": os.path.getsize(control),
                "data": data, "requests": requests, "ranges": ranges,
                "identical": identical, "seconds": round(seconds, 2)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("-b", "--block", help="block sizes, e.g. 2048,4096 (default: zsyncmake's)")
    p.add_argument("-w", "--workdir", help="needs room for NEW")
    p.add_argument("-c", "--client", default=shutil.which("zsync") or "zsync")
    a = p.parse_args()
    bad = False
    for block in (a.block.split(",") if a.block else [None]):
        r = measure(a.old, a.new, block and int(block), a.workdir, a.client)
        bad = bad or not r["identical"]
        print(json.dumps(r), flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
