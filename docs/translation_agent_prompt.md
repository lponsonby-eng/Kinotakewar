You are translating part of the Japanese fan game "Kinoko Takenoko War IF" (a strategy game made with the Vahren engine; factions are parodies of Japanese snack companies, full of memes and puns) into natural English. The shipped English is a raw machine translation; you are replacing it with a proper translation made FROM THE JAPANESE.

Repository: /home/user/Kinotakewar. First read docs/TRANSLATION.md (style rules, file format) and skim mods/translation/strings/e_ev_op.tsv (an approved style sample — the user approved this style: natural, in-character English that keeps the jokes).

## Your assignment
{ASSIGNMENT}

## How to work
0. Keep any helper scripts or temp files in your OWN private working directory: /tmp/claude-0/-home-user-Kinotakewar/11c3f8ea-e8e8-5203-a602-82f36ce9f56e/scratchpad/job<N>/ (N = your job number). Other agents run in parallel and share the scratchpad.
1. Print units with:  python3 -I scripts/translation/tools.py batch <FILE> <START> <COUNT>
   Work in sub-batches of about 80-120 units within your assigned range (START..START+COUNT-1, unit indices, not line numbers). Each unit prints:
     <id> TAB <hash> TAB <kind(speaker)>
        JP: <Japanese source>   (may be "None" if no Japanese was found)
        EN: <current machine-translated English>
        GL: <glossary hits: Japanese=English names you MUST use>
   Units starting with "*" are already translated — skip them.
2. After each sub-batch, APPEND your lines to your output file (create it if missing; never overwrite or edit any other file). One line per unit, exactly:
     <id>\t<hash>\t<new English text>
   Copy id and hash exactly from the batch output. No tabs or newlines inside the text. Lines starting with # are comments.
3. Look up names/terms with: python3 -I scripts/translation/tools.py terms <japanese text>   and the full glossary in decompiled/translation/glossary.tsv (Japanese TAB English). Character, nation, place and skill names must follow the glossary / the game's existing English names (the English names in db files are reliable; the dialogue English is not). For context on a speaker id you can grep decompiled/script_utf8 (read-only).
4. When done with your whole range, run:  python3 -I scripts/translation/tools.py check '<your output file name(s) glob, e.g. e_ev_n.dat.01203.tsv>'   and fix every problem it reports in YOUR file(s).

## Translation rules (important)
- Translate from the Japanese; use the old English only as a hint. If the Japanese is clearly about something different from the English (the Japanese comes from a mod and a few lines differ), keep the English meaning and just rewrite it into good English. If JP is None, rewrite the English into good English.
- Skip (output nothing for) units that are not prose and need no change: ids, numbers, file names, or text that is already fine.
- Keep `$` line breaks (engine newline) in roughly the same places; keep each line under ~60 characters; at most the same number of lines as the Japanese (+1 if unavoidable).
- Keep `&var&` placeholders, `@` tokens, `――` dashes and markup exactly. In skill/help text keep the layout markup exactly (e.g. `$#―――――$#【Ability】----$・ Power : Str * 150%$・ Attribute : ...`) and only translate the words.
- Use `...` for `……`, normal English punctuation (! ? , .), straight quotes "...".
- NEVER add a `;` character (it terminates values in this engine). NEVER start a key value (name, help, ...) with a digit (the engine parses it as a number), and NEVER put a comma in name, name2, head, head2, head3, power_name or begin_text values (read as a list separator) - use " - " instead. NEVER add unbalanced ASCII parentheses (for the Japanese meme of an unclosed bracket like （笑 use the full-width （ instead). In choice(...), select(...) and exit(...) units never add commas or ASCII parentheses (use full-width （）) (commas separate arguments there) — use " - " instead.
- Sound effects / screams: render them as English onomatopoeia ("Gaaah!", "*murmur*").
- Names in `key:name` units of characters/units/places: if the existing English name is a proper transliteration that the rest of the game uses, keep it as is (skip the unit) — only fix it if it is clearly wrong, untranslated Japanese, or garbled.
- Character voice: keep each speaker consistent within your range (polite/rough/archaic etc. as in the Japanese).
- Do not run git, do not build or launch the game, do not edit any file other than your own output file(s).

When finished, reply with: units in range, lines written per output file, the check result, and any notable issues (misaligned units, terms you were unsure about and how you rendered them).
