# Kinotakewar

Tooling and notes for modding **Kinoko Takenoko War IF – the placid Dies Irae** (English v1.0).
It is a fan-made Windows turn-based strategy and real-time battle game whose factions are
parodies of Japanese snack companies.

This repo contains **only our own material**: scripts, notes and mod patches. The game
itself, its scripts and assets, and anything decompiled from it belong to the original
developers (dyn-industry-sub.net). Those files are downloaded and generated locally into
gitignored folders and are never committed.

| | |
|---|---|
| Source | Internet Archive item [`e_kinotake_war`](https://archive.org/details/e_kinotake_war): one file, `e_kinotake_war.zip` (258 MB, 2769 files, sha1 `3f3c67f7…0ea8`) |
| Platform | Windows (32-bit x86 PE; also runs under Wine). Needs a Japanese-capable locale. |
| Engine | **Vahren** (ヴァーレントゥーガ / "Vahren Tooga" engine), a Japanese freeware SLG engine. `Vahren.exe` is native C++ (MSVC 2010, PDB path `...\Projects\Vahren\Release\Vahren.pdb`). |
| Game logic | **Plain-text scripts** in `kinotake/script/**.dat` (UTF-16LE + BOM, CRLF). They are not compiled or encrypted; the engine interprets them at startup. |
| Maps | Custom binary `.map` files, edited with the bundled `stage/MapMaker.jar` (Java). The format is documented below. |
| Assets | Loose PNG/JPG/BMP images, WAV/MP3/MID audio. No archives or packing. |

## Quick start

```bash
scripts/fetch_game.sh       # download + verify + extract  -> game/extracted/e_kinotake_war/
scripts/install_tools.sh    # CFR (+ Ghidra, ~450 MB; SKIP_GHIDRA=1 to skip) -> tools/
scripts/decompile.sh        # everything below -> decompiled/   (SKIP_GHIDRA=1 for the fast path)
scripts/build_mod.sh mods/rich_start   # build a modded copy of the game -> game/modded/
scripts/install_wine.sh && scripts/run_wine.sh   # Linux: play/test it under WineHQ Wine
```

Requirements: bash, curl, unzip, python3, patch, Java 21+ (for CFR and Ghidra), binutils `strings`.

Note: `archive.org/download/...` redirects to a storage node. If your network blocks that
node, `fetch_game.sh` falls back to the item's other storage servers (`ia800409` / `ia600409`).

### What `decompile.sh` produces (all gitignored)

| Path | Contents |
|---|---|
| `decompiled/script_utf8/` | All game scripts converted to UTF-8/LF. **This is effectively the game's source code.** |
| `decompiled/index/index.tsv` | Every definition (kind, id, parent, display name, file, line). ~8,500 entries. |
| `decompiled/index/<kind>.json` | Key/value fields for each `unit`, `class`, `skill`, `power`, `spot`, … |
| `decompiled/maps_json/*.json` | Every battle map converted to JSON (cells → field / object / unit chips). |
| `decompiled/mapmaker_src/` | `MapMaker.jar` decompiled with CFR (the source of the map-format notes). |
| `decompiled/assets_index.txt` | Asset counts per folder plus a full file list. |
| `decompiled/vahren_exe/` | Ghidra decompilation of the engine (`Vahren.c`), plus ASCII and UTF-16 string dumps. Only needed for engine-level hacks. |

## Repo layout

```
scripts/
  fetch_game.sh          download + checksum + extract the archive.org zip
  install_tools.sh       fetch CFR and Ghidra into tools/
  decompile.sh           produce decompiled/ (see table above)
  build_mod.sh           apply mods/* to a fresh copy of the game -> game/modded/
  install_wine.sh        install WineHQ Wine + headless helpers (Debian/Ubuntu)
  run_wine.sh            run the (modded) game under Wine; HEADLESS=1 for a virtual display
  vahren_text.py         decode/encode scripts  UTF-16LE+BOM+CRLF <-> UTF-8 (byte-exact round trip)
  vahren_map.py          .map <-> JSON (byte-exact round trip on all 178 maps)
  vahren_index.py        build the definition index
  ghidra/ExportDecompiled.java   Ghidra headless script: decompile all functions to one .c file
  translation/           Japanese source fetch, JP/EN aligner, apply step, workbench tools
mods/
  rich_start/            example mod (a .patch against decompiled/script_utf8)
  translation/           English translation cleanup, retranslated from Japanese (docs/TRANSLATION.md)
docs/
  MODDING.md             script language notes and where moddable things live
  TRANSLATION.md         how the translation cleanup works
```

## Game folder structure (after extraction)

```
e_kinotake_war/
  Vahren.exe               engine
  debug_paper.txt          line 1 = which game folder to load ("kinotake"); other lines are engine debug/zoom options
  *.bat                    launch at fixed resolution (Vahren.exe s 1280 960) or fullscreen (Vahren.exe f)
  a_system/                engine UI bits (cursor, loading screen)
  kinotake/                the game itself
    script/                ALL game logic and data (see docs/MODDING.md)
    image/   (827)         unit/battle sprites, referenced by `image =` in unit/class/skill blocks
    face/    (360)         character portraits, referenced by `face =`
    icon/    (415)         skill/UI icons, referenced by `icon =`
    chip/, chip2/          map/world chips and effect sprites
    flag/    (65)          faction flags, referenced by `flag =` in power blocks
    stage/                 battle maps *.map (178), field/ + object/ tile images, MapMaker.jar
    bgm/  sound/           music (mp3/mid) and sound effects (wav)
    picture/               event CGs (empty in this release)
    *.sav                  save games (these were left behind by the archive's uploader)
  script as downloaded/    an older copy of the scripts shipped in the zip (not used by the game)
```

See **[docs/MODDING.md](docs/MODDING.md)** for the code structure, where units, stats, levels and
assets live, and how to write mods.
