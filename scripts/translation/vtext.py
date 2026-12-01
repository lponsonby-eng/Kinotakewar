"""Shared helpers: locate player-visible text inside Vahren script lines.

A "unit" is one text slot on one line of an (English, UTF-8) script:
  talk(speaker, TEXT) / msg(TEXT) / dialog(TEXT) / select(var, TEXT) / choice(T1, T2, ...)
  key = TEXT   (name, help, dead, join, ...)
  TEXT         (continuation line of a multi-line help/text value)
Unit ids are "<file relative to script dir>:<1-based line>:<slot>".
"""
import hashlib
import re

JP = re.compile(r'[぀-ゟ゠-ヺー-ヿ一-鿿！-～]')
KANA_KANJI = re.compile(r'[\u3040-\u309f\u30a0-\u30fa\u30fc-\u30ff\u4e00-\u9fff]')
JP_PUNCT = re.compile(r'[、。！？：；（）「」『』～…―　，．０-９Ａ-Ｚａ-ｚ]')

TEXT_CALLS = {"talk": [1], "msg": [0], "dialog": [0], "select": [1], "choice": None,
              "choiceTitle": [0], "exit": [0], "addv": [1], "setv": [1], "chat": [1]}
# calls where every comma separates arguments, so text must not gain ASCII commas
MULTI_ARG_CALLS = {"choice", "exit"}
NON_TEXT_KEYS = {"image", "face", "icon", "fkey", "bcg", "flag", "map", "sound", "race",
                 "class", "skill", "member", "staff", "home", "friend", "next", "consti",
                 "learn", "merce", "diplo", "league", "spot", "power", "roam", "world",
                 "fight", "master", "voice_type", "func", "attr", "str", "movetype",
                 "yorozu", "monster", "change", "loyal", "politics", "picture"}
DISPLAY_KEYS = {"name", "name2", "help", "msg", "dead", "join", "power_name", "head", "head2",
                "head3", "text", "retreat", "offset", "begin_text", "camp", "race_label",
                "title_name", "diff", "lawsuit", "p_order", "p_orderk"}

# block header "kind id [: parent] [{]" - only for real block kinds, so that a two-word
# continuation line of a description ("large flatland.$") is not mistaken for one
BLOCK_KINDS = ("skill|unit|event|class|story|field|spot|object|power|skillset|movetype|race|"
               "scenario|world|fight|context|sound|detail|attribute|dungeon|voice|workspace")
HEAD = re.compile(r"^\s*(" + BLOCK_KINDS + r")\s+([^\s{:]+)\s*(?::\s*[^\s{]+)?\s*\{?\s*$")
KEY = re.compile(r"^(\s*)([A-Za-z_][A-Za-z0-9_]*)((?:@\w+)?)(\s*=\s*)(.*?)(\s*)$")
CALL = re.compile(r"^(\s*)([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)(\s*)$")


def read_script(p):
    raw = p.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        t = raw.decode("utf-16")
    else:
        try:
            t = raw.decode("utf-8")
        except UnicodeDecodeError:
            t = raw.decode("cp932", "replace")
    return t.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def short_hash(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def _arg_spans(s, start, maxsplit):
    """Spans of top-level comma-separated args of s[start:], at most maxsplit splits."""
    spans, depth, a = [], 0, start
    for i in range(start, len(s)):
        ch = s[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0 and len(spans) < maxsplit:
            spans.append((a, i)); a = i + 1
    spans.append((a, len(s)))
    return spans


def _strip_span(s, a, b):
    while a < b and s[a] in " \t":
        a += 1
    while b > a and s[b - 1] in " \t":
        b -= 1
    return a, b


def units_of_line(line):
    """Return (skeleton, [(kind, speaker, text, (start, end))]) for one script line."""
    code = line.split("//")[0] if not line.lstrip().startswith("//") else ""
    if not code.strip():
        return ("", [])
    m = CALL.match(code)
    if not m:
        # first line of a text call that continues on later lines: talk(spk, text...$
        m2 = re.match(r"^(\s*)(talk|msg|dialog|select|chat|choiceTitle)\s*\((.*?)(\s*)$", code)
        if m2 and m2.group(3):
            m = m2
    if m and m.group(2) in TEXT_CALLS:
        name = m.group(2)
        a0, a1 = m.start(3), m.end(3)
        inner = line[:a1]
        if name in ("talk", "select", "addv", "setv", "chat"):
            spans = _arg_spans(inner, a0, 1)        # (first arg, rest-is-text)
        elif name in ("msg", "dialog", "choiceTitle"):
            spans = _arg_spans(inner, a0, 0)        # one text argument, commas included
        else:
            spans = _arg_spans(inner, a0, 64)
        slots = TEXT_CALLS[name] or list(range(len(spans)))
        spk = line[spans[0][0]:spans[0][1]].strip() if name in ("talk", "chat") else ""
        out = []
        for i in slots:
            if i < len(spans):
                a, b = _strip_span(line, *spans[i])
                out.append((name, spk, line[a:b], (a, b)))
        return (f"{name}({spk})", out)
    m = KEY.match(code)
    if m:
        key = m.group(2)
        if key in NON_TEXT_KEYS:
            return (re.sub(r"\s+", "", code), [])
        return (f"{key}{m.group(3)}=", [(f"key:{key}", "", m.group(5), (m.start(5), m.end(5)))])
    if HEAD.match(code) or code.strip() in ("{", "}") or re.match(r"^\s*[A-Za-z_][A-Za-z0-9_]*\s*\(", code) \
            or re.match(r"^\s*\}?\s*(if|else|while)\b", code) or code.strip().startswith(("}", "{")):
        return (re.sub(r"\s+", "", code), [])
    a, b = _strip_span(line, 0, len(code))
    return ("§", [("bare", "", line[a:b], (a, b))])


def blocks(lines):
    """Block id ('kind id') of each line; '__top__' outside blocks."""
    out, cur, depth, pending = [], "__top__", 0, None
    for l in lines:
        s = l.split("//")[0]
        m = HEAD.match(s) if depth == 0 else None
        if m and m.group(1) not in ("if", "else", "while"):
            pending = f"{m.group(1)} {m.group(2)}"
            if "{" in s:
                cur, pending = pending, None
        elif pending and s.strip() == "{":
            cur, pending = pending, None
        out.append(cur)
        depth += s.count("{") - s.count("}")
        if depth <= 0:
            depth = 0
            if "}" in s:
                cur = "__top__"
    return out


# ---------------------------------------------------------------- punctuation pass
_LOWER_AFTER_COMMA = {"It", "The", "This", "That", "These", "Those", "We", "You", "He", "She",
                      "They", "There", "What", "A", "An", "In", "On", "At", "For", "To", "And",
                      "But", "So", "Is", "Are", "Was", "Were", "If", "When", "Because",
                      "Although", "Even", "Once", "Especially", "Then", "Also", "Our", "Your",
                      "Their", "His", "Her", "Its", "My", "Me", "Us", "Him", "Them", "Be",
                      "As", "Of", "With", "By", "From", "Or", "Not", "No", "All", "Now",
                      "Still", "However", "Here", "While", "Since", "Until", "After", "Before",
                      "Do", "Does", "Did", "Please", "Originally", "Well", "Yes", "Just", "Only"}
_FW_ALNUM = {chr(c): chr(c - 0xFEE0) for c in list(range(0xFF10, 0xFF1A)) +
             list(range(0xFF21, 0xFF3B)) + list(range(0xFF41, 0xFF5B))}


def normalize(text, kind="talk"):
    """Convert Japanese punctuation left by the machine translation into English punctuation.
    Leaves `$` (engine line break), `&var&` and decorative rules like ―――― alone."""
    if not JP_PUNCT.search(text) and "  " not in text:
        return text
    if KANA_KANJI.search(text):          # still untranslated: leave for the translator
        return text
    t = text
    t = t.replace("?？", "？").replace("!！", "！").replace("?。", "？").replace("!。", "！")
    comma = ", " if kind not in MULTI_ARG_CALLS else " - "
    t = t.translate(str.maketrans(_FW_ALNUM))
    t = t.replace("．", ".").replace("，", comma).replace("　", " ")
    t = t.replace("、", comma)
    t = re.sub(r"[.!?]?。", lambda m: (m.group(0)[0] if m.group(0)[0] in ".!?" else ".") + " ", t)
    t = t.replace("！", "!").replace("？", "?").replace("：", ": ").replace("；", comma)   # ASCII ';' would end a multi-line value
    t = t.replace("～", "~").replace("「", '"').replace("」", '"').replace("『", '"').replace("』", '"')
    t = re.sub(r"…+", lambda m: "..." if len(m.group(0)) <= 2 else "......", t)
    # spacing: none before , . ! ? ; one after (unless followed by $, quote, ) or end)
    t = re.sub(r" +([,!?])", r"\1", t)
    t = re.sub(r" +\.(?!\.)", ".", t)
    t = re.sub(r"([,:]) {2,}", r"\1 ", t)
    t = re.sub(r" *\$ *", "$", t)
    t = re.sub(r" {2,}", " ", t)
    t = re.sub(r"\.\.\.\. ", "... ", t)
    # MT capitalises the word after a Japanese comma: "about, It is" -> "about, it is"
    t = re.sub(r"(, )([A-Z][a-z]*)\b", lambda m: m.group(1) + (m.group(2).lower() if m.group(2) in _LOWER_AFTER_COMMA else m.group(2)), t)
    return t.strip()
