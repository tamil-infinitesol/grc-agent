#!/usr/bin/env sh
set -eu

# Uninstalls GRC Agent. Your API key and organization profile in ~/.grc-agent are kept
# unless you answer "y" (or set GRC_PURGE=1 to delete them without asking).

GRC_HOME="$HOME/.grc-agent"
LOCAL_BIN="$HOME/.local/bin"

echo "Uninstalling GRC Agent (grc / grc-agent)..."

REMOVED=0
if command -v uv >/dev/null 2>&1 && uv tool list 2>/dev/null | grep -q '^grc-agent '; then
  if ! uv tool uninstall grc-agent; then
    echo "Uninstall failed (see the error above). Close any running grc and try again."
    exit 1
  fi
  REMOVED=1
fi
# Leftover launchers (for example if uv was removed first).
for exe in grc grc-agent; do
  if [ -e "$LOCAL_BIN/$exe" ] || [ -L "$LOCAL_BIN/$exe" ]; then
    rm -f "$LOCAL_BIN/$exe"
    REMOVED=1
  fi
done
if [ "$REMOVED" = 1 ]; then
  echo "Removed the grc and grc-agent commands."
else
  echo "GRC Agent was not installed (nothing to remove)."
fi

if [ -d "$GRC_HOME" ]; then
  case "${GRC_PURGE:-}" in 1|true|yes) PURGE=1 ;; *) PURGE=0 ;; esac
  if [ "$PURGE" = 0 ] && ( : </dev/tty >/dev/tty ) 2>/dev/null; then
    {
      echo ""
      echo "Your saved API key and organization profile are in $GRC_HOME"
      printf "Delete them too? [y/N] "
    } >/dev/tty
    read -r ANSWER </dev/tty || ANSWER=""
    case "$ANSWER" in y|Y|yes|YES|Yes) PURGE=1 ;; esac
  fi
  if [ "$PURGE" = 1 ]; then
    rm -rf "$GRC_HOME"
    echo "Deleted $GRC_HOME"
  else
    echo "Kept $GRC_HOME (reinstalling will reuse it)."
  fi
fi

echo ""
echo "GRC Agent is uninstalled."
echo "Reports you created (output folders in your projects) were not touched."
