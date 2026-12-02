#!/usr/bin/env bash
# SCC Parser Installation Script
# Adds sccparser command to your shell and sets up auto-start on login

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ALIAS_NAME="sccparser"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  SCC Parser Installation"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Detect shell rc file (~/.zshrc vs ~/.bashrc)
if [[ "${SHELL:-}" == */zsh ]]; then
    RC_FILE="$HOME/.zshrc"
elif [[ "${SHELL:-}" == */bash ]] || [ -f "$HOME/.bashrc" ]; then
    RC_FILE="$HOME/.bashrc"
elif [ "$(uname)" = "Darwin" ]; then
    RC_FILE="$HOME/.zshrc"
else
    RC_FILE="$HOME/.bashrc"
fi

if [ ! -f "$RC_FILE" ]; then
    echo "Creating $(basename "$RC_FILE")..."
    touch "$RC_FILE"
fi

# Add the alias/function to RC_FILE
ALIAS_LINE="alias sccparser='$SCRIPT_DIR/sccparser'"

# Check if alias already exists
if grep -q "alias sccparser=" "$RC_FILE" 2>/dev/null; then
    echo "✓ sccparser alias already exists in $RC_FILE"
else
    echo "" >> "$RC_FILE"
    echo "# SCC Parser - Legal Citation Manager" >> "$RC_FILE"
    echo "$ALIAS_LINE" >> "$RC_FILE"
    echo "✓ Added sccparser alias to $RC_FILE"
fi

# Add optional auto-start on login (commented out by default)
if ! grep -q "SCC Parser Auto-start" "$RC_FILE" 2>/dev/null; then
    cat >> "$RC_FILE" << EOF

# SCC Parser Auto-start (uncomment to start on login)
# [[ -z "\$TMUX" ]] && "$SCRIPT_DIR/sccparser" start &
EOF
    echo "✓ Added auto-start option to $RC_FILE (commented by default)"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Installation Complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "To use the sccparser command:"
echo "  1. Run:  source $RC_FILE"
echo "  2. Or restart your terminal"
echo ""
echo "Then you can use:"
echo "  sccparser on       - Start SCC Parser 24/7"
echo "  sccparser off      - Stop SCC Parser"
echo "  sccparser status   - Check status"
echo "  sccparser logs     - View logs"
echo ""
echo "For auto-start on login, uncomment the relevant lines in $RC_FILE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
