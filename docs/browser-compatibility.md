# Browser compatibility check

Radiant needs a person to be able to enter a thought inside their coding agent and have the same agent read the saved text. This probe exercises that round trip before the workspace UI or installer is built.

## Results · December 9, 2026

| Agent | Windows | macOS |
| --- | --- | --- |
| Codex desktop | Passed with a host-launched server, desktop package 26.1201.5006.0 | Pending access to a Mac |
| Cursor | Pending access to a Cursor session | Pending access to a Mac with Cursor |
| Claude Code | Pending access to a Claude Code session | Pending access to a Mac with Claude Code |

On Windows, the Codex in-app browser timed out when the server ran inside the managed shell sandbox. The same script launched on the host with approval opened successfully. We entered “Map the checkout flow”, saved it, saw it in the returned form, and read the exact text from disk in the same Codex chat. The Windows launcher will need a browser-reachable loopback server.

Claude Code documents a [Chrome integration](https://code.claude.com/docs/en/chrome). Record the actual browser surface used when testing. A separate browser window requires a product decision before it can count toward the embedded-browser requirement.

## Repeat the check

1. From the repository root, run `python tools/compatibility_probe.py` on Windows or `python3 tools/compatibility_probe.py` on macOS. The probe uses the Python standard library and prints a loopback URL and a temporary file path.
2. Open the printed URL inside the agent. Record the agent version, OS, launch context and where the page appeared.
3. Enter a distinct test phrase and select **Save thought**. Verify the returned form contains the same phrase.
4. Give the same agent the printed file path and ask it to read the file. Compare its contents with the original phrase.
5. Record a pass only when the embedded page, save and file read all succeed. Record the failing step otherwise. Stop the probe with Ctrl+C after checking the file. The temporary note is removed on normal exit.
