# Radiant

Radiant is an open-source project for mapping ideas and code flows inside a coding agent's built-in browser. The goal is to make sketching a thought tree as easy as writing on paper while you work on code.

## Project status

The first local prototype supports titled sessions. Click the paper to write thoughts, save, and reopen the same title to restore their text and positions. Skill installation, branching, themes, and agent summaries are planned.

## Run a session

From the repository folder, run this command with Python 3 on Windows:

```powershell
python radiant.py "Checkout flow"
```

Open the printed URL inside Codex. On the Windows setup tested here, the server needs to run in a host terminal that the in-app browser can reach. Click the workspace, type, then select **Save**. Use Ctrl+C in the terminal to stop the server. To return, run the same command with the same title and open the newly printed URL.

Sessions are stored as UTF-8 JSON files in `~/.radiant/sessions`. The launcher prints the session file path. Use `--data-dir PATH` to choose another location.

## Planned workflow

- Click anywhere on a freeform canvas and start typing. The workspace will have no icons or tabs and will offer high-contrast text and paper themes.
- Grow a thought into a tree with as many branches and levels as you need. For example, start with a function name and add a branch for each code path you want to trace.
- Drag a branch and its descendants onto another branch, or detach it to start a separate tree.
- Save a session under a title. When you return, ask your own coding agent to summarize that session.
