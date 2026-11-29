#!/usr/bin/env bash
# Unpacks/decompiles the game in ./game into ./decompiled (gitignored).
# Run scripts/fetch_game.sh and scripts/install_tools.sh first.
#   decompiled/script_utf8/   all game scripts converted UTF-16LE -> UTF-8 (the "source code")
#   decompiled/index/         index.tsv + per-kind JSON of units, classes, skills, powers, spots...
#   decompiled/maps_json/     every stage/*.map converted to JSON
#   decompiled/mapmaker_src/  bundled MapMaker.jar decompiled with CFR
#   decompiled/assets_index.txt  list of image/sound assets by folder
#   decompiled/vahren_exe/    Ghidra decompilation of the engine (skipped if SKIP_GHIDRA=1
#                             or Ghidra isn't installed)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GAMEDIR="$ROOT/game/extracted/e_kinotake_war"
DATA="$GAMEDIR/kinotake"
OUT="$ROOT/decompiled"
S="$ROOT/scripts"
[ -d "$DATA" ] || { echo "Game not found, run scripts/fetch_game.sh"; exit 1; }
mkdir -p "$OUT"

echo "[*] Scripts -> UTF-8"
rm -rf "$OUT/script_utf8"; python3 -I "$S/vahren_text.py" decode "$DATA/script" "$OUT/script_utf8"

echo "[*] Indexing definitions"
python3 -I "$S/vahren_index.py" "$OUT/script_utf8" "$OUT/index"

echo "[*] Maps -> JSON"
rm -rf "$OUT/maps_json"; mkdir -p "$OUT/maps_json"
for m in "$DATA"/stage/*.map; do
  python3 -I "$S/vahren_map.py" to-json "$m" "$OUT/maps_json/$(basename "${m%.map}").json"
done

echo "[*] Asset index"
( cd "$DATA" && for d in */; do n=$(find "$d" -type f | wc -l); echo "${d%/} $n"; done
  echo; find . -type f \( -name '*.png' -o -name '*.jpg' -o -name '*.bmp' -o -name '*.wav' -o -name '*.mp3' -o -name '*.mid' \) | sort ) > "$OUT/assets_index.txt"

if [ -f "$ROOT/tools/cfr.jar" ]; then
  echo "[*] Decompiling MapMaker.jar (CFR)"
  rm -rf "$OUT/mapmaker_src"
  java -jar "$ROOT/tools/cfr.jar" "$DATA/stage/MapMaker.jar" --outputdir "$OUT/mapmaker_src" >/dev/null 2>&1
fi

if [ "${SKIP_GHIDRA:-0}" != "1" ] && [ -x "$ROOT/tools/ghidra/support/analyzeHeadless" ]; then
  echo "[*] Decompiling Vahren.exe with Ghidra (takes several minutes)"
  mkdir -p "$OUT/vahren_exe" "$OUT/.ghidra_proj"
  "$ROOT/tools/ghidra/support/analyzeHeadless" "$OUT/.ghidra_proj" vahren \
    -import "$GAMEDIR/Vahren.exe" -overwrite \
    -scriptPath "$S/ghidra" -postScript ExportDecompiled.java "$OUT/vahren_exe/Vahren.c" \
    > "$OUT/vahren_exe/ghidra.log" 2>&1
  grep -a "Decompiled" "$OUT/vahren_exe/ghidra.log" || echo "  (see $OUT/vahren_exe/ghidra.log)"
  strings -a -n 4 -e l "$GAMEDIR/Vahren.exe" > "$OUT/vahren_exe/strings_utf16.txt" || true
  strings -a -n 5 "$GAMEDIR/Vahren.exe" > "$OUT/vahren_exe/strings_ascii.txt" || true
fi
echo "[+] Done: $OUT"
