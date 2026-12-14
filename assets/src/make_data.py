"""Builds data.js for the HTML figures from analysis/results.json and from real runs of the CLI."""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "analysis"))
from llm_format_guard import Rules, check  # noqa: E402

R = json.loads((ROOT / "analysis" / "results.json").read_text(encoding="utf-8"))
PROTECT = r"\[IMAGE:[^\]]*\]"


def cli(*args):
    p = subprocess.run([sys.executable, "-m", "llm_format_guard", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    return (p.stdout + p.stderr).rstrip()


term = [("cmd", "pip install ."), ("out", "Successfully installed llm-format-guard-0.1.0")]
for f in ("good", "bad_number", "bad_marker"):
    term.append(("cmd", f"python -m llm_format_guard check examples/original.md examples/{f}.md --protect '{PROTECT}'"))
    term.append(("out", cli("check", "examples/original.md", f"examples/{f}.md", "--protect", PROTECT)))
term.append(("cmd", "python analysis/bench.py"))
g, n = R["guard"], R["naive_baseline"]
sp = R["speed"]
term.append(("out", f"guard: detection {g['detected']}/{g['mutated_cases']} = {g['detection_rate']:.1%}; false rejects {g['false_rejects']}/{g['legit_cases']} = {g['false_reject_rate']:.1%}\n"
             f"naive baseline: detection {n['detected']}/{n['mutated_cases']} = {n['detection_rate']:.1%}; false rejects {n['false_rejects']}/{n['legit_cases']}\n"
             f"en_10000: {sp['en_10000']['median_ms']:.2f} ms, {sp['en_10000']['ms_per_10k_chars']:.2f} ms per 10k chars"))

ex = ROOT / "examples"
orig = (ex / "original.md").read_text(encoding="utf-8")
rules = Rules(protect=(PROTECT,))
msgs = {f: str(check(orig, (ex / f"{f}.md").read_text(encoding="utf-8"), rules).violation) for f in ("bad_number", "bad_word", "bad_marker")}

import corpus  # noqa: E402
shown, diffs = set(), []
for c in corpus.build_corpus(3):
    if c["lang"] in ("en", "ko") and not c["expect_ok"] and c["category"] in (
            "change_number", "lookalike_char", "word_split", "nbsp_instead_of_space", "table_rows_swapped", "code_edited",
            "swap_sentences", "blank_after_table_removed") and (c["lang"], c["category"]) not in shown and len(diffs) < 6:
        v = check(c["original"], c["formatted"], Rules(protect=(PROTECT,))).violation
        if v:
            shown.add((c["lang"], c["category"]))
            diffs.append({"cat": c["category"], "lang": c["lang"], "msg": str(v)})

FO = "Sugar was 3 g, sodium 120 mg and energy 45 kcal per serving."
FG = "Sugar was 3 g,\n\nsodium ==120 mg== and energy 45 kcal per **serving**."
FB = FG.replace("120 mg", "12 mg")
flow = {"o": FO, "g": FG, "b": FB, "gm": str(check(FO, FG).violation or "OK"), "bm": str(check(FO, FB).violation)}

(pathlib.Path(__file__).parent / "data.js").write_text("const DATA=" + json.dumps(
    {"R": R, "term": term, "msgs": msgs, "diffs": diffs, "flow": flow}, ensure_ascii=False) + ";", encoding="utf-8")
print("wrote data.js")
