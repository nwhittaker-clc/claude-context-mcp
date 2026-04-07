#!/usr/bin/env python3
"""
claude-context-mcp
A lightweight MCP server for persisting context between Claude Desktop and Claude Code
via a shared Obsidian vault.
"""

import os
import json
from datetime import datetime
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Vault setup
# ---------------------------------------------------------------------------

VAULT_PATH = os.environ.get("VAULT_PATH", "")

if not VAULT_PATH:
    raise RuntimeError(
        "VAULT_PATH environment variable is not set. "
        "Set it to the absolute path of your Cross Link Consulting Obsidian vault."
    )

VAULT = Path(VAULT_PATH)

if not VAULT.exists():
    raise RuntimeError(f"Vault path does not exist: {VAULT}")

INDEX_FILE = VAULT / "_index.md"

# ---------------------------------------------------------------------------
# MCP server
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "cross-link-context",
    instructions=(
        "This server provides read/write access to context notes stored in the "
        "Cross Link Consulting Obsidian vault. Use write_note at the end of a session "
        "to persist decisions and next steps. Use read_note or list_notes at the start "
        "of a session to resume where things left off. The _index.md file at the vault "
        "root is auto-maintained — never write to it directly."
    ),
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _note_path(project: str, name: str) -> Path:
    """Return the full path for a note, without creating anything."""
    safe_name = name if name.endswith(".md") else f"{name}.md"
    return VAULT / project / "claude-context" / safe_name


def _timestamp_header() -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"\n\n## Session — {now}\n\n"


def _rebuild_index() -> None:
    """
    Scan all project folders for claude-context notes and rewrite _index.md.
    Reads per-note description from a sidecar metadata file if present,
    otherwise falls back to filename only.
    """
    lines = [
        "# Cross Link Consulting — Context Index",
        f"_Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}_",
        "",
    ]

    projects = sorted(
        p for p in VAULT.iterdir()
        if p.is_dir() and not p.name.startswith(".") and p.name != "_index.md"
    )

    for project in projects:
        context_dir = project / "claude-context"
        if not context_dir.exists():
            continue

        notes = sorted(context_dir.glob("*.md"))
        if not notes:
            continue

        lines.append(f"## {project.name}")
        for note in notes:
            rel = note.relative_to(VAULT)
            wiki = f"[[{rel.as_posix()}]]"
            description = _read_description(project.name, note.stem)
            if description:
                lines.append(f"- {wiki} — {description}")
            else:
                lines.append(f"- {wiki}")
        lines.append("")

    INDEX_FILE.write_text("\n".join(lines), encoding="utf-8")


def _meta_path(project: str, name: str) -> Path:
    """Sidecar JSON file that stores the optional note description."""
    return VAULT / project / "claude-context" / f".{name}.meta.json"


def _read_description(project: str, name: str) -> str:
    meta = _meta_path(project, name)
    if meta.exists():
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
            return data.get("description", "")
        except (json.JSONDecodeError, OSError):
            return ""
    return ""


def _write_description(project: str, name: str, description: str) -> None:
    meta = _meta_path(project, name)
    meta.write_text(json.dumps({"description": description}), encoding="utf-8")

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool(description=(
    "Append content to an existing context note, or create it if it does not exist. "
    "Each append is prefixed with a markdown timestamp header so sessions are separated. "
    "The optional description appears in the vault index and should be a single short sentence "
    "summarising what the note covers — update it if the scope of the note changes significantly."
))
def write_note(project: str, name: str, content: str, description: str = "") -> str:
    """
    project: top-level project folder name, e.g. 'Sales Gravy'
    name: note filename without extension, e.g. 'mdm-migration'
    content: markdown content to append
    description: short summary shown in the index (optional but recommended)
    """
    note = _note_path(project, name)
    context_dir = note.parent

    context_dir.mkdir(parents=True, exist_ok=True)

    header = _timestamp_header()
    if note.exists():
        existing = note.read_text(encoding="utf-8")
        note.write_text(existing + header + content, encoding="utf-8")
        action = "appended to"
    else:
        title = f"# {name}\n"
        note.write_text(title + header + content, encoding="utf-8")
        action = "created"

    if description:
        _write_description(project, name, description)

    _rebuild_index()
    return f"Note '{name}' in '{project}' {action} successfully."


@mcp.tool(description=(
    "Read the full contents of a context note."
))
def read_note(project: str, name: str) -> str:
    """
    project: top-level project folder name, e.g. 'Sales Gravy'
    name: note filename without extension, e.g. 'mdm-migration'
    """
    note = _note_path(project, name)
    if not note.exists():
        return (
            f"Note '{name}' not found in '{project}/claude-context/'. "
            f"Use list_notes to see what exists."
        )
    return note.read_text(encoding="utf-8")


@mcp.tool(description=(
    "List context notes in the vault. "
    "Pass a project name to scope results to one project, or omit it to list everything."
))
def list_notes(project: str = "") -> str:
    """
    project: top-level project folder name (optional). Omit to list all projects.
    """
    results = []

    if project:
        projects = [VAULT / project]
    else:
        projects = sorted(
            p for p in VAULT.iterdir()
            if p.is_dir() and not p.name.startswith(".")
        )

    for proj_path in projects:
        context_dir = proj_path / "claude-context"
        if not context_dir.exists():
            continue
        notes = sorted(context_dir.glob("*.md"))
        if not notes:
            continue
        results.append(f"## {proj_path.name}")
        for note in notes:
            mtime = datetime.fromtimestamp(note.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            description = _read_description(proj_path.name, note.stem)
            desc_str = f" — {description}" if description else ""
            results.append(f"- {note.stem}{desc_str} (last modified: {mtime})")
        results.append("")

    if not results:
        return "No context notes found. Use write_note to create one."

    return "\n".join(results)


@mcp.tool(description=(
    "Search all context notes for a query string. "
    "Returns matching filenames and the specific lines that contain the match, with line numbers."
))
def search_notes(query: str) -> str:
    """
    query: plain text string to search for (case-insensitive)
    """
    query_lower = query.lower()
    results = []

    projects = sorted(
        p for p in VAULT.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )

    for proj_path in projects:
        context_dir = proj_path / "claude-context"
        if not context_dir.exists():
            continue
        for note in sorted(context_dir.glob("*.md")):
            lines = note.read_text(encoding="utf-8").splitlines()
            matches = [
                f"  line {i + 1}: {line.strip()}"
                for i, line in enumerate(lines)
                if query_lower in line.lower()
            ]
            if matches:
                results.append(f"{proj_path.name} / {note.stem}:")
                results.extend(matches)
                results.append("")

    if not results:
        return f"No matches found for '{query}'."

    return "\n".join(results)


@mcp.tool(description=(
    "Delete a context note. "
    "You MUST pass confirm=True to actually delete — without it, this tool returns a warning "
    "and does nothing. Always show the warning to the user and ask for explicit confirmation "
    "before calling again with confirm=True."
))
def delete_note(project: str, name: str, confirm: bool = False) -> str:
    """
    project: top-level project folder name, e.g. 'Sales Gravy'
    name: note filename without extension, e.g. 'mdm-migration'
    confirm: must be True to proceed with deletion
    """
    note = _note_path(project, name)

    if not note.exists():
        return f"Note '{name}' not found in '{project}/claude-context/'."

    if not confirm:
        return (
            f"WARNING: This will permanently delete '{name}' from '{project}/claude-context/'. "
            f"To confirm, call delete_note again with confirm=True. "
            f"This action cannot be undone (outside of Obsidian Sync version history)."
        )

    note.unlink()

    meta = _meta_path(project, name)
    if meta.exists():
        meta.unlink()

    _rebuild_index()
    return f"Note '{name}' deleted from '{project}' and removed from the index."


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
