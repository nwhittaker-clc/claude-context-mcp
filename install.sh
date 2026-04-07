#!/usr/bin/env bash
set -e

# ---------------------------------------------------------------------------
# claude-context-mcp installer
# ---------------------------------------------------------------------------

INSTALL_DIR="$HOME/.local/share/claude-context-mcp"
VENV="$INSTALL_DIR/venv"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ""
echo "claude-context-mcp installer"
echo "-----------------------------"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "Error: python3 is not installed or not on your PATH."
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || { [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]; }; then
    echo "Error: Python 3.10 or later is required. Found: $PYTHON_VERSION"
    exit 1
fi

echo "Python $PYTHON_VERSION found."

# Ask for vault path
echo ""
echo "Enter the absolute path to your Cross Link Consulting Obsidian vault."
echo "Tip: right-click the vault folder in Finder, hold Option, and choose"
echo "     'Copy as Pathname', then paste it here."
echo ""
read -r -p "Vault path: " VAULT_PATH

VAULT_PATH="${VAULT_PATH%/}"  # strip trailing slash

if [ ! -d "$VAULT_PATH" ]; then
    echo ""
    echo "Error: That path does not exist or is not a directory: $VAULT_PATH"
    exit 1
fi

echo ""
echo "Vault path set to: $VAULT_PATH"

# Create install directory
echo ""
echo "Creating install directory at $INSTALL_DIR ..."
mkdir -p "$INSTALL_DIR"

# Copy files
echo "Copying server files ..."
cp "$SCRIPT_DIR/server.py" "$INSTALL_DIR/server.py"
cp "$SCRIPT_DIR/requirements.txt" "$INSTALL_DIR/requirements.txt"

# Create venv
echo "Creating Python virtual environment ..."
python3 -m venv "$VENV"

# Install dependencies
echo "Installing dependencies ..."
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install --quiet -r "$INSTALL_DIR/requirements.txt"

echo ""
echo "Installation complete."

# ---------------------------------------------------------------------------
# Print config snippets
# ---------------------------------------------------------------------------

PYTHON_BIN="$VENV/bin/python"
SERVER_PATH="$INSTALL_DIR/server.py"

CONFIG_BLOCK=$(cat <<EOF
{
  "mcpServers": {
    "cross-link-context": {
      "command": "$PYTHON_BIN",
      "args": ["$SERVER_PATH"],
      "env": {
        "VAULT_PATH": "$VAULT_PATH"
      }
    }
  }
}
EOF
)

echo ""
echo "============================================================"
echo " NEXT STEPS"
echo "============================================================"
echo ""
echo "Paste the following into BOTH config files listed below."
echo "If a config file already has an mcpServers block, merge"
echo "the cross-link-context entry into the existing block."
echo ""
echo "---- Claude Desktop config ----"
echo "File: $HOME/Library/Application Support/Claude/claude_desktop_config.json"
echo ""
echo "$CONFIG_BLOCK"
echo ""
echo "---- Claude Code config ----"
echo "File: $HOME/.claude/settings.json"
echo ""
echo "$CONFIG_BLOCK"
echo ""
echo "After pasting:"
echo "  1. Quit and relaunch Claude Desktop"
echo "  2. Restart any active Claude Code sessions"
echo ""
echo "To verify, ask either client: 'List all notes in the Cross Link Consulting vault.'"
echo ""
echo "============================================================"
