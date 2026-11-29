#!/usr/bin/env bash
# Runs the game under Wine on Linux/macOS.
#   scripts/run_wine.sh            run game/modded if it exists, else the original game
#   scripts/run_wine.sh original   always run the unmodded game
#   HEADLESS=1 scripts/run_wine.sh start the game on a virtual display (Xvfb :99) and return;
#                                  screenshot with: DISPLAY=:99 import -window root shot.png
#   scripts/run_wine.sh stop       stop the game and the Wine server
# Install Wine first with scripts/install_wine.sh (WineHQ build).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export WINEPREFIX="${WINEPREFIX:-$ROOT/game/wineprefix}"   # gitignored with game/
export WINEDEBUG="${WINEDEBUG:--all}"
# The game is native C++: skip the Mono/.NET and Gecko install prompts, which otherwise
# block first-run setup (invisibly, on a headless display).
export WINEDLLOVERRIDES="${WINEDLLOVERRIDES:-mscoree,mshtml=}"
export LANG=ja_JP.UTF-8 LC_ALL=ja_JP.UTF-8

if [ "${1:-}" = "stop" ]; then
  wineserver -k 2>/dev/null || true
  pkill -f 'Xvfb :99' 2>/dev/null || true
  exit 0
fi

GAMEDIR="$ROOT/game/modded"
if [ "${1:-}" = "original" ] || [ ! -d "$GAMEDIR" ]; then GAMEDIR="$ROOT/game/extracted/e_kinotake_war"; fi
[ -f "$GAMEDIR/Vahren.exe" ] || { echo "Game not found; run scripts/fetch_game.sh"; exit 1; }

if [ "${HEADLESS:-0}" = "1" ]; then
  export DISPLAY=:99
  pgrep -f 'Xvfb :99' >/dev/null || { Xvfb :99 -screen 0 1280x1024x24 >/dev/null 2>&1 & sleep 1; }
fi

if [ ! -f "$WINEPREFIX/system.reg" ]; then
  echo "[*] Creating Wine prefix $WINEPREFIX"
  wineboot -i >/dev/null 2>&1
fi

echo "[*] Running $GAMEDIR/Vahren.exe"
cd "$GAMEDIR"
if [ "${HEADLESS:-0}" = "1" ]; then
  nohup wine Vahren.exe s 1280 960 >"$ROOT/game/wine.log" 2>&1 &
  echo "[+] Started on DISPLAY=:99 (log: game/wine.log). Stop with: scripts/run_wine.sh stop"
else
  wine Vahren.exe s 1280 960
fi
