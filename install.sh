#!/usr/bin/env sh
set -eu

REPO_URL="https://github.com/tamil-infinitesol/grc-agent/archive/refs/heads/main.zip"  # zip download: no Git needed

echo "Installing GRC Agent (grc / grc-agent)..."

if ! command -v uv >/dev/null 2>&1; then
  echo "Installing uv package manager..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

uv tool install --force --reinstall-package grc-agent --refresh-package grc-agent --python 3.12 "$REPO_URL"
uv tool update-shell >/dev/null 2>&1 || true

GRC_HOME="$HOME/.grc-agent"
ENV_FILE="$GRC_HOME/.env"
if [ ! -f "$ENV_FILE" ] && [ -z "${GEMINI_API_KEY:-}" ] && [ -r /dev/tty ]; then
  printf "Paste your Gemini API key (Enter to skip): "
  read -r KEY </dev/tty || KEY=""
  if [ -n "$KEY" ]; then
    mkdir -p "$GRC_HOME"
    umask 077
    printf 'GEMINI_API_KEY=%s\n' "$KEY" > "$ENV_FILE"
    echo "Saved key to $ENV_FILE"
  fi
fi

echo ""
echo "Installed successfully!"
echo "Run from any folder (open a new terminal if 'grc' is not found yet):"
echo "  grc            # opens the chat"
echo "  grc version    # checks the install and key"
echo "  grc init       # organization profile"
if [ ! -f "$ENV_FILE" ] && [ -z "${GEMINI_API_KEY:-}" ]; then
  echo ""
  echo "No API key yet. Add it later with:"
  echo "  mkdir -p ~/.grc-agent && echo 'GEMINI_API_KEY=your-key-here' > ~/.grc-agent/.env"
fi
