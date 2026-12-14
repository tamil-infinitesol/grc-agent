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

saved_key() {
  [ -f "$ENV_FILE" ] || return 0
  sed -n 's/^[[:space:]]*GEMINI_API_KEY[[:space:]]*=[[:space:]]*//p' "$ENV_FILE" | tail -n 1 | tr -d "\"'\r"
}

EXISTING="$(saved_key)"
KEY=""
if ( : </dev/tty >/dev/tty ) 2>/dev/null; then
  {
    echo ""
    echo "Gemini API key setup (get a key at https://aistudio.google.com/apikey)"
    if [ -n "$EXISTING" ]; then
      echo "A key is already saved ($(printf '%s' "$EXISTING" | cut -c1-4)...). Paste a new key to replace it, or press Enter to keep it."
    fi
    printf "Paste your Gemini API key (input is hidden, Enter to skip): "
  } >/dev/tty
  stty -echo </dev/tty 2>/dev/null || true
  read -r KEY </dev/tty || KEY=""
  stty echo </dev/tty 2>/dev/null || true
  echo "" >/dev/tty
fi
KEY="$(printf '%s' "$KEY" | tr -d "\"' \r\t")"

if [ -n "$KEY" ]; then
  mkdir -p "$GRC_HOME"
  umask 077
  if [ -f "$ENV_FILE" ]; then
    grep -v '^[[:space:]]*GEMINI_API_KEY[[:space:]]*=' "$ENV_FILE" > "$ENV_FILE.tmp" || true
  else
    : > "$ENV_FILE.tmp"
  fi
  printf 'GEMINI_API_KEY=%s\n' "$KEY" >> "$ENV_FILE.tmp"
  mv "$ENV_FILE.tmp" "$ENV_FILE"
  chmod 600 "$ENV_FILE" 2>/dev/null || true
  export GEMINI_API_KEY="$KEY"
  echo "Saved key to $ENV_FILE"
elif [ -n "$EXISTING" ]; then
  echo "Kept the saved key."
fi

echo ""
echo "Installed successfully!"
if [ -x "$HOME/.local/bin/grc" ]; then "$HOME/.local/bin/grc" version || true; fi
echo "Run from any folder (open a new terminal if 'grc' is not found yet):"
echo "  grc            # opens the chat"
echo "  grc version    # checks the install and key"
echo "  grc setup      # change the API key"
echo "  grc init       # organization profile"
if [ -z "$(saved_key)" ] && [ -z "${GEMINI_API_KEY:-}" ]; then
  echo ""
  echo "No API key yet. 'grc' will ask for it the first time you run it, or run: grc setup"
fi
