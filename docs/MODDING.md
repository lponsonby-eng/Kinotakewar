# Modding notes: Kinoko Takenoko War IF (Vahren engine)

All paths below are relative to `decompiled/script_utf8/`, which `scripts/decompile.sh` creates.
That folder mirrors `game/.../kinotake/script/`. Line numbers come from `decompiled/index/index.tsv`.

## 1. How the game is built

The Vahren engine (`Vahren.exe`) is a generic strategy-game runtime. When it starts, it:

1. reads `debug_paper.txt` next to the exe. Line 1 names the game folder (`kinotake`).
2. loads **every** `*.dat` file under `kinotake/script/` recursively. Folder and file names
   don't matter to the engine; they are only the authors' organisation. All blocks share
   one global namespace, so a block id defined twice is a conflict.
3. resolves image, sound and map names against the asset folders (`image/`, `face/`, `icon/`,
   `flag/`, `stage/`, `bgm/`, `sound/`, …). References leave off the extension
   (`image = kino11`, `face = kino.png`, `playBGM(kino01.mp3)` are the forms used).

There is no compiled game code to decompile. **The `.dat` scripts are the game.** The exe
only matters for changes to engine behaviour (see §6).

### Script syntax

```
kind id [: parent_id]
{
    key = value
    key@scenario_id = value      // override that applies only in that scenario (orsc1, orsc2, …)
    list_key = a, b*3, c         // "*N" = count / weight / level, depending on the key
    text = Line one$Line two;    // "$" = newline; long text may end with ";" and span lines
}
```

* `: parent` inherits all keys from the parent block (e.g. `class kino_infight : infightbase`).
* `@` as a value usually means "empty / none / inherit default".
* `event`, `story` and `scenario` bodies also contain imperative code:
  `if (...) { }`, `set(var, 1)`, `talk(unit, text)`, `msg(...)`, `addUnit(...)`,
  `playBGM(...)`, `scroll(spot)`, `linkSpot(a, b)`, `event(other_event)`, `wait(n)`, …
  The most-used calls are `wait`, `talk`, `erase`, `msg`, `if`, `volume`, `set`, `event`,
  `dialog`, `addUnit`, `playBGM`, `scroll`, `addDiplo`.

## 2. Where moddable things live

| What | Block kind | File(s) | Notes |
|---|---|---|---|
| **Factions / nations** | `power` (29 main) | `e_db_power.dat` | `name`, `master` (leader unit), `money`, `home` spots, `member` spots, `staff` (recruitable classes), `merce`, `diplo`/`league` (relations), `diff`, `text` |
| **Territories (world map)** | `spot` (143) | `e_db_spot.dat` | `name`, `map` (battle map file), `x`/`y` on the world map, `gain` (income), `castle`, `limit`, `monster` (garrison), `member@scenario` (starting units) |
| **World-map links & starting setup** | `scenario` | `e_sc1.dat` (`orsc1`), `e_sc2.dat` (`orsc2`), `e_sc_tuto.dat`, `scenario_rnd/e_sc_rnd.dat` | `power = …` and `spot = …` lists, `roam` units, `linkSpot(a,b[,route_sea])` roads, `world`/`fight` = events run on the strategy and battle screens |
| **Named characters (heroes)** | `unit` | `db_unit/e_db_unit_n.dat` (625), boss files `db_unit/e_db_unit_boss_*.dat`, random-scenario units `scenario_rnd/e_db_unit_rsc.dat` | base stats `hp mp attack defense magic magdef speed dext move hprec mprec`, growth `multi`, `*_max` caps, `class` (troop type), `skill`, `learn` (level → skills), `consti` (resistances), `member` (escort troops), `price`, `cost`, `face`, `image`, `dead`/`join` lines |
| **Troop types (generic units)** | `class` | `db_class/e_class_{inf,gun,cav,art,mag,sum,beast,dead,def,ship,hq}.dat` | base templates such as `infightbase` hold the stats; children set `name`, `image`, `skill`, `change = next_class * level` (promotion), `price`, `cost`, `movetype`, `consti` |
| **Skills / attacks / spells** | `skill` (2,925) | `db_skill/e_skill_*.dat` (inf, gun, art, mag, sum, sup, sp, ls, eff, hq) | `func` (sword, missile, …), `str = attack * 150` (damage formula), `attr`, `range`, `rush` (hits), `knock`, `image`, `sound`, `next` (chained sub-skill), `help` text |
| **Skill groups** | `skillset` | `db_skill/e_skillset.dat` | |
| **Races** | `race` | `e_db_race.dat` | `name`, `align`, `brave`, `movetype`, `consti` |
| **Movement / terrain types** | `movetype` | `e_db_attribute.dat` | |
| **Map tiles** | `field` (321), `object` (105) | `e_db_field.dat` | `image` (in `stage/field` or `stage/object`), `attr`, `color` |
| **Battle maps** | binary `.map` | `kinotake/stage/*.map` | format in §4. Use `scripts/vahren_map.py` or the bundled `MapMaker.jar` |
| **Story & events** | `event` (1,120), `story` (336) | `e_ev_op.dat` (openings), `e_ev_n.dat` (main), `e_ev_ed.dat` (endings), `e_ev_bt.dat` (battle), `e_ev_win.dat`, `e_ev_rnd*.dat` | dialogue, unit gifts, diplomacy changes |
| **Battle-scenario mode** | mixed | `scenario_bt/db_bt*.dat` | self-contained unit/class/skill/spot sets |
| **Game systems written in script** | `event` | `sys_act/e_act_*.dat` | AI (`AI_db`, `AI_pol`), politics (`pol`, `pol_db`), cards, NPC level-ups, UI |
| **Global engine settings** | `context` | `e_context.dat` | troop limits (`member`), ranges, `battle_fast`, bloom effects, sound volume table (`sound { … }`) |
| **UI translation strings** | — | `language*.txt` | pairs of `Japanese` / `=` / `English`. Edit the English line to change UI text |

Find anything quickly:

```bash
grep -P '^unit\tkino\t'      decompiled/index/index.tsv     # where is unit "kino" defined?
grep -P '^class\t'           decompiled/index/index.tsv | less
grep -rn 'Light Maceman'     decompiled/script_utf8/        # search by display name
python3 -c "import json;print([u['keys'].get('attack') for u in json.load(open('decompiled/index/unit.json')) if u['name']=='kino'])"
```

## 3. Mod workflow used in this repo

Mods are stored as **unified diffs** against `decompiled/script_utf8/`, plus optional
replacement assets. That way the repo only holds our changes, not copies of the
developer's files.

```
mods/<name>/
  README.md          what the mod does
  *.patch            diff -u a/<path> b/<path>  (paths relative to script_utf8/)
  assets/            optional, copied over kinotake/ (e.g. assets/face/kino.png)
```

To create a patch:

```bash
cp -r decompiled/script_utf8 /tmp/a && cp -r decompiled/script_utf8 /tmp/b
$EDITOR /tmp/b/e_db_power.dat
(cd /tmp && diff -ru a b) > mods/my_mod/01_change.patch   # paths become a/... b/...
scripts/build_mod.sh mods/my_mod            # -> game/modded/ with re-encoded UTF-16 scripts
```

Then run `game/modded/Vahren.exe` on Windows (Japanese locale or Locale Emulator) or under
Wine (see §3a). **Start a new game.** Values from a save file override the script values.
Several mods can be stacked: `scripts/build_mod.sh mods/a mods/b`.

If you edit files directly in the game folder instead, keep them **UTF-16LE with BOM and
CRLF**. `scripts/vahren_text.py encode` does this conversion.

## 3a. Running and testing under Wine (Linux)

```bash
scripts/install_wine.sh                 # WineHQ wine-stable + Xvfb/xdotool/ImageMagick + ja_JP locale (root/sudo)
scripts/run_wine.sh                     # play game/modded (or the original if no mod is built)
scripts/run_wine.sh original            # play the unmodded game
HEADLESS=1 scripts/run_wine.sh          # start on a virtual display :99, for scripted tests
DISPLAY=:99 import -window root shot.png
scripts/run_wine.sh stop
```

What we found:

* **Use WineHQ's packages, not the distro's.** Ubuntu 24.04's own Wine 9.0 segfaults on startup
  in a cloud container: its 32-bit side ships without the `wine-preloader`. WineHQ
  `winehq-stable` 11.0 runs the game.
* First-run setup asks to install Wine Mono/Gecko. On a headless display that dialog blocks
  forever. The game is native C++, so `run_wine.sh` disables both
  (`WINEDLLOVERRIDES=mscoree,mshtml=`).
* The Wine prefix lives in `game/wineprefix/`, which is gitignored.
* Tested so far: the title screen, the scenario list, the S1 world map, and
  the nation hover panel. With `mods/rich_start` the Hawnmer Parliament showed
  "Capital 200000". Sound is untested; the container has no audio device.
* xdotool clicks need an explicit press and release with a short gap
  (`mousedown 1; sleep 0.2; mouseup 1`). A plain `click` is sometimes ignored by the game.
  Hovering over a nation in the right-hand list shows its treasury, income and unit count
  in the bottom-left panel, which is a quick way to check power/money mods.

## 4. `.map` battle-map format

Recovered from `MapMaker.jar` (`system/TopBar.save()` / `load()`) and verified by a
byte-exact round trip of all 178 maps:

```
u8 width, u8 height                          (max 255 x 255)
repeat width*height times (row-major, y outer):
    repeat 0..n chips:
        u8 type
        ASCII name bytes
        0xFE                                 end of chip
    0xFF                                     end of cell
type 0   = field (ground) chip    -> stage/field/<name>.png,  defined by `field` blocks
type 1   = object chip            -> stage/object/<name>.png, defined by `object` blocks
type >=2 = unit placement:  direction = (type & 0x0F) - 2   (0..7 = N, NW, W, SW, S, SE, E, NE)
                            formation = type >> 4
           name = a unit/class id, or a tag (`@`, `@0`, …) that battle scripts fill in
```

```bash
python3 scripts/vahren_map.py to-json  game/extracted/e_kinotake_war/kinotake/stage/battle1.map b1.json
python3 scripts/vahren_map.py from-json b1.json battle1.map
```

## 5. Assets

All assets are loose standard files, so you replace them by dropping in a file with the same
name (keep the same pixel size for sprites). The `assets/` folder of a mod does this.
Character portraits use a colour key: `face_colorkey = 0, 255, 131` in `e_context.dat`
marks that green as transparent.

## 6. The engine (`Vahren.exe`)

* 32-bit MSVC 2010 C++, not packed. Ghidra output is in `decompiled/vahren_exe/Vahren.c`.
* No symbols are shipped (the PDB is not included), so function names are `FUN_xxxxxxxx`.
  Useful anchors: the ASCII string dump (`strings_ascii.txt`) contains the script keywords
  (`attack_max`, `linkSpot`, `addUnit`, …), and their cross-references in Ghidra lead to the
  parser and the built-in function table.
* Engine patching is only needed for things the script language can't express. Vahren is
  shared by many fan games, and its built-in keys and functions are documented by the
  Japanese Vahren community (search "ヴァーレントゥーガ リファレンス").
