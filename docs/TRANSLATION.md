# Translation cleanup

The English release (v1.0) is a raw machine translation: Japanese punctuation (`、。！？`),
garbled grammar, and inconsistent names ("Hummer"/"Hamma"/"Hawnmer"). About 2,200 lines
were never translated at all, mostly in Battle Scenario mode, character bios and bosses.
`mods/translation/` fixes this by retranslating from the **Japanese source text**.

## Where the Japanese comes from

The English release ships only English scripts. Japanese copies of almost every script
file survive inside community mods for the Japanese game, mirrored on archive.org as
[`kinotakeif`](https://archive.org/details/kinotakeif) ("きのたけifアップローダー").
`オリシナMOD.zip` contains a near-complete Japanese script set, and `最新版バグ修正MOD.zip`
holds the latest official story and character files. Because these are mods, a few blocks
differ from vanilla. Alignment works block by block, so changed content simply doesn't
pair up.

```bash
scripts/translation/fetch_jp_sources.sh      # -> game/jp_sources/ex/  (gitignored)
python3 -I scripts/translation/align.py decompiled/script_utf8 game/jp_sources/ex decompiled/translation
python3 -I scripts/translation/tools.py glossary
```

`align.py` writes `decompiled/translation/<file>.jsonl`. Each record is one player-visible
text slot (`talk`, `msg`, `dialog`, `select`, `choice`, `name`, `help`, …) with its
English and aligned Japanese. Coverage: 24,309 strings, 97.5% with Japanese aligned.

## The mod

```
mods/translation/
  normalize            marker: punctuation pass on every display string not yet retranslated
  glossary_extra.tsv   hand-picked term renderings (peoples, institutions, full names)
  strings/<file>.tsv   retranslated strings:  <unit id> TAB <hash> TAB <new English>
```

* **Unit id** = `<script file>:<line in the English UTF-8 script>:<slot>`, for example
  `e_ev_op.dat:44:0`. The **hash** is the first 8 hex digits of the SHA-1 of the original
  English, so a string is skipped with a warning if the base text ever differs.
* `scripts/build_mod.sh mods/translation` runs `scripts/translation/apply.py`. It replaces
  the listed strings, then runs the punctuation pass over everything else.
* The punctuation pass (`vtext.normalize`) converts `、。！？：～「」…`, fixes spacing, and
  lowercases MT-capitalised words after commas. It leaves untranslated Japanese alone, and
  never adds or removes engine-significant characters (`; ( ) { } = @ & $ #`). That's checked
  across all 24k strings. One lesson learned: an ASCII `;` ends a multi-line value, so `；`
  becomes `,`.

## Workflow for translating a file

```bash
python3 -I scripts/translation/tools.py todo                       # progress per file
python3 -I scripts/translation/tools.py batch e_ev_op.dat 0 50      # id, hash, speaker, JP, EN, glossary hits
#   ... write lines into mods/translation/strings/e_ev_op.tsv ...
python3 -I scripts/translation/tools.py check                       # ids, hashes, placeholders, forbidden chars
scripts/build_mod.sh mods/translation && HEADLESS=1 scripts/run_wine.sh   # load test
```

Style rules:
* Translate from the Japanese and use the English as a hint. Names must follow the glossary,
  which is built from the game's own database names (`Hawnmer Parliament`, `Dourill Front`,
  `Kino`, …) plus `glossary_extra.tsv`.
* Keep `$` line breaks in roughly the same places. The message window wraps poorly, so aim
  for 3 lines or fewer and about 60 characters per line.
* Keep `&var&` placeholders and `――` dashes. Use `...` for `……`.
* Never add `;` (it ends multi-line values) or unbalanced parentheses. Never add commas inside
  `choice(...)` or `exit(...)`, where commas separate arguments.
* Engine parsing rules learned from in-game load tests, all enforced by `tools.py check`:
  - `name`, `head*`, `power_name` and `begin_text` values must not contain a comma. The engine
    reads it as a list separator.
  - A key value must not start with a number followed by text (`name = 1903 Flyer`). The engine
    parses the number and then rejects the rest. Write "The 1903 Flyer" instead.
  - `choice(...)`/`select(...)` text must not contain ASCII parentheses. Use full-width （）.
    `msg`/`talk`/`dialog` accept balanced ones.
* After a large batch, run a load test: build the mod, start it headless and wait for the title
  screen. A script error shows a dialog naming the file and line.
* Natural, in-character English. The game is a parody full of memes and puns, so keep the
  jokes and render them for an English reader rather than literally.

## UI strings from the engine

Interface text built into `Vahren.exe` is translated through `script/language*.txt`.
The engine loads that file pattern with a wildcard, and each entry is
`Japanese` / `=` / `English`, matched exactly. `$$$ ### %%% &&&` are filled in by the
engine. The original translators missed 309 strings, such as `$$$の人材`, which shows up as
"Neutral Provinceの人材". `mods/translation/script/language_fix.txt` adds them. It is copied
into the game's script folder at build time (`script/` overlay in `build_mod.sh`).

They were found by scanning the exe's `.rdata`/`.data` sections for Shift-JIS strings that
no language file covers. Some engine messages are looked up as whole multi-line strings
joined with `\n` (see the existing entries), so an entry for a single fragment only takes
effect where the engine uses that fragment on its own. Confirmed in game: the wandering-talent
window now reads "Talents of Neutral Province".
