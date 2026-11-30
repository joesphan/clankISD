# clankISD

Reproducible, per-user setup for running **WinISD 0.7.0.950** on Linux with Wine from the official [Wine Flatpak](https://flathub.org/apps/org.winehq.Wine).

Tested on Linux Mint 22.3 (Ubuntu 24.04 base), X11, Flatpak 1.14, Wine 11.0.

## Requirements

- x86_64 Linux with Flatpak and Flathub access
- `curl`
- `python3` with Pillow for icon extraction (optional; the menu falls back to a theme icon)
- ~3 GB free disk for the Flatpak runtime, Wine, and the prefix
- Network access on first install

## Install

```sh
git clone https://github.com/joesphan/clankISD.git
cd clankISD
./install.sh
```

Then launch **WinISD** from the application menu, or run `winisd`.

The script is idempotent: it installs what is missing and refreshes the launcher, desktop entry, and icon on every run.

## What it sets up

| Item | Path |
|---|---|
| Wine 11.0 Flatpak (`org.winehq.Wine`, branch `stable-24.08`) | per-user Flatpak installation |
| Dedicated Wine prefix | `~/.var/app/org.winehq.Wine/data/winisd` |
| WinISD | `C:\Program Files (x86)\WinISD\winisd.exe` inside the prefix |
| Launcher | `~/.local/bin/winisd` |
| Menu entry | `~/.local/share/applications/winisd.desktop` |
| Icon | `~/.local/share/icons/hicolor/<N>x<N>/apps/winisd.png` (every size embedded in `winisd.exe`) |

## Implementation notes

- The Flatpak branch is pinned to `stable-24.08` (Wine 11.0); it matches the freedesktop 24.08 runtime available in Flatpak 1.14 on Mint 22.3.
- `flatpak override --user --filesystem=home org.winehq.Wine` is applied so WinISD's Open/Save dialogs can reach project files outside the default XDG folders.
- The launcher passes `WINEPREFIX=/var/data/winisd`, the sandbox path of `~/.var/app/org.winehq.Wine/data/winisd`.
- WinISD's installer runs `oalinst.exe` and installs OpenAL into the prefix, which satisfies `openal32.dll`.
- WinISD is free to use, but its licence forbids redistribution. This repository therefore contains no WinISD binaries or artwork: `install.sh` downloads `winisd-07x.exe` from [Linearteam](https://www.linearteam.org/) and extracts the icon from the local installation.

## Uninstall

```sh
./uninstall.sh          # launcher, menu entry, icons
./uninstall.sh --purge  # also the Wine prefix and cached installer
flatpak uninstall --user org.winehq.Wine   # remove Wine itself
```

## Layout

```
install.sh                  # end-to-end setup
uninstall.sh                # removal (optionally --purge)
files/winisd                # launcher installed to ~/.local/bin
files/winisd.desktop.in     # menu entry template
tools/extract-icon.py       # pulls the icon out of winisd.exe
```
