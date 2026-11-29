#!/usr/bin/env python3
"""Apply a translation mod to a UTF-8 copy of the game scripts (used by build_mod.sh).

  apply.py WORK_SCRIPT_DIR MOD_DIR

MOD_DIR may contain:
  normalize            (empty marker file) run the punctuation pass on every display
                       string that still has Japanese punctuation in it
  strings/*.tsv        replacement text, one unit per line:
                         <unit id> TAB <hash of the original English> TAB <new English>
                       ids/hashes come from scripts/translation/align.py output; a hash
                       mismatch means the base scripts changed and the line is skipped.
                       Lines starting with '#' are comments.
Text conventions in the game: `$` = line break, `&name&` = variable, keep both.
"""
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtext import DISPLAY_KEYS, normalize, short_hash, units_of_line  # noqa: E402

DISPLAY_CALLS = {"talk", "msg", "dialog", "select", "choice", "choiceTitle", "exit", "chat"}


def is_display_unit(kind, text):
    if kind in DISPLAY_CALLS:
        return True
    if kind.startswith("key:"):
        k = kind[4:]
        return k in DISPLAY_KEYS or k.endswith("_text")
    return kind == "bare"


def load_strings(mod):
    out, bad = {}, 0
    for f in sorted((mod / "strings").glob("*.tsv")) if (mod / "strings").is_dir() else []:
        for n, line in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) != 3:
                print(f"  {f.name}:{n}: expected 3 tab-separated fields", file=sys.stderr)
                bad += 1
                continue
            out[parts[0]] = (parts[1], parts[2])
    return out, bad


def main(work, mod):
    work, mod = pathlib.Path(work), pathlib.Path(mod)
    do_norm = (mod / "normalize").exists()
    strings, bad = load_strings(mod)
    by_file = {}
    for uid, v in strings.items():
        f, line, slot = uid.rsplit(":", 2)
        by_file.setdefault(f, {})[(int(line), int(slot))] = v
    stats = dict(replaced=0, normalized=0, stale=0, missing=0)
    files = sorted(work.rglob("*.dat"))
    for p in files:
        rel = str(p.relative_to(work))
        todo = by_file.pop(rel, {})
        if not todo and not do_norm:
            continue
        lines = p.read_text(encoding="utf-8").split("\n")
        changed = False
        for i, line in enumerate(lines):
            _, units = units_of_line(line)
            if not units:
                continue
            # edit right-to-left so earlier spans stay valid
            for slot in sorted(range(len(units)), key=lambda s: -units[s][3][0]):
                kind, _, text, (a, b) = units[slot]
                new = None
                if (i + 1, slot) in todo:
                    h, repl = todo.pop((i + 1, slot))
                    if h != short_hash(text):
                        stats["stale"] += 1
                        print(f"  stale: {rel}:{i+1}:{slot} (original English changed)", file=sys.stderr)
                    else:
                        new = repl
                        stats["replaced"] += 1
                if do_norm and is_display_unit(kind, text):
                    n2 = normalize(new if new is not None else text, kind)
                    if new is None and n2 != text:
                        stats["normalized"] += 1
                    new = n2
                if new is not None and new != text:
                    line = line[:a] + new + line[b:]
                    changed = True
            lines[i] = line
        stats["missing"] += len(todo)
        for (ln, sl) in todo:
            print(f"  no such unit: {rel}:{ln}:{sl}", file=sys.stderr)
        if changed:
            p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    for f, todo in by_file.items():
        stats["missing"] += len(todo)
        print(f"  no such file: {f} ({len(todo)} strings)", file=sys.stderr)
    print(f"  translation: {stats['replaced']} replaced, {stats['normalized']} punctuation-fixed, "
          f"{stats['stale']} stale, {stats['missing']} unmatched, {bad} malformed")
    return 1 if (stats["stale"] or stats["missing"] or bad) else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
