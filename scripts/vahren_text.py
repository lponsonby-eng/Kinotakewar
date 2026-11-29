#!/usr/bin/env python3
"""Convert Vahren script files between the game's on-disk encoding and UTF-8.

The Vahren engine reads its scripts (*.dat, language*.txt) as UTF-16LE with a BOM
and CRLF line endings. They are plain text - there is no compilation or encryption.

  decode SRC_DIR DST_DIR   game format  -> UTF-8/LF   (for reading, grepping, diffing)
  encode SRC_DIR DST_DIR   UTF-8/LF     -> game format (to put edited scripts back)

Files that are not UTF-16 (e.g. unicode.txt, which is ASCII) are copied unchanged.
"""
import pathlib, shutil, sys

EXTS = {".dat", ".txt"}

def is_utf16(b: bytes) -> bool:
    return b[:2] in (b"\xff\xfe", b"\xfe\xff")

def decode(src: pathlib.Path, dst: pathlib.Path):
    for p in sorted(src.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in EXTS:
            continue
        out = dst / p.relative_to(src)
        out.parent.mkdir(parents=True, exist_ok=True)
        raw = p.read_bytes()
        if is_utf16(raw):
            text = raw.decode("utf-16").replace("\r\n", "\n")
            out.write_text(text, encoding="utf-8", newline="\n")
        else:
            shutil.copyfile(p, out)

def encode(src: pathlib.Path, dst: pathlib.Path):
    for p in sorted(src.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in EXTS:
            continue
        out = dst / p.relative_to(src)
        out.parent.mkdir(parents=True, exist_ok=True)
        if p.name == "unicode.txt":
            shutil.copyfile(p, out)
            continue
        text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n")
        out.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))

if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("decode", "encode"):
        sys.exit(__doc__)
    {"decode": decode, "encode": encode}[sys.argv[1]](pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
