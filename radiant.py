"""Open a local Radiant session by title."""

import argparse
import hashlib
import json
import math
import os
import tempfile
from contextlib import contextmanager
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4


PAGE = Path(__file__).with_name("workspace.html")


@contextmanager
def save_lock(path):
    # Keep the sidecar in place. The OS releases its lock even if the process dies.
    with path.with_suffix(".guard").open("a+b") as guard:
        guard.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(guard.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(guard, fcntl.LOCK_EX)
        yield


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
            payload = {**self.server.session, "projectName": self.server.project_name}
            self.reply(json.dumps(payload).encode(), "application/json")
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
            theme = edit.get("theme", self.server.session["theme"])
            if theme not in ("light", "dark"):
                raise ValueError()
            colours = edit.get("colours", self.server.session.get("colours"))
            if colours is not None:
                if not isinstance(colours, dict) or set(colours) != {"paper", "text"}:
                    raise ValueError()
                for hsv in colours.values():
                    if (not isinstance(hsv, list) or len(hsv) != 3
                            or not all(type(value) in (int, float) and 0 <= value <= limit
                                       for value, limit in zip(hsv, (360, 100, 100)))):
                        raise ValueError()
        except (ValueError, TypeError, KeyError, OverflowError):
            self.send_error(400)
            return

        session = self.server.session
        path = self.server.path
        try:
            # A second launcher can open the same title. Serialize its disk check and write.
            with tempfile.TemporaryDirectory(dir=path.parent) as work:
                draft = Path(work) / "session.json"
                updated = {**session, "nodes": nodes, "theme": theme, "revision": str(uuid4())}
                if colours is not None:
                    updated["colours"] = colours
                draft.write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")
                with save_lock(path):
                    current = read_session(path, session["title"])
                    if current["revision"] != revision:
                        self.server.session = current
                        self.send_error(409, "Session changed on disk")
                        return
                    os.replace(draft, path)
            self.server.session = updated
            self.reply(json.dumps({"revision": updated["revision"]}).encode(), "application/json")
        except (OSError, ValueError):
            self.send_error(500, "Could not save the session")


def read_session(path, title):
    if path.exists():
        session = json.loads(path.read_text(encoding="utf-8"))
        session.setdefault("theme", "light")
        return session
    return {"id": path.stem, "title": title, "revision": None, "nodes": [], "theme": "light"}


def select_session(directory, title, create_new, session_id):
    key = hashlib.sha256(title.encode()).hexdigest()
    original = directory / (key + ".json")
    if create_new:
        return directory / f"{key}-{uuid4().hex}.json"
    matches = sorted(directory.glob(f"{key}-*.json"))
    if original.exists():
        matches.insert(0, original)
    if session_id:
        for path in matches:
            if path.stem == session_id:
                return path
        raise ValueError("No saved session with that title and ID.")
    if len(matches) < 2:
        return matches[0] if matches else original
    choices = [f"Choose a saved session named {title!r}. Run again with --id and the matching ID:"]
    for path in matches:
        session = read_session(path, title)
        modified = datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="minutes")
        preview = next((node["text"] for node in session["nodes"] if node["text"].strip()), "")
        choices.append(f"  {path.stem}  |  {modified}  |  {len(session['nodes'])} thoughts  |  {preview[:60]!r}")
    raise ValueError("\n".join(choices))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("title", help="Title to create or reopen")
    parser.add_argument("--project-name", default="", help="Project or folder name supplied by the coding agent")
    parser.add_argument("--data-dir", type=Path, default=Path.home() / ".radiant" / "sessions")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--new", action="store_true", help="Create a separate session with this title")
    choice.add_argument("--id", help="Reopen a specific saved session with this title")
    args = parser.parse_args()
    title = args.title.strip()
    if not title:
        parser.error("Enter a session title")
    args.data_dir.mkdir(parents=True, exist_ok=True)
    try:
        path = select_session(args.data_dir, title, args.new, args.id)
    except ValueError as error:
        parser.error(str(error))
    with HTTPServer(("127.0.0.1", 0), Workspace) as server:
        server.address = f"127.0.0.1:{server.server_port}"
        server.path = path
        server.project_name = args.project_name.strip() or Path.cwd().name or title
        server.session = read_session(path, title)
        print(f"Open http://{server.address}/ in your coding agent.\nSession file: {path}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
