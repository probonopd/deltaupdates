#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Local HTTP server with single and multi range requests, to run zsync against.
Listens on 127.0.0.1 only. --stats logs the bytes of the bodies sent and the ranges asked for."""
import argparse
import functools
import http.server
import os
import re
import uuid


class Handler(http.server.SimpleHTTPRequestHandler):
    stats = None

    def log_message(self, *args):
        pass

    def count(self, n, ranges):
        if self.stats:
            with open(self.stats, "a") as f:
                f.write("%s %d %d\n" % (self.path, n, ranges))

    def do_HEAD(self):
        self.serve(False)

    def do_GET(self):
        self.serve(True)

    def serve(self, body):
        path = self.translate_path(self.path)
        if not os.path.isfile(path):
            return self.send_error(404)
        size = os.path.getsize(path)
        ranges = []
        header = self.headers.get("Range", "")
        if header.startswith("bytes="):
            for part in header[6:].split(","):
                m = re.match(r"\s*(\d*)-(\d*)\s*$", part)
                if not m or not (m.group(1) or m.group(2)):
                    ranges = []
                    break
                first, last = m.group(1), m.group(2)
                if first:
                    s, e = int(first), int(last) if last else size - 1
                else:
                    s, e = max(0, size - int(last)), size - 1
                if s > min(e, size - 1):
                    return self.send_error(416)
                ranges.append((s, min(e, size - 1)))
        boundary = uuid.uuid4().hex
        parts = []  # (header bytes, start, length)
        tail = b""
        if len(ranges) > 1:
            for s, e in ranges:
                h = ("\r\n--%s\r\nContent-Type: application/octet-stream\r\n"
                     "Content-Range: bytes %d-%d/%d\r\n\r\n" % (boundary, s, e, size))
                parts.append((h.encode(), s, e - s + 1))
            tail = ("\r\n--%s--\r\n" % boundary).encode()
        else:
            s, e = ranges[0] if ranges else (0, size - 1)
            parts.append((b"", s, e - s + 1))
        length = sum(len(h) + n for h, _, n in parts) + len(tail)
        self.send_response(206 if ranges else 200)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if len(ranges) > 1:
            self.send_header("Content-Type", "multipart/byteranges; boundary=" + boundary)
        else:
            self.send_header("Content-Type", "application/octet-stream")
            if ranges:
                self.send_header("Content-Range", "bytes %d-%d/%d" % (s, e, size))
        self.end_headers()
        if not body:
            return
        self.count(length, len(ranges))
        with open(path, "rb") as f:
            for h, start, n in parts:
                self.wfile.write(h)
                f.seek(start)
                while n > 0:
                    buf = f.read(min(1 << 20, n))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    n -= len(buf)
        self.wfile.write(tail)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root")
    p.add_argument("-p", "--port", type=int, default=8765, help="0 picks a free one")
    p.add_argument("--stats", help="append 'path bytes ranges' for every response")
    p.add_argument("--port-file", help="write the port number here")
    a = p.parse_args()
    if a.stats:
        Handler.stats = os.path.abspath(a.stats)
    srv = http.server.ThreadingHTTPServer(
        ("127.0.0.1", a.port), functools.partial(Handler, directory=a.root))
    if a.port_file:
        with open(a.port_file, "w") as f:
            f.write("%d\n" % srv.server_address[1])
    srv.serve_forever()


if __name__ == "__main__":
    main()
