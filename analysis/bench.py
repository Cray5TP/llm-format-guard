"""Measure detection rate, false-reject rate and speed on the synthetic corpus.

    python analysis/bench.py            # writes analysis/results.json and prints a summary
"""
from __future__ import annotations

import json
import platform
import re
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from corpus import LANGS, build_corpus, make_doc, _prose  # noqa: E402
from llm_format_guard import Rules, check, strip_fence  # noqa: E402

_NAIVE = re.compile(r"\*|=|\s")


def naive_ok(original: str, formatted: str) -> bool:
    """Baseline: delete * and = and every whitespace character, then compare. Whitespace-blind, no span checks."""
    return _NAIVE.sub("", original) == _NAIVE.sub("", formatted)


def rules_for(lang):
    return Rules(protect=(r"\[(?:IMAGE|LINK):[^\]]*\]",), whitespace="words" if LANGS[lang]["sp"] else "ignore")


def run_case(c, fn):
    f = strip_fence(c["formatted"]) if c["category"] == "fenced_llm_output" else c["formatted"]
    return fn(c, f)


def guard_ok(c, f):
    return bool(check(c["original"], f, rules_for(c["lang"])))


def naive_fn(c, f):
    return naive_ok(c["original"], f)


def summarize(cases, fn):
    cat = defaultdict(lambda: [0, 0])  # category -> [flagged-correctly, total]
    lang = defaultdict(lambda: [0, 0])
    wrong = []
    for c in cases:
        ok = run_case(c, fn)
        right = ok == c["expect_ok"]
        for d, k in ((cat, (c["expect_ok"], c["category"])), (lang, (c["expect_ok"], c["lang"]))):
            d[k][0] += right
            d[k][1] += 1
        if not right:
            wrong.append({k: c[k] for k in ("doc", "category", "expect_ok")})
    legit = [c for c in cases if c["expect_ok"]]
    muts = [c for c in cases if not c["expect_ok"]]
    fr = sum(1 for c in legit if not run_case(c, fn))
    det = sum(1 for c in muts if not run_case(c, fn))
    return {
        "legit_cases": len(legit), "false_rejects": fr, "false_reject_rate": fr / len(legit),
        "mutated_cases": len(muts), "detected": det, "detection_rate": det / len(muts),
        "per_category": {f"{'legit' if k[0] else 'mutant'}:{k[1]}": {"right": v[0], "total": v[1]} for k, v in sorted(cat.items())},
        "per_language": {f"{'legit' if k[0] else 'mutant'}:{k[1]}": {"right": v[0], "total": v[1]} for k, v in sorted(lang.items())},
        "wrong": wrong,
    }


def long_doc(lang, target):
    """Formatted/original pair of about `target` characters made from generated paragraphs."""
    import random
    L, rng = LANGS[lang], random.Random(7)
    o, f = [], []
    while sum(map(len, o)) < target:
        _, _, segs = make_doc(lang, rng.randrange(10**6))
        for s in segs:
            if s.kind == "prose":
                o.append(s.clean)
                f.append(_prose(L, s.sents, rng, True, True))
            else:
                o.append(s.orig)
                f.append(s.orig)
    return "\n\n".join(o), "\n\n".join(f)


def timing(lang, size, reps):
    o, f = long_doc(lang, size)
    r = rules_for(lang)
    ts = []
    for _ in range(reps):
        t = time.perf_counter()
        ok = check(o, f, r)
        ts.append(time.perf_counter() - t)
    assert ok, ok.violation
    med = statistics.median(ts)
    return {"chars": len(o), "median_ms": med * 1e3, "ms_per_10k_chars": med * 1e3 / len(o) * 1e4}


# Changes the guard accepts on purpose or cannot see; reported next to the rates, not hidden in them.
BLIND_SPOTS = [
    ("ignore mode (CJK): spaces moved", "AB CD EF", "ABC D EF", Rules(whitespace="ignore")),
    ("literal ==a== pair in the original deleted", "x==y and z==w", "xy and zw", Rules()),
    ("existing **bold** removed (allowed by design)", "a **b** c", "a b c", Rules()),
    ("bullet list reflowed into one line (list items are not protected)", "- one\n- two", "- one - two", Rules()),
]


def blind_spots():
    return [{"case": n, "accepted": bool(check(o, f, r))} for n, o, f, r in BLIND_SPOTS]


def main():
    cases = build_corpus()
    guard = summarize(cases, guard_ok)
    naive = summarize(cases, naive_fn)
    speed = {f"{lang}_{size}": timing(lang, size, 30 if size > 20000 else 100)
             for lang in ("en", "ko") for size in (10_000, 100_000)}
    out = {
        "date": time.strftime("%Y-%m-%d"), "python": platform.python_version(), "platform": platform.platform(),
        "processor": platform.processor(), "corpus": {"cases": len(cases), "languages": list(LANGS), "docs_per_language": 14},
        "guard": guard, "naive_baseline": naive, "speed": speed, "blind_spots": blind_spots(),
    }
    (HERE / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for name, r in (("guard", guard), ("naive baseline", naive)):
        print(f"{name}: detection {r['detected']}/{r['mutated_cases']} = {r['detection_rate']:.1%}; "
              f"false rejects {r['false_rejects']}/{r['legit_cases']} = {r['false_reject_rate']:.1%}")
    for k, v in speed.items():
        print(f"{k}: {v['median_ms']:.2f} ms, {v['ms_per_10k_chars']:.2f} ms per 10k chars")
    for b in blind_spots():
        print("blind spot:", b)
    if guard["wrong"]:
        print("guard misses/false rejects:", guard["wrong"][:10])


if __name__ == "__main__":
    main()
