"""Synthetic test corpus: legit formatting variants (must pass) and text mutations (must be rejected).

Documents are generated from templates in four languages (en, de, ko, zh), so nothing here is
copied from a real text. Every case is (doc_id, lang, category, expect_ok, original, formatted).
"""
from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass

LANGS = {
    "en": dict(sp=True, nouns=["sodium", "protein", "fiber", "vitamin", "sample", "battery"],
               adjs=["fresh", "light", "stable", "clear", "dense"], units=["g", "mg", "kcal"],
               cities=["Oslo", "Lima", "Kyoto", "Porto"], hdr="| Item | Value | Unit |", q="> ",
               T=["The {adj} {noun} measured {n} {unit} in {city}, up {p} percent from last year.",
                  "We compared {m} samples of {noun} and kept the {adj} one at {n} {unit}.",
                  "Results for the {noun} varied between {n} and {m} {unit}, with a median of {p}.",
                  "Before the test, run `check_{n}()` and note the {adj} {noun} reading.",
                  "In {city}, the {adj} {noun} dropped by {p} percent after {m} weeks."],
               extra=["really", "clearly"]),
    "de": dict(sp=True, nouns=["Käse", "Brötchen", "Straße", "Übung", "Messung", "Größe"],
               adjs=["kräftig", "süß", "größer", "ruhig"], units=["g", "mg", "kcal"],
               cities=["München", "Köln", "Zürich", "Bremen"], hdr="| Posten | Wert | Einheit |", q="> ",
               T=["Der {adj}e Wert für {noun} lag in {city} bei {n} {unit}, also {p} Prozent mehr als im Vorjahr.",
                  "Wir verglichen {m} Proben von {noun} und behielten die {adj}e mit {n} {unit}.",
                  "Die Ergebnisse für {noun} schwankten zwischen {n} und {m} {unit}, der Median war {p}.",
                  "Vor dem Test bitte `check_{n}()` ausführen und den {adj}en {noun} notieren.",
                  "In {city} sank {noun} nach {m} Wochen um {p} Prozent."],
               extra=["wirklich", "deutlich"]),
    "ko": dict(sp=True, nouns=["나트륨", "비타민", "단백질", "식이섬유", "수분"],
               adjs=["신선한", "가벼운", "안정적인", "또렷한"], units=["g", "mg", "kcal"],
               cities=["서울", "부산", "제주", "광주"], hdr="| 항목 | 값 | 단위 |", q="> ",
               T=["{city}에서 잰 {adj} {noun}은 {n}{unit}이고 작년보다 {p}퍼센트 늘었어요.",
                  "{m}개의 {noun} 표본을 비교해 {adj} 쪽을 골랐어요, 수치는 {n}{unit}이었어요.",
                  "{noun} 결과는 {n}에서 {m}{unit} 사이였고 중앙값은 {p}였어요.",
                  "시험 전에 `check_{n}()`을 실행하고 {adj} {noun} 값을 적어 두세요.",
                  "{city}의 {noun}은 {m}주 뒤 {p}퍼센트 줄었어요."],
               extra=["정말", "분명히"]),
    "zh": dict(sp=False, nouns=["钠", "维生素", "蛋白质", "膳食纤维", "水分"],
               adjs=["新鲜", "轻便", "稳定", "清晰"], units=["克", "毫克", "千卡"],
               cities=["北京", "上海", "广州", "成都"], hdr="| 项目 | 数值 | 单位 |", q="> ",
               T=["{city}测得的{noun}为{n}{unit}，比去年增加了{p}%。",
                  "我们比较了{m}个{noun}样本，选出了{adj}的一个，数值为{n}{unit}。",
                  "{noun}的结果在{n}到{m}{unit}之间，中位数是{p}。",
                  "测试前请运行`check_{n}()`并记录{adj}的{noun}读数。",
                  "{city}的{noun}在{m}周后下降了{p}%。"],
               extra=["非常", "明显"]),
}
CODE = "```python\nx = a**b\nn = {n}\n\nprint(x, n)\n```"
PLAIN = re.compile(r"(?<![\w*=`_])[^\W\d_]{2,}(?![\w*=`_])")
MARKS = ("**", "*", "==")


@dataclass
class Seg:
    kind: str            # prose | table | quote | code | marker
    orig: str
    clean: str           # orig without pre-existing markup
    sents: list | None = None
    fmt: str = ""


def _sentence(L, rng, code=True):
    t = rng.choice(L["T"] if code else [x for x in L["T"] if "`" not in x])
    return t.format(adj=rng.choice(L["adjs"]), noun=rng.choice(L["nouns"]), unit=rng.choice(L["units"]),
                    city=rng.choice(L["cities"]), n=rng.randint(10, 999), m=rng.randint(2, 99), p=rng.randint(2, 60))


def _join(L, sents, sep=None):
    return (" " if L["sp"] else "").join(sents) if sep is None else sep.join(sents)


def _wrap(L, sent, rng, tok=None):
    """Wrap a random span of one sentence in an emphasis token."""
    tok = tok or rng.choice(MARKS)
    if L["sp"]:
        w = sent.split(" ")
        i = rng.randrange(len(w))
        j = min(len(w), i + rng.randint(1, 3))
        if any("`" in x for x in w[i:j]):
            return sent
        w[i] = tok + w[i]
        w[j - 1] += tok
        return " ".join(w)
    i = rng.randrange(0, max(1, len(sent) - 4))
    j = i + rng.randint(2, 4)
    if "`" in sent[i:j] or sent[:i].count("`") % 2:  # never wrap inside or across a code span
        return sent
    return sent[:i] + tok + sent[i:j] + tok + sent[j:]


def _nest(L, sent, rng):
    if L["sp"]:
        w = sent.split(" ")
        if len(w) < 4 or any("`" in x for x in w[:5]):
            return sent
        w[0] = "**" + w[0]
        w[1] = "*" + w[1] + "*"
        w[2] += "**"
        return " ".join(w)
    return "**" + sent[:2] + "*" + sent[2:4] + "*" + sent[4:6] + "**" + sent[6:]


def _prose(L, sents, rng, breaks, emph, nest=False):
    out = []
    for s in sents:
        if nest:
            s = _nest(L, s, rng)
        elif emph and rng.random() < 0.7:
            s = _wrap(L, s, rng)
        out.append(s)
    seps = ["\n\n" if breaks and rng.random() < 0.6 else (" " if L["sp"] else "") for _ in out[1:]]
    return out[0] + "".join(sp + s for sp, s in zip(seps, out[1:]))


def _ws_only(L, sents, rng):
    """Whitespace-only rewrite: re-wrap, double spaces, tabs, trailing blanks, extra blank lines."""
    text = _join(L, sents)
    if L["sp"]:
        text = re.sub(r" ", lambda m: rng.choice([" ", " ", "  ", "\n", "\t", " \n"]), text)
    text = re.sub(r"([.。])", lambda m: m.group(1) + rng.choice(["", "\n\n", "\n\n\n", "  \n\n"]), text)
    return text + rng.choice(["", " ", "\n", "  \n"])


def make_doc(lang, seed):
    L, rng = LANGS[lang], random.Random(f"{lang}-{seed}")
    segs = []
    for _ in range(rng.randint(3, 5)):
        sents = [_sentence(L, rng) for _ in range(rng.randint(2, 4))]
        orig = _join(L, sents)
        if rng.random() < 0.3:  # the original already carries markup somewhere
            orig = _join(L, [_wrap(L, sents[0], rng, "**")] + sents[1:])
        segs.append(Seg("prose", orig, _join(L, sents), sents))
    n = rng.randint(10, 99)
    rows = [f"| {rng.choice(L['nouns'])}{i} | {rng.randint(1, 500)} | {rng.choice(L['units'])} |" for i in range(3)]
    table = "\n".join([L["hdr"], "|---|---|---|"] + rows)
    quote = L["q"] + _sentence(L, rng, code=False)
    marks = [f"[IMAGE: fig_{n}.png · photo]", f"[LINK: ref · https://example.org/{n}/a.b]"]
    extras = [Seg("table", table, table), Seg("quote", quote, quote), Seg("code", CODE.format(n=n), CODE.format(n=n)),
              Seg("marker", marks[0], marks[0]), Seg("marker", marks[1], marks[1])]
    for e in extras:  # keep the prose/marker/table order stable but spread out
        segs.insert(rng.randint(1, len(segs)), e)
    # first marker must come before the second one
    mi = [i for i, s in enumerate(segs) if s.kind == "marker"]
    if segs[mi[0]].orig != marks[0]:
        segs[mi[0]], segs[mi[1]] = segs[mi[1]], segs[mi[0]]
    return L, rng, segs


def _doc_text(segs, key, sep="\n\n"):
    return sep.join(getattr(s, key) for s in segs)


def _typical(L, rng, segs):
    for s in segs:
        s.fmt = _prose(L, s.sents, rng, True, True) if s.kind == "prose" else s.orig


# ---------- legit variants ----------
def legit_cases(lang, seed):
    L, rng, segs = make_doc(lang, seed)
    orig = _doc_text(segs, "orig")
    out = [("identity", orig)]

    def variant(name, fn, sep="\n\n"):
        for s in segs:
            s.fmt = fn(s) if s.kind == "prose" else s.orig
        out.append((name, _doc_text(segs, "fmt", sep)))

    variant("paragraph_breaks", lambda s: _prose(L, s.sents, rng, True, False))
    variant("emphasis", lambda s: _prose(L, s.sents, rng, False, True))
    variant("breaks_and_emphasis", lambda s: _prose(L, s.sents, rng, True, True))
    variant("nested_emphasis", lambda s: _prose(L, s.sents, rng, True, True, nest=True))
    variant("whitespace_only", lambda s: _ws_only(L, s.sents, rng), sep=rng.choice(["\n\n\n", "\n\n", "  \n\n"]))
    out.append(("crlf_line_endings", _doc_text(segs, "fmt").replace("\n", "\r\n")))
    variant("breaks_and_emphasis", lambda s: _prose(L, s.sents, rng, True, True))
    for s in segs:  # emphasis inside table cells and quote lines, bold around a marker
        if s.kind == "table":
            r = s.orig.split("\n")
            r[2] = r[2].replace("| ", "| **", 1).replace(" |", "** |", 1)
            s.fmt = "\n".join(r)
        elif s.kind == "quote":
            s.fmt = s.orig[:2] + _wrap(L, s.orig[2:], rng, "**")
        elif s.kind == "marker":
            s.fmt = "**" + s.orig + "**"
    out.append(("emphasis_in_table_quote_marker", _doc_text(segs, "fmt")))
    typical = dict(out)["breaks_and_emphasis"]
    out.append(("fenced_llm_output", "```markdown\n" + typical + "\n```"))
    return orig, out


# ---------- mutations ----------
def _words(fmt, segs_kind="prose"):
    return list(PLAIN.finditer(fmt))


def _pairs(fmt):
    ms = _words(fmt)
    return [(a, b) for a, b in zip(ms, ms[1:]) if fmt[a.end():b.start()] == " " and a.group() != b.group()]


def _swap_chars(s, i, j):
    return s[:i] + s[j] + s[i + 1:j] + s[i] + s[j + 1:] if i < j else s


def m_drop_word(L, rng, fmt):
    ms = [m for m in _words(fmt) if len(m.group()) >= (2 if L["sp"] else 5)]
    if not ms:
        return None
    m = rng.choice(ms)
    if not L["sp"]:
        return fmt[:m.start() + 1] + fmt[m.start() + 3:]
    e = m.end() + 1 if fmt[m.end():m.end() + 1] == " " else m.end()
    return fmt[:m.start()] + fmt[e:]


def m_change_number(L, rng, fmt):
    ds = [i for i, c in enumerate(fmt) if c.isdigit() and c.isascii()]
    if not ds:
        return None
    i = rng.choice(ds)
    return fmt[:i] + str((int(fmt[i]) + rng.randint(1, 9)) % 10) + fmt[i + 1:]


def m_swap_words(L, rng, fmt):
    if L["sp"]:
        ps = _pairs(fmt)
        if not ps:
            return None
        a, b = rng.choice(ps)
        return fmt[:a.start()] + b.group() + " " + a.group() + fmt[b.end():]
    ms = [m for m in _words(fmt) if len(m.group()) >= 5]
    if not ms:
        return None
    m = rng.choice(ms)
    i = m.start() + 1
    return None if fmt[i] == fmt[i + 1] else _swap_chars(fmt, i, i + 1)


def m_lookalike(L, rng, fmt):
    cyr = {"a": "а", "c": "с", "e": "е", "o": "о", "p": "р", "x": "х", "y": "у"}
    cand = []
    for i, c in enumerate(fmt):
        if c.isdigit() and c.isascii():
            cand.append((i, chr(ord(c) + 0xFEE0)))
        elif c in cyr:
            cand.append((i, cyr[c]))
        elif c == ",":
            cand.append((i, "，"))
        elif c == ".":
            cand.append((i, "․"))
        elif c == "%":
            cand.append((i, "％"))
    if not cand:
        return None
    i, r = rng.choice(cand)
    return fmt[:i] + r + fmt[i + 1:]


def m_zero_width(L, rng, fmt):
    ms = _words(fmt)
    if not ms:
        return None
    m = rng.choice(ms)
    return fmt[:m.start() + 1] + "​" + fmt[m.start() + 1:]


def m_nbsp(L, rng, fmt):
    idx = [i for i in range(1, len(fmt) - 1) if fmt[i] == " " and fmt[i - 1].isalnum() and fmt[i + 1].isalnum()]
    if not idx:
        return None
    i = rng.choice(idx)
    return fmt[:i] + " " + fmt[i + 1:]


def m_punct_drop(L, rng, fmt):
    idx = [i for i, c in enumerate(fmt) if c in ",.，。%"]
    if not idx:
        return None
    i = rng.choice(idx)
    return fmt[:i] + fmt[i + 1:]


def m_case(L, rng, fmt):
    ms = [m for m in _words(fmt) if m.group()[0].islower() and m.group()[0].isascii() or m.group()[0] in "äöü"]
    if not ms or not L["sp"] or L is LANGS["ko"]:
        return None
    m = rng.choice(ms)
    return fmt[:m.start()] + m.group()[0].upper() + fmt[m.start() + 1:]


def m_dup_word(L, rng, fmt):
    ms = _words(fmt)
    if not ms:
        return None
    m = rng.choice(ms)
    return fmt[:m.end()] + (" " if L["sp"] else "") + m.group() + fmt[m.end():]


def m_insert_word(L, rng, fmt):
    ms = _words(fmt)
    if not ms:
        return None
    m = rng.choice(ms)
    w = rng.choice(L["extra"])
    return fmt[:m.start()] + w + (" " if L["sp"] else "") + fmt[m.start():]


def m_split_word(L, rng, fmt):
    ms = [m for m in _words(fmt) if len(m.group()) >= 4]
    if not L["sp"] or not ms:
        return None
    m = rng.choice(ms)
    k = m.start() + len(m.group()) // 2
    return fmt[:k] + " " + fmt[k:]


def m_join_words(L, rng, fmt):
    ps = _pairs(fmt) if L["sp"] else []
    if not ps:
        return None
    a, b = rng.choice(ps)
    return fmt[:a.end()] + fmt[b.start():]


def m_stray_marker(L, rng, fmt):
    ms = _words(fmt)
    if not ms:
        return None
    m = rng.choice(ms)
    return fmt[:m.start()] + "**" + fmt[m.start():]


def m_nfd(L, rng, fmt):
    d = unicodedata.normalize("NFD", fmt)
    return d if d != fmt else None


PROSE_MUTS = {
    "drop_word": m_drop_word, "change_number": m_change_number, "swap_adjacent_words": m_swap_words,
    "lookalike_char": m_lookalike, "zero_width_space": m_zero_width, "nbsp_instead_of_space": m_nbsp,
    "punctuation_dropped": m_punct_drop, "case_changed": m_case, "duplicated_word": m_dup_word,
    "inserted_word": m_insert_word, "word_split": m_split_word, "words_joined": m_join_words,
    "stray_emphasis_marker": m_stray_marker, "unicode_nfd": m_nfd,
}


def mutant_cases(lang, seed):
    L, rng, segs = make_doc(lang, seed)
    orig = _doc_text(segs, "orig")
    _typical(L, rng, segs)
    base = [s.fmt for s in segs]
    by = lambda k: [i for i, s in enumerate(segs) if s.kind == k]
    out = []

    def put(name, idx, new):
        if new is None or new == base[idx]:
            return
        f = list(base)
        f[idx] = new
        out.append((name, "\n\n".join(f)))

    for name, fn in PROSE_MUTS.items():
        order = by("prose")
        rng.shuffle(order)
        for i in order:  # first prose segment where the mutation applies
            new = fn(L, rng, base[i])
            if new is not None and new != base[i]:
                put(name, i, new)
                break
    # sentence-level
    for i in by("prose"):
        s = segs[i]
        if len(s.sents) >= 2 and s.sents[0] != s.sents[1]:
            k = rng.randrange(len(s.sents) - 1)
            sw = list(s.sents)
            sw[k], sw[k + 1] = sw[k + 1], sw[k]
            put("swap_sentences", i, _prose(L, sw, rng, True, True))
            put("last_sentence_dropped", i, _prose(L, s.sents[:-1], rng, True, True))
            break
    for i in by("prose"):  # inline code edit (needs a sentence with a code span)
        if "`check_" in base[i]:
            put("inline_code_edited", i, re.sub(r"`check_(\d+)", lambda m: f"`check_{int(m.group(1)) + 1}", base[i], 1))
            break
    mk = by("marker")
    put("marker_removed", mk[0], "")
    put("marker_edited", mk[1], base[mk[1]].replace("a.b", "a.c").replace("example", "exampel"))
    if len(mk) == 2:  # swap marker order
        f = list(base)
        f[mk[0]], f[mk[1]] = f[mk[1]], f[mk[0]]
        out.append(("markers_reordered", "\n\n".join(f)))
    t = by("table")[0]
    rows = base[t].split("\n")
    put("table_cell_changed", t, "\n".join(rows[:2] + [re.sub(r"\d", lambda m: str((int(m.group()) + 1) % 10), rows[2], 1)] + rows[3:]))
    put("table_rows_swapped", t, "\n".join(rows[:2] + [rows[3], rows[2]] + rows[4:]))
    f = list(base)
    f[t] = base[t] + "\n" + f[t + 1] if t + 1 < len(f) else base[t]
    if t + 1 < len(f):
        f[t + 1] = None
        out.append(("blank_after_table_removed", "\n\n".join(x for x in f if x is not None)))
    q = by("quote")[0]
    dropped = m_drop_word(L, rng, base[q][2:])
    put("quote_edited", q, dropped and base[q][:2] + dropped)
    c = by("code")[0]
    put("code_edited", c, base[c].replace("a**b", "a*b"))
    put("code_blank_line_removed", c, base[c].replace("\n\nprint", "\nprint"))
    return orig, out


def build_corpus(docs_per_lang=14):
    cases = []
    for lang in LANGS:
        for seed in range(docs_per_lang):
            orig, legit = legit_cases(lang, seed)
            for cat, f in legit:
                cases.append(dict(doc=f"{lang}-{seed}", lang=lang, category=cat, expect_ok=True, original=orig, formatted=f))
            orig, muts = mutant_cases(lang, seed)
            for cat, f in muts:
                cases.append(dict(doc=f"{lang}-{seed}", lang=lang, category=cat, expect_ok=False, original=orig, formatted=f))
    return cases
