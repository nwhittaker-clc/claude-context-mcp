# claude-context-mcp

A lightweight MCP server that gives Claude Desktop and Claude Code shared read/write access to an Obsidian vault, so context from a planning session carries over into a coding session without copy-pasting.

## How it works

The server exposes five tools over stdio. Both Claude Desktop and Claude Code connect to it via their MCP config files. Notes are plain markdown files written directly to your Obsidian vault. A root index file (`_index.md`) is maintained automatically.

See the full architecture and setup guide in `docs/architecture.md`.

## Tools

| Tool | What it does |
|---|---|
| `write_note` | Appends content to a note with a timestamp header, or creates it. Updates the index. |
| `read_note` | Returns the full content of a note. |
| `list_notes` | Lists all notes in the vault or within a specific project. |
| `search_notes` | Searches note content for a string. Returns matching lines with line numbers. |
| `delete_note` | Deletes a note. Requires `confirm=True` — returns a warning otherwise. |

## Setup

### Prerequisites

- macOS
- Python 3.10 or later
- An Obsidian vault with your project folders set up

### Install

```bash
git clone https://github.com/yourusername/claude-context-mcp.git
cd claude-context-mcp
chmod +x install.sh
./install.sh
```

The install script sets up a venv, installs dependencies, and prints the exact config blocks to paste into Claude Desktop and Claude Code.

### Vault structure expected

```
Your Vault/
  _index.md               <- auto-generated, do not edit manually
  Project Name/
    claude-context/
      note-name.md
```

## Updating

```bash
git pull
cp server.py ~/.local/share/claude-context-mcp/server.py
```

If `requirements.txt` changed:

```bash
~/.local/share/claude-context-mcp/venv/bin/pip install -r requirements.txt
```

## What is not in this repo

- The venv (created by `install.sh`)
- Your vault and notes
- The `.meta.json` sidecar files that store note descriptions (these live in the vault alongside notes)
