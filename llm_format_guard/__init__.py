"""llm-format-guard: let an LLM add paragraph breaks and emphasis, and prove it changed nothing else.

check(original, formatted) strips the allowed markup from both texts and compares what is left.
Protected spans (code, your marker regexes) and protected blocks (tables, quotes, headings) must
survive verbatim and in order. On failure you get the first violation, not a vague "text changed".
"""
from __future__ import annotations

import os
import re
import tempfile
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional

__all__ = ["Rules", "Violation", "Result", "FormatError", "check", "verify", "apply",
           "format_with", "strip_fence", "PROMPT"]
__version__ = "0.1.0"

_SENT = ""  # private-use char that stands in for a masked protected span
_WS = re.compile(r"[ \t\r\n\f\v]+")  # ASCII whitespace only: NBSP, ZWSP etc. count as content
_BLANK = re.compile(r"\n(?:[ \t]*\n)+")
_FENCE = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n.*?^[ \t]*\1(?=[ \t]*$)", re.M | re.S)
_INLINE = re.compile(r"`[^`\n]+`")
_OUTER_FENCE = re.compile(r"^```[^\n]*\n(.*)\n```\s*$", re.S)

PROMPT = (
    "Improve the readability of the text below. You may do only three things: "
    "(1) split long paragraphs with a blank line, (2) wrap key phrases in **bold** or *italic*, "
    "(3) wrap at most a few key numbers in ==highlight==. "
    "Do not add, remove, reorder or rewrite any word, number, punctuation mark, link, table, quote or code. "
    "Output only the reformatted text, no commentary, no code fence.\n\n--- text ---\n"
)


@dataclass(frozen=True)
class Rules:
    emphasis: tuple = ("**", "__", "*", "_", "==")  # markup the LLM may add or remove (paired only)
    protect: tuple = ()                             # regexes of spans that must stay byte-identical
    line_prefixes: tuple = ("|", ">", "#")          # blocks starting like this keep content and order
    whitespace: str = "words"                       # "words": same word sequence; "ignore": drop all spaces (CJK)
    keep_code: bool = True                          # fenced and inline code are protected spans

    def __post_init__(self):
        if self.whitespace not in ("words", "ignore"):
            raise ValueError("whitespace must be 'words' or 'ignore'")


@dataclass(frozen=True)
class Violation:
    kind: str       # "span" | "text" | "block"
    message: str
    expected: str = ""
    got: str = ""

    def __str__(self):
        return self.message


@dataclass(frozen=True)
class Result:
    ok: bool
    violation: Optional[Violation] = None

    def __bool__(self):
        return self.ok


class FormatError(ValueError):
    def __init__(self, violation: Violation):
        super().__init__(str(violation))
        self.violation = violation


@lru_cache(maxsize=64)
def _re(p: str):
    return re.compile(p, re.M)


@lru_cache(maxsize=64)
def _emph_patterns(tokens: tuple):
    out = []
    for t in sorted(set(tokens), key=len, reverse=True):
        e = re.escape(t)
        g = ("(?<!\\w)", "(?!\\w)") if not t.strip("_") else ("", "")  # _ inside snake_case is not emphasis
        out.append(re.compile(rf"{g[0]}{e}(?=\S)((?:(?!\n[ \t]*\n).)+?)(?<=\S){e}{g[1]}", re.S))
    return out


def _strip_emphasis(s: str, tokens: tuple) -> str:
    for p in _emph_patterns(tokens):
        s = p.sub(r"\1", s)
    return s


def _mask(text: str, rules: Rules):
    """Replace protected spans by a sentinel; return (masked text, spans in order)."""
    spans = []

    def take(m):
        spans.append(m.group(0))
        return _SENT

    text = text.replace("\r\n", "\n")
    if rules.keep_code:
        text = _FENCE.sub(take, text)
    for p in rules.protect:
        text = _re(p).sub(take, text)
    if rules.keep_code:
        text = _INLINE.sub(take, text)
    return text, spans


def _show(s: str, n: int = 60) -> str:
    s = s.replace(_SENT, "<span>")
    return repr(s if len(s) <= n else s[:n] + "...")


def _align(exp, got):
    """First index where two sequences differ, plus whether it is a pure insertion/deletion."""
    n = min(len(exp), len(got))
    i = next((k for k in range(n) if exp[k] != got[k]), n)
    if i == len(exp) == len(got):
        return None
    if got[i + 1:] == exp[i:]:
        return i, "extra"
    if exp[i + 1:] == got[i:]:
        return i, "missing"
    return i, "changed"


def _char_note(a: str, b: str) -> str:
    j = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    ca = f"{a[j]!r} U+{ord(a[j]):04X}" if j < len(a) else "end of word"
    cb = f"{b[j]!r} U+{ord(b[j]):04X}" if j < len(b) else "end of word"
    return f"first differing character at offset {j}: expected {ca}, got {cb}"


def _cmp_spans(o, f):
    d = _align(o, f)
    if not d:
        return None
    i, how = d
    if how == "extra":
        msg = f"protected span #{i + 1} was inserted: {_show(f[i])}"
        return Violation("span", msg, "", f[i])
    if how == "missing":
        msg = f"protected span #{i + 1} was removed: {_show(o[i])}"
        return Violation("span", msg, o[i], "")
    msg = f"protected span #{i + 1} changed: expected {_show(o[i])}, got {_show(f[i])}"
    return Violation("span", msg, o[i], f[i])


def _cmp_text(o: str, f: str, rules: Rules):
    o, f = _strip_emphasis(o, rules.emphasis), _strip_emphasis(f, rules.emphasis)
    if rules.whitespace == "words":
        a, b, sep, ctx = [t for t in _WS.split(o) if t], [t for t in _WS.split(f) if t], " ", 4
    else:
        a, b, sep, ctx = _WS.sub("", o), _WS.sub("", f), "", 20
    d = _align(a, b)
    if not d:
        return None
    i, how = d
    before = sep.join(a[max(0, i - ctx):i]).replace(_SENT, "<span>")
    where = f" after ...{before!r}" if before else " at the start"
    e = sep.join(a[i:i + (1 if sep else 12)])
    g = sep.join(b[i:i + (1 if sep else 12)])
    if how == "extra":
        msg, e = f"text was inserted{where}: {_show(g)}", ""
    elif how == "missing":
        msg, g = f"text was removed{where}: {_show(e)}", ""
    else:
        msg = f"text changed{where}: expected {_show(e)}, got {_show(g)}"
        if sep and e and g:
            msg += f" ({_char_note(e, g)})"
    if any(t in g for t in rules.emphasis if t.strip("_")):
        msg += " [stray or unpaired emphasis marker?]"
    return Violation("text", msg, e, g)


def _blocks(masked: str, rules: Rules):
    out = []
    for para in _BLANK.split(masked.strip("\n")):
        lines = [_WS.sub(" ", ln).strip() for ln in para.split("\n")]
        if any(ln.startswith(rules.line_prefixes) for ln in lines):
            out.append("\n".join(_strip_emphasis(ln, rules.emphasis) for ln in lines))
    return out


def _cmp_blocks(o: str, f: str, rules: Rules):
    if not rules.line_prefixes:
        return None
    a, b = _blocks(o, rules), _blocks(f, rules)
    d = _align(a, b)
    if not d:
        return None
    i, how = d
    if how == "extra":
        return Violation("block", f"protected block #{i + 1} was inserted: {_show(b[i])}", "", b[i])
    if how == "missing":
        return Violation("block", f"protected block #{i + 1} was removed: {_show(a[i])}", a[i], "")
    return Violation("block", f"protected block #{i + 1} changed (edited, split, or a blank line next to it "
                     f"was added/removed): expected {_show(a[i])}, got {_show(b[i])}", a[i], b[i])


def check(original: str, formatted: str, rules: Rules = Rules()) -> Result:
    """Prove that `formatted` equals `original` plus allowed formatting; else return the first violation."""
    if _SENT in original or _SENT in formatted:
        raise ValueError("text contains U+E000, which is reserved as an internal marker")
    om, os_ = _mask(original, rules)
    fm, fs = _mask(formatted, rules)
    v = _cmp_spans(os_, fs) or _cmp_text(om, fm, rules) or _cmp_blocks(om, fm, rules)
    return Result(v is None, v)


def verify(original: str, formatted: str, rules: Rules = Rules()) -> None:
    r = check(original, formatted, rules)
    if not r:
        raise FormatError(r.violation)


def apply(path, formatted: str, rules: Rules = Rules(), backup_dir=None) -> Path:
    """Re-check `formatted` against the file's current content, back the file up, then replace it. Returns the backup path."""
    p = Path(path)
    raw = p.read_bytes()
    verify(raw.decode("utf-8"), formatted, rules)
    bdir = Path(backup_dir) if backup_dir else p.parent
    bdir.mkdir(parents=True, exist_ok=True)
    bak = bdir / f"{p.name}.{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10**6:06d}.bak"
    bak.write_bytes(raw)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=p.name + ".", suffix=".tmp")
    with os.fdopen(fd, "wb") as fh:
        fh.write(formatted.encode("utf-8"))
    os.replace(tmp, p)  # atomic: the file is either the old or the new text
    return bak


def strip_fence(out: str) -> str:
    """Models often wrap the answer in a code fence; remove one outer fence."""
    out = out.strip()
    m = _OUTER_FENCE.match(out)
    return (m.group(1) if m else out).strip()


def format_with(llm: Callable[[str], str], text: str, rules: Rules = Rules(), retries: int = 1,
                prompt: str = PROMPT) -> str:
    """Call any `llm(prompt) -> str`, return its output only if it passes the proof; retry, then raise FormatError."""
    last = None
    for _ in range(retries + 1):
        out = strip_fence(llm(prompt + text))
        r = check(text, out, rules)
        if r:
            return out
        last = r.violation
    raise FormatError(last)
