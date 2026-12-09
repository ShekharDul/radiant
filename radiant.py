"""Open a local Radiant session by title."""

import argparse
import hashlib
import json
import math
import os
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4


PAGE = Path(__file__).with_name("workspace.html")


class Workspace(BaseHTTPRequestHandler):
    def reply(self, data, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address:
            self.send_error(403)
        elif self.path == "/":
            self.reply(PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/session":
            self.reply(json.dumps(self.server.session).encode(), "application/json")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/session":
            self.send_error(404)
            return
        if self.headers.get("Origin") != "http://" + self.server.address:
            self.send_error(403)
            return
        length = self.headers.get("Content-Length", "")
        if not length.isdecimal() or int(length) > 4 * 1024 * 1024:
            self.send_error(413)
            return
        try:
            edit = json.loads(self.rfile.read(int(length)))
            nodes = edit["nodes"]
            if not isinstance(nodes, list):
                raise ValueError()
            ids = set()
            for node in nodes:
                if (not isinstance(node["id"], str) or not node["id"] or node["id"] in ids
                        or not isinstance(node["text"], str)
                        or not all(type(node[k]) in (int, float) and math.isfinite(node[k])
                                   for k in ("x", "y"))):
                    raise ValueError()
                ids.add(node["id"])
            parents = {node["id"]: node["parentId"] for node in nodes}
            verified = set()
            for node_id in parents:
                chain = set()
                while node_id is not None and node_id not in verified:
                    if node_id not in parents or node_id in chain:
                        raise ValueError()
                    chain.add(node_id)
                    node_id = parents[node_id]
                verified.update(chain)
            revision = edit["revision"]
        except (ValueError, TypeError, KeyError, OverflowError):
            self.send_error(400)
            return

        session = self.server.session
        path = self.server.path
        try:
            # A second launcher can open the same title. Serialize its disk check and write.
            with tempfile.TemporaryDirectory(dir=path.parent) as work:
                draft = Path(work) / "session.json"
                updated = {**session, "nodes": nodes, "revision": str(uuid4())}
                draft.write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")
                lock = path.with_suffix(".lock")
                try:
                    lock.touch(exist_ok=False)
                except FileExistsError:
                    self.send_error(409, "Another save is in progress")
                    return
                try:
                    current = read_session(path, session["title"])
                    if current["revision"] != revision:
                        self.server.session = current
                        self.send_error(409, "Session changed on disk")
                        return
                    os.replace(draft, path)
                finally:
                    lock.unlink()
            self.server.session = updated
            self.reply(json.dumps({"revision": updated["revision"]}).encode(), "application/json")
        except (OSError, ValueError):
            self.send_error(500, "Could not save the session")


def read_session(path, title):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"id": path.stem, "title": title, "revision": None, "nodes": []}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("title", help="Title to create or reopen")
    parser.add_argument("--data-dir", type=Path, default=Path.home() / ".radiant" / "sessions")
    args = parser.parse_args()
    title = args.title.strip()
    if not title:
        parser.error("Enter a session title")
    args.data_dir.mkdir(parents=True, exist_ok=True)
    path = args.data_dir / (hashlib.sha256(title.encode()).hexdigest() + ".json")
    with HTTPServer(("127.0.0.1", 0), Workspace) as server:
        server.address = f"127.0.0.1:{server.server_port}"
        server.path = path
        server.session = read_session(path, title)
        print(f"Open http://{server.address}/ in your coding agent.\nSession file: {path}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
