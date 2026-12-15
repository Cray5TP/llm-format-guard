"""Regenerate assets/before-after.png by running the tool on its own synthetic input.

    python analysis/before_after.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

BG, PANEL, FG, DIM = (22, 24, 29), (13, 17, 23), (201, 209, 217), (125, 133, 144)
RED, GREEN, AMBER = (255, 123, 114), (126, 231, 135), (240, 190, 90)
W, M, PW = 1600, 20, 770  # image width, margin, panel width


def font(size, mono=True, extra=None):
    names = extra or (["consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf", "Menlo.ttc"] if mono
             else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf", "Helvetica.ttc"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _fit(t, f, w):
    """Hard-wrap one line to pixel width w; continuation lines are indented."""
    out = []
    while f.getlength(t) > w and len(t) > 4:
        k = len(t)
        while k > 1 and f.getlength(t[:k]) > w:
            k -= 1
        cut = t.rfind(" ", 0, k)
        k = cut if cut > k // 2 else k
        out.append(t[:k])
        t = "  " + t[k:].lstrip()
    return out + [t]


def term(lines, size=14, title="terminal", width=PW, min_h=0):
    """Render text lines (str or (str, color)) as a terminal-style panel image."""
    f, lh = font(size), int(size * 1.45)
    kf = font(size, False, ["malgun.ttf", "NanumGothic.ttf", "NotoSansCJK-Regular.ttc"])  # Hangul fallback
    rows = []
    for ln in lines:
        t, c = (ln, FG) if isinstance(ln, str) else ln
        ff = kf if any(ord(ch) > 127 for ch in t) else f
        rows += [(x, c, ff) for x in _fit(t, ff, width - 24)]
    h = max(34 + len(rows) * lh + 18, min_h)
    im = Image.new("RGB", (width, h), PANEL)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, width, 26], fill=(33, 38, 45))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([10 + i * 18, 8, 20 + i * 18, 18], fill=c)
    d.text((80, 5), title, font=font(13, False), fill=DIM)
    y = 34
    for t, c, ff in rows:
        d.text((12, y), t, font=ff, fill=c)
        y += lh
    return im


def _wrap(text, f, w):
    out, cur = [], ""
    for word in text.split():
        if f.getlength((cur + " " + word).strip()) > w:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return out + [cur]


def compose(before, after, cap_b, cap_a, out):
    """Two labelled panels on a dark background, one caption under each, 1600 px wide."""
    panels = []
    for im in (before, after):
        if im.width != PW:
            im = im.resize((PW, round(im.height * PW / im.width)), Image.LANCZOS)
        panels.append(im)
    ph = max(p.height for p in panels)
    cf, lf = font(17, False), font(26, False)
    caps = [_wrap(c, cf, PW) for c in (cap_b, cap_a)]
    H = M + 44 + ph + 14 + 24 * max(len(c) for c in caps) + M
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for i, (p, label, col, cap) in enumerate(zip(panels, ("Before", "After"), (RED, GREEN), caps)):
        x = M + i * (PW + M)
        d.text((x, M), label, font=lf, fill=col)
        img.paste(p, (x, M + 44))
        for j, ln in enumerate(cap):
            d.text((x, M + 44 + ph + 14 + j * 24), ln, font=cf, fill=(170, 177, 187))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)
    print("wrote", out, img.size)


import difflib, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX = ROOT / "examples"


def run(*args):
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(ROOT)}
    r = subprocess.run([sys.executable, "-m", "llm_format_guard", *args], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    return (r.stdout + r.stderr).strip(), r.returncode


orig = (EX / "original.md").read_text(encoding="utf-8").splitlines()
bad = (EX / "bad_number.md").read_text(encoding="utf-8").splitlines()
before = [("$ diff -u original.md bad_number.md   # what a reviewer sees", DIM)]
for ln in list(difflib.unified_diff(orig, bad, "original.md", "bad_number.md", lineterm="", n=0))[2:]:
    before.append((ln, GREEN if ln.startswith("+") else RED if ln.startswith("-") else DIM))
before.append(("", FG))
before.append(("The only edit that matters is buried in a reflowed paragraph.", AMBER))
before.append(("Plausible-looking text, so it gets published.", AMBER))

after = []
for name in ("good.md", "bad_number.md", "bad_word.md", "bad_marker.md"):
    out, code = run("check", str(EX / "original.md"), str(EX / name))
    after.append((f"$ llm-format-guard check original.md {name}", DIM))
    for ln in (out or "OK").splitlines():
        after.append((ln, RED if ln.startswith("REJECT") else GREEN))
    after.append((f"exit code {code}", DIM))
    after.append(("", FG))

h = 34 + 21 * 21
compose(term(before, 14, "manual review", min_h=h), term(after[:-1], 13, "llm-format-guard", min_h=h),
        "The LLM reply is a plain diff against the original. The changed number (120 to 12) hides among legitimate reflow.",
        "Real output of llm-format-guard check on the example files in examples/: formatting passes, content changes are rejected with the exact position.",
        str(ROOT / "assets" / "before-after.png"))
