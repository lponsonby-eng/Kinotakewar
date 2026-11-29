#!/usr/bin/env python3
"""Index every top-level definition in decoded (UTF-8) Vahren scripts.

Vahren scripts are made of blocks:   kind name [: parent] { key = value ... }
kinds include: unit, class, skill, skillset, power, spot, race, attribute,
field, object, scenario, event, story, world, fight, context, sound, detail ...

  vahren_index.py SCRIPT_UTF8_DIR OUT_DIR
writes OUT_DIR/index.tsv (kind, name, parent, display name, file, line) and
OUT_DIR/<kind>.json with every key/value of each block (inheritance not resolved).
"""
import json, pathlib, re, sys, collections

HEAD = re.compile(r"^\s*([A-Za-z_]+)\s+([^\s{:]+)\s*(?::\s*([^\s{]+))?\s*(\{)?\s*$")
KV = re.compile(r"^\s*([A-Za-z0-9_@]+)\s*=\s*(.*?)\s*;?\s*$")

def strip_comment(line):
    i = line.find("//")
    return line if i < 0 else line[:i]

def parse_file(path, rel):
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    out, i, n = [], 0, len(lines)
    while i < n:
        m = HEAD.match(strip_comment(lines[i]))
        if not m:
            i += 1; continue
        kind, name, parent, brace = m.groups()
        start = i
        if not brace:
            j = i + 1
            while j < n and not strip_comment(lines[j]).strip(): j += 1
            if j >= n or strip_comment(lines[j]).strip() != "{":
                i += 1; continue
            i = j
        depth, body, i = 1, [], i + 1
        while i < n and depth:
            s = strip_comment(lines[i])
            depth += s.count("{") - s.count("}")
            if depth: body.append(lines[i])
            i += 1
        kv = {}
        if kind not in ("event", "story", "scenario_event"):
            for b in body:
                mm = KV.match(strip_comment(b))
                if mm: kv[mm.group(1)] = mm.group(2)
        out.append(dict(kind=kind, name=name, parent=parent or "", file=rel, line=start + 1,
                        display=kv.get("name", ""), keys=kv))
    return out

def main(src, dst):
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    allb = []
    for p in sorted(src.rglob("*.dat")):
        allb += parse_file(p, str(p.relative_to(src)))
    with open(dst / "index.tsv", "w", encoding="utf-8") as f:
        f.write("kind\tname\tparent\tdisplay_name\tfile\tline\n")
        for b in allb:
            f.write("\t".join([b["kind"], b["name"], b["parent"], b["display"], b["file"], str(b["line"])]) + "\n")
    by = collections.defaultdict(list)
    for b in allb: by[b["kind"]].append(b)
    for k, v in by.items():
        (dst / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        print(f"{k:12s} {len(v)}")

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
