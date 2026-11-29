#!/usr/bin/env bash
# Installs the reverse-engineering tools used by decompile.sh into ./tools (gitignored).
#   - CFR 0.152        : Java decompiler, for the bundled MapMaker.jar map editor
#   - Ghidra 11.4.2    : native disassembler/decompiler, for Vahren.exe (optional, ~450 MB)
# Requires: curl, unzip, Java 21+ (for Ghidra), iconv, python3.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="$ROOT/tools"
mkdir -p "$TOOLS"

CFR_URL="https://github.com/leibnitz27/cfr/releases/download/0.152/cfr-0.152.jar"
GHIDRA_URL="https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_11.4.2_build/ghidra_11.4.2_PUBLIC_20250826.zip"

if [ ! -f "$TOOLS/cfr.jar" ]; then
  echo "[*] Downloading CFR"
  curl -fsSL --retry 4 -o "$TOOLS/cfr.jar" "$CFR_URL"
fi

if [ "${SKIP_GHIDRA:-0}" != "1" ] && [ ! -d "$TOOLS/ghidra" ]; then
  echo "[*] Downloading Ghidra (large)"
  curl -fsSL --retry 4 -o "$TOOLS/ghidra.zip" "$GHIDRA_URL"
  unzip -q "$TOOLS/ghidra.zip" -d "$TOOLS"
  mv "$TOOLS"/ghidra_11.4.2_PUBLIC "$TOOLS/ghidra"
  rm "$TOOLS/ghidra.zip"
fi
echo "[+] Tools ready in $TOOLS"
