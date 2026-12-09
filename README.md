# Radiant

Radiant is an open-source project for mapping ideas and code flows inside a coding agent's built-in browser. The goal is to make sketching a thought tree as easy as writing on paper while you work on code.

## Project status

The local prototype supports titled sessions, a pannable and zoomable workspace, and movable thought trees. Save and reopen the same title to restore text, positions, and links. Saved theme preferences, skill installation, and agent summaries are planned.

## Run a session

From the repository folder, run this command with Python 3 on Windows:

```powershell
python radiant.py "Checkout flow"
```

Open the printed URL inside Codex. On the Windows setup tested here, the server needs to run in a host terminal that the in-app browser can reach. Click the workspace, type, then select **Save**. Use Ctrl+C in the terminal to stop the server. To return, run the same command with the same title and open the newly printed URL.

Sessions are stored as UTF-8 JSON files in `~/.radiant/sessions`. The launcher prints the session file path. Use `--data-dir PATH` to choose another location.

## Workspace controls

- Click empty paper to start a thought. Click existing text to edit it.
- Drag empty paper or scroll to pan. Hold Ctrl or Command while scrolling to zoom around the pointer. **Actions** also offers zoom controls and **Reset view**.
- Click a thought and choose **Actions → Add child thought**, or press Alt+Enter while editing it.
- Click or hover over a thought to reveal **Move branch**. Drag that label onto another thought to attach the branch, or onto empty paper to make it a separate tree. All descendants move with it. Press Escape during a drag to cancel.
- Choose **Actions → Use dark paper** to preview a different contrast pair for the current visit.
- Select **Save** or press Ctrl+S (Command+S on Mac) to save edits.

## Planned workflow

- Click anywhere on a freeform canvas and start typing. The workspace will have no icons or tabs and will offer high-contrast text and paper themes.
- Grow a thought into a tree with as many branches and levels as you need. For example, start with a function name and add a branch for each code path you want to trace.
- Drag a branch and its descendants onto another branch, or detach it to start a separate tree.
- Save a session under a title. When you return, ask your own coding agent to summarize that session.
