"""Run a one-thought browser compatibility check using Python 3."""

import json
import tempfile
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs


class Probe(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        saved = self.server.note.read_text(encoding="utf-8") if self.server.note.exists() else ""
        page = f"""<!doctype html><meta charset="utf-8"><title>Radiant compatibility check</title>
        <h1>Radiant compatibility check</h1><form method="post">
        <label>Test thought <input name="thought" required maxlength="240"
        value="{escape(saved, quote=True)}"></label>
        <button>Save thought</button></form>"""
        data = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/" or self.headers.get("Origin") != self.server.origin:
            self.send_error(403)
            return
        length = self.headers.get("Content-Length", "")
        if not length.isdecimal() or int(length) > 4096:
            self.send_error(400)
            return
        fields = parse_qs(self.rfile.read(int(length)).decode("ascii", errors="replace"))
        thought = fields.get("thought", [""])[0]
        if not thought.strip() or len(thought) > 240:
            self.send_error(400)
            return
        self.server.note.write_text(thought, encoding="utf-8")
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="radiant-probe-") as folder:
        with HTTPServer(("127.0.0.1", 0), Probe) as server:
            server.note = Path(folder) / "thought.txt"
            server.origin = f"http://127.0.0.1:{server.server_port}"
            print(json.dumps({"url": server.origin, "file": str(server.note)}), flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
