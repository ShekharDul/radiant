# Radiant

Radiant is an open-source project for mapping ideas and code flows inside a coding agent's built-in browser. The goal is to make sketching a thought tree as easy as writing on paper while you work on code.

## Project status

The local prototype supports titled sessions, a pannable and zoomable workspace, and movable thought trees. Saving a session preserves its text, positions, links, and paper theme. Skill installation and agent summaries are planned.

## Run a session

From the repository folder, run this command with Python 3 on Windows:

```powershell
python radiant.py "Checkout flow" --project-name "Storefront"
```

When launching from chat, the agent passes the current project name (or working folder name) with `--project-name`. If omitted, Radiant uses the launcher’s working folder name. The name appears centered on empty paper until the user starts typing.

Open the printed URL inside Codex. On the Windows setup tested here, the server needs to run in a host terminal that the in-app browser can reach. Click the workspace, type, then press Ctrl+S (Command+S on Mac) to save. Use Ctrl+C in the terminal to stop the server. To return, run the same command with the same title and open the newly printed URL.

Sessions are stored as UTF-8 JSON files in `~/.radiant/sessions`. The launcher prints the session file path. Use `--data-dir PATH` to choose another location.

To start a separate session with an existing title, run `python radiant.py "Checkout flow" --new` and save it. When several saved sessions share a title, the launcher lists each one's last save time, thought count, text preview, and ID. Reopen your choice with `python radiant.py "Checkout flow" --id SESSION_ID`, replacing `SESSION_ID` with the listed ID.

## Workspace controls

- Open **Paper colour** or **Text colour** in the floating toolbar. Drag the rainbow slider to choose a hue, then drag inside the square to set saturation and brightness. The workspace and swatches update live. Ctrl+S (Command+S on Mac) saves the colours with the session.
- Click empty paper to start a thought. Click existing text to edit it.
- Drag empty paper or scroll to pan. Hold Ctrl or Command while scrolling to zoom around the pointer.
- While editing a written thought, press **Tab** to add a child or **Shift+Tab** to add a sibling. On a root thought, **Shift+Tab** adds a child. The cursor moves into the new thought, so you can type and press **Shift+Tab** again to keep adding siblings. Click away before writing to discard the preview. Alt+Enter also adds a child.
- To remove a thought between two levels, erase its text, then press **Backspace** once more. Its children move up to its parent, keeping their own branches, and the cursor returns to that parent.
- The same shortcut on a root makes each direct child the root of a separate tree. Each keeps its descendants, and the cursor moves to the first child.
- Drag a thought to move its whole branch. The original connector fades. Near another eligible parent, a lighter dashed connector previews the attachment. Release there to switch parents, release on empty paper to keep the current parent, or press Escape to cancel. Click to edit, or Shift-drag to select text.
- A single child connects directly to the middle of its parent's right edge. Additional children share rounded elbow connectors and appear in creation order from top to bottom. Automatic placement centers siblings around the parent and respects manually positioned thoughts.
- Click or hover over a thought to reveal **Move branch**. Drag that label onto another thought to attach the branch, or onto empty paper to make it a separate tree. All descendants move with it. Press Escape during a drag to cancel.

## Planned workflow

### Session summaries

The [session summary prompt](prompts/session-summary.xml) defines how the user's coding agent will summarize a saved session. When the user requests a summary, the skill will resolve the session by title or ID and ask the user to choose if the title matches several sessions. It will then supply the agent with the prompt and, separately, the selected session's saved thought text and parent-child links. The agent will return the summary in chat.

The XML root carries an integer `version`. Increment it when the prompt wording changes. Keep the path stable so all agent integrations use the same prompt. To compare revisions, run `git log -p -- prompts/session-summary.xml`.

### Workspace

- Click anywhere on a freeform canvas and start typing. The workspace will have no icons or tabs and will offer high-contrast text and paper themes.
- Grow a thought into a tree with as many branches and levels as you need. For example, start with a function name and add a branch for each code path you want to trace.
- Drag a branch and its descendants onto another branch, or detach it to start a separate tree.
- Save a session under a title. When you return, ask your own coding agent to summarize that session.
