#!/usr/bin/env bash
set -euo pipefail

REPO_URL="git+https://github.com/tamil-infinitesol/grc-agent.git"

echo "Installing GRC Agent (grc / grc-agent)..."

if ! command -v uv >/dev/null 2>&1; then
  echo "Installing uv package manager..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

uv tool install --force "$REPO_URL"
uv tool update-shell >/dev/null 2>&1 || true

echo ""
echo "Installed successfully!"
echo "Next steps:"
echo "  1. Set your Gemini API key (once):"
echo "     mkdir -p ~/.grc-agent && echo 'GEMINI_API_KEY=your-key-here' > ~/.grc-agent/.env"
echo "  2. Run from any folder (open a new terminal if 'grc' is not found yet):"
echo "     grc version"
echo "     grc init"
echo "     grc"
