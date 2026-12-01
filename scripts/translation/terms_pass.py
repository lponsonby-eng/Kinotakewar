#!/usr/bin/env python3
"""Apply mods/translation/term_fixes.tsv to the English column of every strings/*.tsv.

  terms_pass.py [--dry-run]

Rows are "<variant> TAB <pinned form>", applied in file order, as plain phrase
replacements bounded by non-letters, so that e.g. "Fuhrer" does not touch "Fuehrer".
Run after parallel translation jobs to unify names they rendered differently.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MOD = ROOT / "mods" / "translation"


def main(dry):
    rules = []
    for line in (MOD / "term_fixes.tsv").read_text(encoding="utf-8").split("\n"):
        if line and not line.startswith("#") and "\t" in line:
            a, b = line.split("\t")[:2]
            rules.append((re.compile(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])"), b, a))
    total = 0
    for f in sorted((MOD / "strings").glob("*.tsv")):
        lines = f.read_text(encoding="utf-8").split("\n")
        changed = 0
        for i, line in enumerate(lines):
            parts = line.split("\t")
            if line.startswith("#") or len(parts) != 3:
                continue
            new = parts[2]
            for rx, b, _ in rules:
                new = rx.sub(b, new)
            if new != parts[2]:
                changed += 1
                lines[i] = "\t".join(parts[:2] + [new])
        if changed:
            total += changed
            print(f"{f.name}: {changed} lines")
            if not dry:
                f.write_text("\n".join(lines), encoding="utf-8")
    print(f"{total} lines {'would change' if dry else 'changed'}")


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
