#!/usr/bin/env python3
"""Read/write Vahren battle-map files (*.map) as JSON.

Format (reverse-engineered from the bundled MapMaker.jar, TopBar.save/load):
  byte 0      width  (cells, 1..255)
  byte 1      height (cells, 1..255)
  then width*height cells, row-major (y outer, x inner). Each cell is a list of
  zero or more chips followed by 0xFF:
      <type:1 byte> <name: ASCII bytes> 0xFE
  type 0 = field (ground) chip  -> image in stage/field/<name>.png
  type 1 = object chip          -> image in stage/object/<name>.png
  type>=2 = unit placement: direction = (type & 0x0F) - 2  (0..7 = N,NW,W,SW,S,SE,E,NE)
                            formation = type >> 4
           name is a unit/class id or a placement tag used by battle scripts.

  to-json  FILE.map  [OUT.json]
  from-json FILE.json OUT.map
"""
import json, sys

DIRS = ["N", "NW", "W", "SW", "S", "SE", "E", "NE"]

def parse(data: bytes):
    w, h = data[0], data[1]
    i = 2
    cells = []
    for _ in range(w * h):
        chips = []
        while data[i] != 0xFF:
            t = data[i]; i += 1
            j = data.index(b"\xfe", i)
            # MapMaker stops a name early at 0xFF; the engine's files always use 0xFE
            name = data[i:j].decode("latin-1"); i = j + 1
            chip = {"type": t, "name": name}
            if t >= 2:
                chip.update(kind="unit", dir=DIRS[((t & 0xF) - 2) % 8], formation=t >> 4)
            else:
                chip["kind"] = "field" if t == 0 else "object"
            chips.append(chip)
        i += 1
        cells.append(chips)
    rows = [cells[y * w:(y + 1) * w] for y in range(h)]
    return {"width": w, "height": h, "trailing_bytes": len(data) - i, "rows": rows}

def build(m) -> bytes:
    out = bytearray([m["width"], m["height"]])
    for row in m["rows"]:
        for cell in row:
            for c in cell:
                out.append(c["type"]); out += c["name"].encode("latin-1"); out.append(0xFE)
            out.append(0xFF)
    return bytes(out)

if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "to-json":
        s = json.dumps(parse(open(sys.argv[2], "rb").read()), ensure_ascii=False)
        if len(sys.argv) > 3: open(sys.argv[3], "w").write(s)
        else: print(s)
    elif len(sys.argv) == 4 and sys.argv[1] == "from-json":
        open(sys.argv[3], "wb").write(build(json.load(open(sys.argv[2]))))
    else:
        sys.exit(__doc__)
