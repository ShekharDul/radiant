import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit

from radiant import select_session


ROOT = Path(__file__).resolve().parents[1]
TITLE = "Checkout flow"


class SessionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def launch(self, *options, interrupt_save=False):
        command = [sys.executable, "-B"]
        if interrupt_save:
            # Exit at the commit point, with the draft written and the lock held.
            command += ["-c", "import os, runpy; os.replace = lambda *args: os._exit(77); "
                        "runpy.run_path('radiant.py', run_name='__main__')"]
        else:
            command += ["radiant.py"]
        process = subprocess.Popen(
            command + [TITLE, "--data-dir", str(self.directory), *options],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.wait, 5)
        self.addCleanup(process.kill)
        url = process.stdout.readline().split()[1]
        return process, urlsplit(url).netloc

    def request(self, host, edit=None):
        connection = http.client.HTTPConnection(host, timeout=5)
        try:
            if edit is None:
                connection.request("GET", "/session")
            else:
                connection.request("POST", "/session", json.dumps(edit), {"Origin": "http://" + host})
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            return json.loads(response.read())
        finally:
            connection.close()

    def test_same_title_sessions_and_legacy_theme(self):
        original = select_session(self.directory, TITLE, False, None)
        root = {"id": "root", "text": "Original", "parentId": None, "x": 1, "y": 2}
        original.write_text(json.dumps({"id": original.stem, "title": TITLE, "nodes": [root],
                                        "revision": "legacy"}), encoding="utf-8")
        _, host = self.launch()
        self.assertEqual(self.request(host)["theme"], "light")
        self.request(host, {"revision": "legacy", "nodes": [root], "theme": "dark"})
        _, second = self.launch("--new")
        new = self.request(second)
        self.request(second, {**new, "nodes": [{**root, "text": "Second"}]})
        with self.assertRaises(ValueError) as choice:
            select_session(self.directory, TITLE, False, None)
        for preview, session_id, theme in (("Original", original.stem, "dark"), ("Second", new["id"], "light")):
            self.assertIn(preview, str(choice.exception))
            self.assertIn(session_id, str(choice.exception))
            _, reopened = self.launch("--id", session_id)
            data = self.request(reopened)
            self.assertEqual((data["theme"], data["nodes"][0]["text"]), (theme, preview))

    def test_custom_colours_survive_reopening_and_older_clients(self):
        colours = {"paper": [90, 12.5, 95], "text": [0, 0, 0]}
        _, host = self.launch()
        self.request(host, {"nodes": [], "revision": None, "colours": colours})
        _, reopened = self.launch()
        session = self.request(reopened)
        self.assertEqual(session["colours"], colours)
        self.request(reopened, {"nodes": [], "revision": session["revision"]})
        self.assertEqual(self.request(reopened)["colours"], colours)

    def test_interrupted_save_preserves_file_and_allows_retry(self):
        _, host = self.launch()
        self.request(host, {"nodes": [], "revision": None, "theme": "dark"})
        path = select_session(self.directory, TITLE, False, None)
        previous = path.read_bytes()
        crash, host = self.launch(interrupt_save=True)
        edit = {**self.request(host), "theme": "light"}
        with self.assertRaises((http.client.RemoteDisconnected, ConnectionResetError)):
            self.request(host, edit)
        self.assertEqual(crash.wait(5), 77)
        self.assertEqual(path.read_bytes(), previous)
        _, host = self.launch()
        self.request(host, edit)
        self.assertEqual(self.request(host)["theme"], "light")
