#!/usr/bin/env bash
# Remove the WinISD integration. Pass --purge to delete the Wine prefix too.
set -euo pipefail

APP_ID="org.winehq.Wine"
PREFIX_DIR="$HOME/.var/app/$APP_ID/data/winisd"
CACHE_DIR="$HOME/.var/app/$APP_ID/data/clankISD-cache"

rm -f "$HOME/.local/bin/winisd"
rm -f "$HOME/.local/share/applications/winisd.desktop"
rm -f "$HOME"/.local/share/icons/hicolor/*/apps/winisd.png

update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true

printf 'Removed WinISD launcher, desktop entry and icons.\n'

if [ "${1:-}" = "--purge" ]; then
  rm -rf "$PREFIX_DIR" "$CACHE_DIR"
  printf 'Removed the Wine prefix and cached installer.\n'
  printf 'The shared Wine Flatpak is still installed; remove it with:\n'
  printf '  flatpak uninstall --user %s\n' "$APP_ID"
fi
