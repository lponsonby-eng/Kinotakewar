#!/usr/bin/env bash
# Installs WineHQ's official Wine (stable) on Debian/Ubuntu, plus Xvfb, xdotool and
# ImageMagick for headless runs and screenshots. Needs root (or sudo).
#
# Use WineHQ's packages, not the distro's: Ubuntu 24.04's own 32-bit Wine 9.0 has no
# preloader and segfaulted on startup in our test container, while WineHQ 11.0 works.
set -euo pipefail
SUDO=""; [ "$(id -u)" -eq 0 ] || SUDO="sudo"
. /etc/os-release
CODENAME="${UBUNTU_CODENAME:-$VERSION_CODENAME}"
DISTRO="ubuntu"; [ "$ID" = "debian" ] && DISTRO="debian"

$SUDO dpkg --add-architecture i386
$SUDO mkdir -pm755 /etc/apt/keyrings
$SUDO curl -fsSL -o /etc/apt/keyrings/winehq-archive.key https://dl.winehq.org/wine-builds/winehq.key
$SUDO curl -fsSL -o "/etc/apt/sources.list.d/winehq-$CODENAME.sources" \
  "https://dl.winehq.org/wine-builds/$DISTRO/dists/$CODENAME/winehq-$CODENAME.sources"
$SUDO apt-get update
$SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y --install-recommends winehq-stable
$SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y xvfb xdotool imagemagick locales
# The game needs a Japanese locale (it was built for Shift-JIS Windows).
if ! locale -a | grep -qi '^ja_JP.utf8$'; then
  grep -q '^ja_JP.UTF-8' /etc/locale.gen 2>/dev/null || echo 'ja_JP.UTF-8 UTF-8' | $SUDO tee -a /etc/locale.gen >/dev/null
  $SUDO locale-gen
fi
wine --version
