import pytest

from llm_format_guard import FormatError, Rules, check, format_with, strip_fence, verify

BODY = ("Compared two supplements: sugar 3 g, sodium 120 mg, energy 45 kcal per serving.\n\n"
        "[IMAGE: label · photo_01.jpg]\n\n[LINK: Agency · https://example.org/a.b]")
GOOD = ("**Compared two supplements**: sugar 3 g,\n\nsodium ==120 mg==,\n\nenergy 45 kcal per *serving*.\n\n"
        "[IMAGE: label · photo_01.jpg]\n\n[LINK: Agency · https://example.org/a.b]")
R = Rules(protect=(r"\[(?:IMAGE|LINK):[^\]]*\]",))


def test_good_passes():
    assert check(BODY, GOOD, R)
    assert check(BODY, BODY, R)


@pytest.mark.parametrize("bad", [
    GOOD.replace("120", "12"),
    GOOD.replace("3 g", "3 mg"),
    GOOD.replace("per ", ""),
    GOOD.replace("sugar", "sugars"),
    GOOD.replace("120 mg", "120mg"),                         # merged words
    GOOD.replace("sodium", "so dium"),                       # split word
    GOOD.replace("a.b", "ab"),                               # marker content
    GOOD.replace("photo_01", "photo_01\n"),                  # newline inside marker
    GOOD.replace("[LINK: Agency · https://example.org/a.b]", ""),
    GOOD.replace("sugar", "sugar​"),                    # zero-width space
    GOOD.replace("a", "а", 1),                          # Cyrillic a
    GOOD.replace("sugar 3", "sugar 3"),                 # NBSP is content
    GOOD.replace("**Compared", "**Compared**"),              # stray marker
])
def test_changes_rejected(bad):
    assert not check(BODY, bad, R)


def test_precise_message():
    v = check(BODY, GOOD.replace("120", "12"), R).violation
    assert v.kind == "text" and "'120'" in v.message and "'12'" in v.message and "U+0030" in v.message
    assert "sodium" in v.message  # context before the change


def test_missing_and_extra_word():
    assert "removed" in check("a b c d", "a c d").violation.message
    assert "inserted" in check("a b c d", "a b x c d").violation.message


def test_span_messages():
    v = check("x [A: 1] y [B: 2]", "x [A: 1] y [B: 3]", Rules(protect=(r"\[\w: \d\]",))).violation
    assert v.kind == "span" and "#2" in v.message and "[B: 3]" in v.message


def test_whitespace_only_is_fine():
    assert check("a b\nc  d", "a\n\nb c\r\n\r\nd   \n")
    assert check("a b", "a b") is not True and not check("a b", "a b")


def test_ignore_mode_for_cjk():
    o = "今天天气很好。我们去公园。"
    f = "**今天天气很好。**\n\n我们去公园。"
    assert not check(o, f)
    assert check(o, f, Rules(whitespace="ignore"))
    assert not check(o, f.replace("公园", "公圆"), Rules(whitespace="ignore"))


def test_korean_numbers():
    o = "당류 3g, 나트륨 120mg, 열량 45kcal이에요."
    assert check(o, "**당류 3g**,\n\n나트륨 ==120mg==,\n\n열량 45kcal이에요.")
    assert not check(o, o.replace("120", "12"))
    assert not check(o, o.replace("이에요", "입니다"))


def test_table_and_quote_blocks():
    o = "> quoted line\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\nafter table."
    assert check(o, "> quoted **line**\n\n| a | **b** |\n|---|---|\n| 1 | 2 |\n\nafter table.")
    assert not check(o, o.replace("| 1 | 2 |", "| 1 | 3 |"))
    assert not check(o, o.replace("| 2 |\n\nafter", "| 2 |\nafter"))       # blank line after table removed
    assert not check(o, o.replace("|---|---|\n| 1 | 2 |", "| 1 | 2 |\n|---|---|"))  # row order
    assert not check(o, o.replace("\n\nafter", "\n\n> after"))


def test_code_is_verbatim():
    o = "Call `f(**kw)` now.\n\n```py\nx = a**b\n\ny = 2\n```\n\nDone."
    assert check(o, "**Call** `f(**kw)` now.\n\n```py\nx = a**b\n\ny = 2\n```\n\nDone.")
    assert not check(o, o.replace("a**b", "a*b"))
    assert not check(o, o.replace("`f(**kw)`", "`f(kw)`"))
    assert not check(o, o.replace("x = a**b\n\ny", "x = a**b\ny"))


def test_literal_asterisk_and_underscore_survive():
    o = "price* is 2 * 3 and snake_case stays."
    assert check(o, o)
    assert not check(o, o.replace("price*", "price"))
    assert not check(o, o.replace("snake_case", "snakecase"))
    assert not check(o, o.replace("2 * 3", "2 3"))


def test_custom_emphasis_tokens():
    assert check("a b c", "a ~~b~~ c", Rules(emphasis=("~~",)))
    assert not check("a b c", "a ~~b~~ c")  # ~~ not allowed by default


def test_reserved_char_raises():
    with pytest.raises(ValueError):
        check("a", "a")


def test_verify_raises():
    with pytest.raises(FormatError) as e:
        verify("a b", "a c")
    assert e.value.violation.kind == "text"


def test_strip_fence():
    assert strip_fence("```markdown\nhello\n```") == "hello"
    assert strip_fence("  plain ") == "plain"


def test_format_with_retries():
    calls = []

    def llm(prompt):
        calls.append(1)
        text = prompt.split("--- text ---\n")[1]
        return text.replace("quick", "fast") if len(calls) == 1 else "```\n**" + text.split()[0] + "** " + " ".join(text.split()[1:]) + "\n```"

    assert format_with(llm, "the quick fox", retries=1) == "**the** quick fox" and len(calls) == 2
    with pytest.raises(FormatError):
        format_with(lambda p: "nope", "the quick fox", retries=0)
