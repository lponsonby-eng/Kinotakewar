#!/usr/bin/env python3
"""Translation workbench helpers. Run align.py first (output in decompiled/translation/).

  tools.py glossary                    build decompiled/translation/glossary.tsv: Japanese
                                       proper nouns -> the English names used by the game's
                                       database files, plus mods/translation/glossary_extra.tsv
  tools.py batch FILE [START [COUNT]]  print aligned units of one script file for translating:
                                       id, hash, kind/speaker, JP, current EN
  tools.py todo [FILE]                 per-file count of units without a translation yet
  tools.py check [GLOB]                validate mods/translation/strings/*.tsv (or GLOB)
  tools.py terms TEXT                  look up glossary entries occurring in a Japanese text
"""
import collections
import glob
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtext import KANA_KANJI, MULTI_ARG_CALLS, short_hash  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
ALIGN = ROOT / "decompiled" / "translation"
MOD = ROOT / "mods" / "translation"
NAME_KINDS = ("key:name", "key:power_name", "key:name2", "key:head", "key:head2", "key:head3")


def units(file=None):
    pat = "*.jsonl" if file is None else file.replace("/", "__") + ".jsonl"
    for f in sorted(glob.glob(str(ALIGN / pat))):
        for line in open(f, encoding="utf-8"):
            yield json.loads(line)


def done_ids():
    ids = set()
    for f in sorted((MOD / "strings").glob("*.tsv")):
        for line in f.read_text(encoding="utf-8").split("\n"):
            if line and not line.startswith("#"):
                ids.add(line.split("\t", 1)[0])
    return ids


def glossary():
    g = collections.defaultdict(collections.Counter)
    for u in units():
        if u["jp"] and u["kind"] in NAME_KINDS and not u["file"].startswith(("db_skill", "e_db_field")):
            jp, en = u["jp"].strip(), u["en"].strip()
            # skip generic 1-2 character kanji words (e.g. 代表 "President" as a title)
            if re.fullmatch(r"[\u4e00-\u9fff]{1,2}", jp):
                continue
            if jp and en and jp != en and not KANA_KANJI.search(en) and len(jp) < 40:
                g[jp][en] += 1
    # the game's own UI translation table: "<Japanese>\n=\n<English>"
    for lf in sorted((ROOT / "decompiled" / "script_utf8").glob("language*.txt")):
        t = lf.read_text(encoding="utf-8").split("\n")
        for i in range(1, len(t) - 1):
            if re.fullmatch(r"[\u4e00-\u9fff]{1,2}", t[i - 1].strip()):   # generic UI words (決定=YES)
                continue
            if t[i].strip() == "=" and KANA_KANJI.search(t[i - 1]) and t[i + 1].strip() \
                    and not KANA_KANJI.search(t[i + 1]) and 2 <= len(t[i - 1].strip()) < 20:
                g[t[i - 1].strip()][t[i + 1].strip()] += 5
    extra = MOD / "glossary_extra.tsv"
    if extra.exists():
        for line in extra.read_text(encoding="utf-8").split("\n"):
            if line and not line.startswith("#") and "\t" in line:
                jp, en = line.split("\t")[:2]
                g[jp] = collections.Counter({en: 999})
    out = ALIGN / "glossary.tsv"
    with open(out, "w", encoding="utf-8") as f:
        for jp in sorted(g, key=lambda k: (-len(k), k)):
            f.write(f"{jp}\t{g[jp].most_common(1)[0][0]}\n")
    print(f"{len(g)} terms -> {out}")


def load_glossary():
    p = ALIGN / "glossary.tsv"
    return [l.split("\t") for l in p.read_text(encoding="utf-8").split("\n") if "\t" in l] if p.exists() else []


def terms(text, gl=None):
    gl = gl or load_glossary()
    found, rest = [], text
    for jp, en in gl:                      # longest first
        if len(jp) >= 2 and jp in rest:
            found.append(f"{jp}={en}")
            rest = rest.replace(jp, "\0")
    return found


def batch(file, start=0, count=200):
    done = done_ids()
    gl = load_glossary()
    us = [u for u in units(file)]
    for u in us[start:start + count]:
        mark = "*" if u["id"] in done else " "
        who = f"{u['kind']}" + (f"({u['speaker']})" if u["speaker"] else "")
        t = terms(u["jp"] or "", gl)
        print(f"{mark}{u['id']}\t{short_hash(u['en'])}\t{who}\n   JP: {u['jp']}\n   EN: {u['en']}"
              + (f"\n   GL: {'; '.join(t)}" if t else ""))
    print(f"-- {file}: units {start}..{min(start+count, len(us))-1} of {len(us)}")


def todo(file=None):
    done = done_ids()
    c, n = collections.Counter(), collections.Counter()
    for u in units(file):
        n[u["file"]] += 1
        if u["id"] not in done:
            c[u["file"]] += 1
    for f in sorted(n):
        print(f"{f:40s} {n[f]-c[f]:6d}/{n[f]:<6d} done")
    print(f"TOTAL {sum(n.values())-sum(c.values())}/{sum(n.values())}")


def check(pattern="*.tsv"):
    all_units = list(units())
    by_id = {u["id"]: u for u in all_units}
    # key kinds whose values contain commas somewhere in the original game; in any other
    # key (name, head, power_name, begin_text...) a comma is read as a list separator
    comma_ok = {u["kind"] for u in all_units if u["kind"].startswith("key:") and "," in u["en"]}
    comma_ok |= {k for k in {u["kind"] for u in all_units} if k.startswith(("key:n_", "key:c_", "key:camp"))}
    errs = 0
    for f in sorted((MOD / "strings").glob(pattern)):
        seen = set()
        for n, line in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")

            def err(msg):
                nonlocal errs
                errs += 1
                print(f"{f.name}:{n}: {msg}")
            if len(parts) != 3:
                err("need 3 tab-separated fields"); continue
            uid, h, new = parts
            if uid in seen:
                err(f"duplicate id {uid}")
            seen.add(uid)
            u = by_id.get(uid)
            if not u:
                err(f"unknown id {uid}"); continue
            if h != short_hash(u["en"]):
                err(f"hash mismatch for {uid}")
            if KANA_KANJI.search(new):
                err(f"Japanese left in {uid}")
            ph = r"&@?[A-Za-z_]\w*&"
            if re.findall(ph, u["en"]) and sorted(re.findall(ph, new)) != sorted(re.findall(ph, u["en"])):
                err(f"&var& placeholders differ in {uid}")
            if u["kind"] in MULTI_ARG_CALLS and "," in new and "," not in u["en"]:
                err(f"comma added inside {u['kind']}() in {uid}")
            # a call may open on the previous line, so compare with the original's balance
            nb = new.count("(") - new.count(")")
            if nb != 0 and nb != u["en"].count("(") - u["en"].count(")"):   # balanced is always safe
                err(f"unbalanced parentheses in {uid}")
            if new.count(";") > u["en"].count(";"):
                err(f"';' added in {uid} (ends multi-line values; use ',' or ' - ')")
            if u["kind"] in ("choice", "select", "exit", "choiceTitle") and ("(" in new or ")" in new) \
                    and "(" not in u["en"] and ")" not in u["en"]:
                err(f"ASCII parenthesis inside {u['kind']}() in {uid} (use full-width （）)")
            numtxt = r"\s*[-+]?\d+(\.\d+)?%?\s+\S"     # "1903 Flyer": number token, then more text
            if u["kind"].startswith("key:") and re.match(numtxt, new) and not re.match(numtxt, u["en"]):
                err(f"value of {uid} starts with a number then text (engine rejects it)")
            if u["kind"].startswith("key:") and u["kind"] not in comma_ok and "," in new:
                err(f"comma in {u['kind']} value {uid} (read as a list separator; use ' - ')")
            if not new.strip():
                err(f"empty text for {uid}")
    print(f"{errs} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "glossary":
        glossary()
    elif cmd == "batch":
        batch(a[1], int(a[2]) if len(a) > 2 else 0, int(a[3]) if len(a) > 3 else 200)
    elif cmd == "todo":
        todo(a[1] if len(a) > 1 else None)
    elif cmd == "check":
        sys.exit(check(a[1] if len(a) > 1 else "*.tsv"))
    elif cmd == "terms":
        print("\n".join(terms(" ".join(a[1:]))))
    else:
        sys.exit(__doc__)
