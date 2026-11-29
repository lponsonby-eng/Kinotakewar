#!/usr/bin/env bash
# Builds a playable modded copy of the game in ./game/modded (gitignored).
#   scripts/build_mod.sh mods/<mod1> [mods/<mod2> ...]
# Each mod directory may contain:
#   *.patch    unified diffs against decompiled/script_utf8 (paths like a/e_db_power.dat)
#   assets/    files copied over the game's kinotake/ folder (e.g. assets/face/foo.png)
#   script/    extra script files in UTF-8 (encoded to UTF-16 like the rest)
#   strings/   translation strings (see scripts/translation/apply.py); `normalize` marker
#              file turns on the punctuation pass
# Requires scripts/fetch_game.sh and scripts/decompile.sh (SKIP_GHIDRA=1 is fine) to have run.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/game/extracted/e_kinotake_war"
OUTGAME="$ROOT/game/modded"
WORK="$ROOT/game/.mod_work"
[ -d "$ROOT/decompiled/script_utf8" ] || { echo "Run scripts/decompile.sh first"; exit 1; }

rm -rf "$OUTGAME" "$WORK"
cp -r "$SRC" "$OUTGAME"
cp -r "$ROOT/decompiled/script_utf8" "$WORK"
for mod in "$@"; do
  mod="$(cd "$mod" && pwd)"
  echo "[*] Applying $(basename "$mod")"
  for p in "$mod"/*.patch; do
    [ -e "$p" ] || continue
    patch -p1 -d "$WORK" --forward --no-backup-if-mismatch < "$p"
  done
  # script/: extra UTF-8 script files (e.g. language_fix.txt), added to the game's script folder
  [ -d "$mod/script" ] && cp -r "$mod/script/." "$WORK/"
  if [ -d "$mod/strings" ] || [ -f "$mod/normalize" ]; then
    python3 -I "$ROOT/scripts/translation/apply.py" "$WORK" "$mod"
  fi
  [ -d "$mod/assets" ] && cp -r "$mod/assets/." "$OUTGAME/kinotake/"
done
python3 -I "$ROOT/scripts/vahren_text.py" encode "$WORK" "$OUTGAME/kinotake/script"
rm -rf "$WORK"
echo "[+] Modded game: $OUTGAME  (run Vahren.exe there, on Windows or under Wine)"
