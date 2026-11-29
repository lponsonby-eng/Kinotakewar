#!/usr/bin/env bash
# Downloads "Kinoko Takenoko War IF" (English, v1.0) from the Internet Archive item
# e_kinotake_war and extracts it into ./game (gitignored).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GAME="$ROOT/game"
ZIP="$GAME/download/e_kinotake_war.zip"
SHA1="3f3c67f70ea40c38f1438f28de1c85f38f120ea8"
# archive.org/download/... redirects to a storage node; if that node is unreachable
# from your network, the item's other storage servers can be used directly.
URLS=(
  "https://archive.org/download/e_kinotake_war/e_kinotake_war.zip"
  "https://ia800409.us.archive.org/3/items/e_kinotake_war/e_kinotake_war.zip"
  "https://ia600409.us.archive.org/3/items/e_kinotake_war/e_kinotake_war.zip"
)
mkdir -p "$GAME/download"
if [ ! -f "$ZIP" ] || ! echo "$SHA1  $ZIP" | sha1sum -c --quiet - 2>/dev/null; then
  for u in "${URLS[@]}"; do
    echo "[*] Trying $u"
    if curl -fSL --retry 3 -o "$ZIP.part" "$u"; then mv "$ZIP.part" "$ZIP"; break; fi
  done
fi
echo "$SHA1  $ZIP" | sha1sum -c -
rm -rf "$GAME/extracted"
unzip -q "$ZIP" -d "$GAME/extracted"
echo "[+] Game extracted to $GAME/extracted/e_kinotake_war"
