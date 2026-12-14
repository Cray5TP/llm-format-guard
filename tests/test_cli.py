from pathlib import Path

from llm_format_guard import apply, FormatError
from llm_format_guard.cli import main
import pytest


def test_check_exit_codes(tmp_path, capsys):
    o, f = tmp_path / "o.md", tmp_path / "f.md"
    o.write_text("one two three", encoding="utf-8")
    f.write_text("**one** two\n\nthree", encoding="utf-8")
    assert main(["check", str(o), str(f)]) == 0
    f.write_text("one tw0 three", encoding="utf-8")
    assert main(["check", str(o), str(f)]) == 1
    assert "REJECT [text]" in capsys.readouterr().err
    assert main(["check", str(o), str(tmp_path / "missing")]) == 2


def test_cli_protect_and_json(tmp_path, capsys):
    o, f = tmp_path / "o.md", tmp_path / "f.md"
    o.write_text("a [X: 1] b", encoding="utf-8")
    f.write_text("a [X: 2] b", encoding="utf-8")
    assert main(["check", str(o), str(f), "--protect", r"\[X: \d\]", "--json"]) == 1
    assert '"kind": "span"' in capsys.readouterr().out


def test_apply_backs_up_and_rechecks(tmp_path):
    p = tmp_path / "post.md"
    p.write_text("keep 120 mg", encoding="utf-8")
    bak = apply(p, "**keep** ==120 mg==", backup_dir=tmp_path / "bk")
    assert p.read_text(encoding="utf-8") == "**keep** ==120 mg=="
    assert bak.read_text(encoding="utf-8") == "keep 120 mg" and bak.parent.name == "bk"
    # the file changed meanwhile: a proposal made for the old text must not be applied
    with pytest.raises(FormatError):
        apply(p, "**keep** ==120 mg== and more")
    assert p.read_text(encoding="utf-8") == "**keep** ==120 mg=="


def test_apply_rejects_without_touching(tmp_path):
    p = tmp_path / "a.md"
    p.write_text("x 1", encoding="utf-8")
    assert main(["apply", str(p), str(p.with_name("b.md"))]) == 2
    b = tmp_path / "b.md"
    b.write_text("x 2", encoding="utf-8")
    assert main(["apply", str(p), str(b)]) == 1
    assert p.read_text(encoding="utf-8") == "x 1" and not list(tmp_path.glob("*.bak"))


def test_shipped_examples():
    ex = Path(__file__).parent.parent / "examples"
    base = ["check", str(ex / "original.md")]
    pr = ["--protect", r"\[IMAGE:[^\]]*\]"]
    assert main(base + [str(ex / "good.md")] + pr) == 0
    for bad in ("bad_number", "bad_word", "bad_marker"):
        assert main(base + [str(ex / f"{bad}.md")] + pr) == 1
