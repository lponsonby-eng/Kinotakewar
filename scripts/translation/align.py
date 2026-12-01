#!/usr/bin/env python3
"""Align every English display string in the game scripts with its Japanese source.

The English release (v1.0) ships only machine-translated English scripts. Japanese
copies of (nearly) every script file survive inside community mods mirrored in the
archive.org item `kinotakeif` (see scripts/translation/fetch_jp_sources.sh). Mods edit
some content, so files are aligned block by block (`kind id { ... }`) and, inside a
block, line by line on a "skeleton" (the line with its display text masked out).

  align.py EN_SCRIPT_UTF8_DIR JP_EXTRACT_DIR OUT_DIR

Writes OUT_DIR/<file>.jsonl, one record per English display-text unit:
  {"id": "ev_n.dat:1234:0", "file", "line", "kind": "talk|msg|key:name|bare|...",
   "speaker", "block", "en", "jp", "jp_src"}
and OUT_DIR/coverage.tsv (units / aligned per file).
`id` = file : 1-based line in the English UTF-8 script : text slot on that line.
"""
import collections, difflib, json, pathlib, re, sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtext import JP, DISPLAY_KEYS, read_script, units_of_line, blocks  # noqa: E402


def parse(lines):
    by = collections.OrderedDict()
    for i, (l, b) in enumerate(zip(lines, blocks(lines))):
        sk, us = units_of_line(l)
        us = [(k, sp, tx) for k, sp, tx, _ in us]
        if sk == "":
            continue
        by.setdefault(b, []).append((i, sk, us))
    return by


def is_display(kind, en, jp):
    """Keep only player-visible text: anything whose Japanese source has Japanese in it,
    plus unaligned text in known display slots."""
    # continuation lines of identifier lists (skill/unit ids), not text
    if kind == "bare" and re.fullmatch(r"[\w@*.]+(\s*[,*]\s*[\w@*.]+)*\s*,?\s*", en) and re.search(r"[_\d]", en):
        return False
    if jp is not None:
        if JP.search(jp) or (kind.startswith("key:") and kind[4:] in DISPLAY_KEYS and jp != en):
            return True
        # paired with a non-Japanese line (e.g. a mod's restructured block): keep English prose
        return not kind.startswith("key:") and bool(
            re.search(r"[A-Za-z]{2,}[ ,.'-]+[A-Za-z]{2,}", en) or re.search(r"[A-Za-z]{3,}[.!?]+\$?$", en))
    if kind.startswith("key:"):
        return kind[4:] in DISPLAY_KEYS or kind[4:].endswith("_text")
    return True


def has_text(t):
    return bool(re.search(r"[A-Za-z぀-鿿]", t))


def align_file(en_lines, jp_cands):
    en = parse(en_lines)
    jps = [(src, parse(lines)) for src, lines in jp_cands]
    result = {}
    for b, items in en.items():
        need = [k for k, (_, _, us) in enumerate(items) if us]
        for src, jp in jps:
            if not need or b not in jp:
                continue
            jitems = jp[b]
            sm = difflib.SequenceMatcher(None, [x[1] for x in items], [x[1] for x in jitems], autojunk=False)
            for tag, a1, a2, b1, b2 in sm.get_opcodes():
                if tag == "equal" or (tag == "replace" and a2 - a1 == b2 - b1):
                    for k in range(a2 - a1):
                        ei, ej = items[a1 + k], jitems[b1 + k]
                        if not ei[2] or (a1 + k) not in need:
                            continue
                        if ei[1] != ej[1] and not (ei[1] == "§" or ej[1] == "§"):
                            continue
                        if len(ei[2]) != len(ej[2]):
                            continue
                        for slot, (eu, ju) in enumerate(zip(ei[2], ej[2])):
                            result[(ei[0], slot)] = (ju[2], src)
                        need.remove(a1 + k)
    units = []
    for b, items in en.items():
        for li, sk, us in items:
            for slot, (kind, spk, text) in enumerate(us):
                if not has_text(text):
                    continue
                jp, src = result.get((li, slot), (None, None))
                if not is_display(kind, text, jp):
                    continue
                if jp is not None and not JP.search(jp) and not kind.startswith("key:"):
                    jp, src = None, None        # bogus pairing: no Japanese source for this line
                units.append(dict(line=li + 1, slot=slot, kind=kind, speaker=spk, block=b,
                                  en=text, jp=jp, jp_src=src))
    return units


def main(en_dir, jp_dir, out_dir):
    en_dir, jp_dir, out_dir = map(pathlib.Path, (en_dir, jp_dir, out_dir))
    out_dir.mkdir(parents=True, exist_ok=True)
    cands = collections.defaultdict(list)
    for p in jp_dir.rglob("*.dat"):
        cands[p.name].append(p)
    cov = ["file\tunits\taligned\tjp_sources"]
    for ep in sorted(en_dir.rglob("*.dat")):
        rel = ep.relative_to(en_dir)
        base = ep.name[2:] if ep.name.startswith("e_") else ep.name
        en_lines = read_script(ep)
        # rank candidates by how many English block ids they share
        en_blocks = set(blocks(en_lines))
        ranked = []
        for c in cands.get(base, []):
            cl = read_script(c)
            if not any(JP.search(x) for x in cl):
                continue
            ranked.append((len(en_blocks & set(blocks(cl))), -abs(len(cl) - len(en_lines)), str(c.relative_to(jp_dir)), cl))
        ranked.sort(reverse=True)
        units = align_file(en_lines, [(r[2], r[3]) for r in ranked])
        fid = str(rel)
        with open(out_dir / (fid.replace("/", "__") + ".jsonl"), "w", encoding="utf-8") as f:
            for u in units:
                u = {"id": f"{fid}:{u['line']}:{u['slot']}", "file": fid, **u}
                f.write(json.dumps(u, ensure_ascii=False) + "\n")
        n, a = len(units), sum(1 for u in units if u["jp"] is not None)
        cov.append(f"{fid}\t{n}\t{a}\t{len(ranked)}")
        print(f"{fid:40s} {a:6d}/{n:<6d} {100*a/max(n,1):5.1f}%  ({len(ranked)} JP candidates)")
    (out_dir / "coverage.tsv").write_text("\n".join(cov) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
