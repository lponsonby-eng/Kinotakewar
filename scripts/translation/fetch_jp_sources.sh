#!/usr/bin/env bash
# Fetches the Japanese script files used as translation sources into game/jp_sources (gitignored).
#
# The English release ships only machine-translated scripts. Japanese copies survive inside
# community mods for the Japanese game, mirrored on archive.org as item `kinotakeif`
# ("きのたけifアップローダー"). Between them they contain a Japanese version of nearly every
# script file. They are mods, so a few blocks differ from vanilla; align.py matches block
# by block and line by line, so changed or added content simply doesn't align.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$ROOT/game/jp_sources"
mkdir -p "$OUT"
cd "$OUT"

META="$(curl -fsSL https://archive.org/metadata/kinotakeif)"
SERVER="$(printf '%s' "$META" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["server"]+d["dir"])')"
printf '%s' "$META" | python3 -c '
import sys, json
for f in json.load(sys.stdin)["files"]:
    n = f["name"]
    if f.get("source") == "original" and n.lower().endswith((".zip", ".dat")) and int(f.get("size", 0)) < 13_000_000:
        print(n)' > list.txt

while IFS= read -r n; do
  b="$(basename "$n")"
  [ -s "$b" ] && continue
  u="$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))' "$n")"
  curl -fsSL --retry 3 -o "$b" "https://$SERVER/$u" || { echo "  failed: $b"; rm -f "$b"; }
done < list.txt

# Extract only script/text files, decoding Shift-JIS file names, refusing path traversal.
rm -rf ex
python3 -I - <<'EOF'
import zipfile, pathlib
out = pathlib.Path("ex")
for z in sorted(pathlib.Path(".").glob("*.zip")):
    try:
        zf = zipfile.ZipFile(z)
    except zipfile.BadZipFile:
        continue
    for i in zf.infolist():
        n = i.filename
        if not (i.flag_bits & 0x800):
            try:
                n = n.encode("cp437").decode("cp932")
            except UnicodeError:
                pass
        n = n.replace("\\", "/")
        if i.is_dir() or n.startswith("/") or ".." in n.split("/"):
            continue
        if n.lower().endswith((".dat", ".txt")):
            t = out / z.stem / n
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(zf.read(i))
for f in pathlib.Path(".").glob("*.dat"):
    t = out / "_loose" / f.name
    t.parent.mkdir(parents=True, exist_ok=True)
    t.write_bytes(f.read_bytes())
EOF
echo "[+] Japanese sources in $OUT/ex ($(find ex -name '*.dat' | wc -l) script files)"
