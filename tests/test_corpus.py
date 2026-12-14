"""The synthetic corpus: every legit variant passes, every mutation is rejected (small slice; full run is analysis/bench.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "analysis"))
from bench import guard_ok, run_case  # noqa: E402
from corpus import build_corpus  # noqa: E402


def test_corpus_size_and_languages():
    cases = build_corpus(docs_per_lang=14)
    assert len(cases) >= 500
    assert {c["lang"] for c in cases} == {"en", "de", "ko", "zh"}
    assert sum(1 for c in cases if not c["expect_ok"]) >= 500


def test_no_false_rejects_and_all_mutations_caught():
    cases = build_corpus(docs_per_lang=4)
    wrong = [(c["doc"], c["category"]) for c in cases if run_case(c, guard_ok) != c["expect_ok"]]
    assert not wrong, wrong[:5]


def test_corpus_is_deterministic():
    assert build_corpus(2) == build_corpus(2)
