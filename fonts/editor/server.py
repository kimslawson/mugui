#!/usr/bin/env python3
"""Mug font editor: a local web app for the fonts in src/ (beside this folder).

    python3 editor/server.py [--port 8750]        (from the fonts folder)

Open http://127.0.0.1:8750. Saving writes src/<id>.json and
rebuilds that font (device file, BDF, catalogue entry, specimen sheet) and
the designer. Listens on 127.0.0.1 only.
"""

import argparse
import importlib
import io
import json
import os
import sys
import traceback
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import mugfont  # noqa: E402


def fresh():
    """The build tools as they are on disk now (they may have changed since the
    server started; a stale copy once saved a font without its palette)."""
    import catalogue
    importlib.reload(catalogue)
    return importlib.reload(mugfont)


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as fh:
                return self.send(200, fh.read(), "text/html; charset=utf-8")
        if self.path == "/api/fonts":
            fresh()
            ids = sorted(f[:-5] for f in os.listdir(mugfont.SRC) if f.endswith(".json"))
            return self.send(200, [{"id": i, "name": mugfont.load(i)["name"]} for i in ids])
        if self.path.startswith("/api/font/"):
            fid = os.path.basename(self.path[len("/api/font/"):])
            try:
                return self.send(200, fresh().load(fid))
            except FileNotFoundError:
                return self.send(404, {"error": "no font %s" % fid})
        self.send(404, {"error": "not found"})

    def do_PUT(self):
        if not self.path.startswith("/api/font/"):
            return self.send(404, {"error": "not found"})
        fid = os.path.basename(self.path[len("/api/font/"):])
        try:
            font = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if font.get("id") != fid:
                raise ValueError("font id %r doesn't match %r" % (font.get("id"), fid))
            mf = fresh()
            mf.save(font)
            log = io.StringIO()
            with redirect_stdout(log):
                mf.build([fid])
            self.send(200, {"ok": True, "message": log.getvalue().strip()})
        except Exception as e:
            traceback.print_exc()
            self.send(400, {"ok": False, "error": str(e)})

    def log_message(self, fmt, *args):
        sys.stderr.write("editor: " + fmt % args + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8750)
    port = ap.parse_args().port
    print("Mug font editor: http://127.0.0.1:%d" % port, flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
