#!/usr/bin/env bash
# Install WinISD 0.7.0.950 into a dedicated Wine prefix using the Wine Flatpak.
set -euo pipefail

APP_ID="org.winehq.Wine"
BRANCH="stable-24.08"
PREFIX="/var/data/winisd"                       # path inside the Flatpak sandbox
HOST_DATA="$HOME/.var/app/$APP_ID/data"
PREFIX_DIR="$HOST_DATA/winisd"
WINISD_DIR="$PREFIX_DIR/drive_c/Program Files (x86)/WinISD"
WINISD_EXE="$WINISD_DIR/winisd.exe"
CACHE_DIR="$HOST_DATA/clankISD-cache"
INSTALLER="$CACHE_DIR/winisd-07x.exe"
DOWNLOAD_URL="https://www.linearteam.org/download/winisd-07x.exe"
REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

info() { printf '\n==> %s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

command -v flatpak >/dev/null || die "flatpak is not installed"
command -v curl >/dev/null || die "curl is not installed"

info "Checking Flathub and the Wine Flatpak"
flatpak remotes --columns=name | grep -qx flathub ||
  flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
if ! flatpak list --app --columns=ref | grep -q "^app/$APP_ID/"; then
  flatpak install --user -y --noninteractive flathub "$APP_ID/x86_64/$BRANCH"
fi

info "Granting $APP_ID access to the home directory"
flatpak override --user --filesystem=home "$APP_ID"

info "Preparing Wine prefix ($PREFIX)"
if [ ! -d "$PREFIX_DIR/drive_c" ]; then
  flatpak run --env=WINEPREFIX="$PREFIX" --command=wine "$APP_ID" wineboot -i
fi

if [ ! -f "$WINISD_EXE" ]; then
  info "Downloading the WinISD 0.7.0.950 installer"
  mkdir -p "$CACHE_DIR"
  [ -s "$INSTALLER" ] || curl -fL --retry 3 -o "$INSTALLER" "$DOWNLOAD_URL"

  info "Installing WinISD (silent NSIS install)"
  flatpak run --env=WINEPREFIX="$PREFIX" --command=wine "$APP_ID" \
    "/var/data/clankISD-cache/winisd-07x.exe" /S
  [ -f "$WINISD_EXE" ] || die "WinISD executable not found after installation"
else
  info "WinISD is already installed"
fi

info "Installing launcher and desktop entry"
install -Dm755 "$REPO_DIR/files/winisd" "$HOME/.local/bin/winisd"
mkdir -p "$HOME/.local/share/applications"
sed "s|__HOME__|$HOME|g" "$REPO_DIR/files/winisd.desktop.in" \
  > "$HOME/.local/share/applications/winisd.desktop"
chmod 644 "$HOME/.local/share/applications/winisd.desktop"

info "Installing icon"
if python3 -c 'import PIL' >/dev/null 2>&1; then
  python3 "$REPO_DIR/tools/extract-icon.py" "$WINISD_EXE" \
    "$HOME/.local/share/icons/hicolor"
else
  warn "Python Pillow not found; skipping icon extraction (theme fallback is used)"
fi
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true

info "Done"
printf 'WinISD: launch it from the application menu or run: winisd\n'
