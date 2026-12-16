<p align="center"><img src="assets/hero.png" alt="Let the LLM format. Prove it changed nothing else. 1,309 of 1,309 text mutations caught, measured." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-338ced?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-00a888?style=flat-square" alt="0 dependencies">
  <img src="https://img.shields.io/badge/tests-36_passing-00a888?style=flat-square" alt="36 tests passing">
  <img src="https://img.shields.io/badge/detection-1%2C309%2F1%2C309_measured-e76624?style=flat-square" alt="detection measured">
</p>

<h1 align="center">🛡️ 1,309 of 1,309 sneaky edits caught,<br>0 of 560 legit rewrites rejected.</h1>

<h3 align="center">Ask an LLM to add paragraph breaks and bold. This library proves it touched nothing else, or shows you the first character that moved.<br>Pure Python, no dependencies, no API calls. Measured on a synthetic corpus in English, German, Korean and Chinese.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎯 100%</h2><b>of 1,309 mutated texts rejected</b><br><sub>a whitespace-blind baseline catches 74.6%</sub></td>
<td align="center" width="33%"><h2>✅ 0 / 560</h2><b>legit rewrites rejected</b><br><sub>breaks, bold, italic, highlight, nesting, CRLF</sub></td>
<td align="center" width="33%"><h2>⚡ ~6 ms</h2><b>per 10,000 characters</b><br><sub>5.2 to 7.5 ms in my run, one CPU thread</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#%EF%B8%8F-how-it-works">⚙️ How it works</a> · <a href="#%EF%B8%8F-limits">⚠️ Limits</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/results.png" alt="Detection per mutation class, guard vs whitespace-blind baseline" width="100%"></p>

<p align="center"><img src="assets/flow.gif" alt="An LLM reply that only formats passes; one that changes 120 to 12 is rejected with the exact position" width="88%"></p>

## 🙋 New here?

Large language models (chatbots like ChatGPT or Claude) are often asked to "make this text easier to read". The risk is that they quietly change something else too: a number, a word, a link. `llm-format-guard` is a safety check you run on the reply. The model may only add paragraph breaks and bold or italic marks; if anything else changed, the check says no and shows you the first changed character. It is for people who let an AI tidy blog posts, notes or documents and need to be sure the content stayed the same. The headline "1,309 of 1,309 sneaky edits caught" means: in a test with 1,309 texts that had been secretly altered, the check rejected every one, and it wrongly rejected none of the 560 texts that were only reformatted.

### 📖 Words used here

- **LLM (large language model)**: an AI that writes text, such as ChatGPT or Claude.
- **Markdown**: a plain-text way to write formatting, like `**bold**` for bold text and a blank line for a new paragraph.
- **Mutation**: a deliberate small damage to a text for testing, such as changing a digit or dropping a word. If the guard rejects it, the guard works.
- **Legit rewrite**: a change that only touches formatting (blank lines, bold, italic). The guard must accept it.
- **Baseline**: a simpler, weaker check used for comparison. Here it ignores all spaces and star signs, and still misses about a quarter of the sneaky edits.
- **Unicode code point**: the unique number every character has inside a computer. Two letters that look the same can have different numbers, for example a Cyrillic "е" and a Latin "e".
- **Look-alike character**: a different letter that looks like another one, such as a Cyrillic "е" that looks like an English "e". Easy for people to miss.
- **NBSP / zero-width space**: invisible space characters that look like nothing or like a normal space but are different characters.
- **NFC / NFD**: two ways to store the same accented or Korean letter inside a computer. They look the same on screen but are different data.
- **Regex (regular expression)**: a short pattern that describes text to find, like `[IMAGE: ...]`. Here you use it to mark parts that must never change.
- **Protected span / sentinel**: a part of the text that must stay identical. The tool swaps it for one placeholder character while comparing.
- **Fenced / inline code**: code shown in a block between three backticks, or inside single backticks in a sentence.
- **CRLF**: the invisible line-break code used on Windows.
- **CLI and exit code**: CLI is a program you run by typing a command. The exit code is the small number it gives back: 0 means ok, 1 means rejected, 2 means you used it wrongly.
- **ms (millisecond)**: one thousandth of a second.
- **Median / CPU thread**: the middle value of many runs; one thread means the program used a single worker of the processor.
- **Seed**: a fixed number that makes "random" test data the same every time.
- **Atomic swap / backup**: replacing a file in one step so it is never half written, and keeping a copy of the old file first.
- **pip / dependency**: pip installs Python programs; a dependency is another package your program needs. This one needs none.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="Before and after" width="100%"></p>

Left: a plain diff of an LLM reply where 120 mg became 12 mg. Right: `llm-format-guard check` on the same example files. Regenerate with `python analysis/before_after.py`.

## 🤔 Why

"Make this more readable" sounds harmless, but models also fix a number, reword a sentence, drop a link or turn a hyphen into a look-alike dash while they are at it. You cannot spot that by eye in a 3,000-word post. This guard makes formatting a **checked** operation: the model may add paragraph breaks and emphasis markup, and nothing else survives.

| What the LLM may do | What must stay identical |
|---|---|
| add or remove blank lines between paragraphs | every word, number, punctuation mark and Unicode code point |
| wrap phrases in `**bold**`, `*italic*`, `==highlight==` (configurable) | the order of all text |
| change spaces, tabs, CRLF | fenced and inline code, byte for byte |
| | your protected markers, by regex (e.g. `[IMAGE: ...]`, `{{shortcode}}`) |
| | tables, quote lines and headings: content, order and the blank line after them |

On failure you get the **first** violation: where it is, what was expected, what came back, and the Unicode code points of the first differing character.

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="pip install, check on a good and two bad LLM replies, and the benchmark, with real output" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/llm-format-guard
cd llm-format-guard
pip install .        # Python 3.9+, no dependencies
```

```python
from llm_format_guard import Rules, check, verify, apply

rules = Rules(protect=(r"\[IMAGE:[^\]]*\]",))      # protected markers (regexes)
result = check(original, llm_output, rules)       # truthy if only formatting changed
if not result:
    print(result.violation)                       # first violation, with position and code points
verify(original, llm_output, rules)               # same, but raises FormatError
apply("post.md", llm_output, rules, backup_dir="backups")  # re-checks against the file, backs it up, swaps atomically
```

Wrap **any** LLM function (OpenAI, Anthropic, Ollama, llama.cpp, a CLI). The library never calls an API itself ([examples/wrap_llm.py](examples/wrap_llm.py)):

```python
from llm_format_guard import format_with

def llm(prompt: str) -> str: ...                  # your call goes here

formatted = format_with(llm, text, rules, retries=1)   # returns only output that passed the proof
```

CLI (exit code 0 = ok, 1 = rejected, 2 = usage or file error):

```sh
python -m llm_format_guard check original.md formatted.md --protect '\[IMAGE:[^\]]*\]'
python -m llm_format_guard apply post.md formatted.md --backup-dir backups     # "-" reads the reply from stdin
```

| Option | Default | Meaning |
|---|---|---|
| `Rules.emphasis` / `--emphasis` | `** __ * _ ==` | markup tokens that may appear or disappear, only as matched pairs |
| `Rules.protect` / `--protect` | none | regexes of spans that must stay byte-identical, in order |
| `Rules.line_prefixes` / `--prefix` | `\| > #` | blocks containing a line that starts like this keep content and order |
| `Rules.whitespace` / `--whitespace` | `words` | `words`: same word sequence. `ignore`: drop all spaces, for Chinese and Japanese |
| `Rules.keep_code` | `True` | fenced (```` ``` ```` and `~~~`) and inline code are protected spans |

## 📊 Results

<table align="center">
<tr>
<td align="center" width="50%"><img src="assets/fig-speed.png" alt="Time per 10,000 characters"><br><sub><b>Fig. 1</b> About 5 to 7.5 ms per 10,000 characters, linear to 100k characters.</sub></td>
<td align="center" width="50%"><img src="assets/fig-legit.png" alt="Legit variants all pass"><br><sub><b>Fig. 2</b> 560 of 560 legitimate rewrites pass, including a reply wrapped in a code fence.</sub></td>
</tr>
<tr>
<td align="center" width="50%"><img src="assets/fig-diff.png" alt="Real violation messages"><br><sub><b>Fig. 3</b> Real messages: position, expected vs. got, code point (a Cyrillic "е" inside an English word).</sub></td>
<td align="center" width="50%"><img src="assets/fig-limits.png" alt="Blind spots"><br><sub><b>Fig. 4</b> What it accepts although the text differs. Listed, not hidden in the 100%.</sub></td>
</tr>
</table>

How it was measured (2026-12-14, Windows 11, AMD64 Family 25 CPU, Python 3.12.8, one thread): `python analysis/bench.py` builds 1,869 cases from fixed seeds (14 generated documents per language, 4 languages) and writes [analysis/results.json](analysis/results.json). 560 are legitimate rewrites that must pass; 1,309 are mutations (26 classes) that must be rejected: dropped, duplicated, inserted, swapped words and sentences, changed digits, Cyrillic and full-width look-alikes, zero-width space, NBSP instead of a space, split and joined words, dropped punctuation, NFC to NFD, stray emphasis markers, edited or reordered markers, table cells and rows, quote lines, code edits, a removed blank line after a table or inside code. The baseline deletes `*`, `=` and every whitespace character from both texts and compares; it misses 333 of the 1,309 (word splits and joins, NBSP, stray markers, anything inside code, a blank line after a table).

Speed is the median of 100 runs at 10k characters and 30 runs at 100k. Repeated runs moved between 5 and 9 ms per 10k characters, so read it as "single-digit milliseconds".

**How to read the numbers.** Detection rate: higher is better, and 100% is the goal, but remember it only covers the 26 kinds of damage tested (see Limits). Legit rewrites rejected: the good value is 0, because every rejection of a harmless reformat is a false alarm that would make you distrust the tool. Time per 10,000 characters: lower is better; a few milliseconds means you will not notice the check even on long posts. The baseline's 74.6% shows why a simple "ignore spaces" comparison is not enough: about one sneaky edit in four gets through.

## ⚙️ How it works

1. **Mask** fenced code, your protect regexes and inline code: each span becomes one private-use sentinel character and is stored. Both texts must yield the same spans in the same order, byte for byte.
2. **Strip** emphasis from what is left: only *paired* tokens (`**x**`, `*x*`, `==x==`, never across a blank line, `_` not inside a word) are removed. A stray `**` stays in the text and fails the comparison.
3. **Compare** the remaining words (`words`) or characters (`ignore`). The first difference is reported with context. Because spans became sentinels, their position in the text is checked too.
4. **Blocks**: every paragraph containing a table, quote or heading line must be identical line by line (whitespace collapsed, emphasis stripped), so deleting the blank line after a table or splitting a table is caught.

Only ASCII whitespace counts as formatting. NBSP, zero-width space, look-alike letters and different Unicode normalization forms are content, so they are rejected.

## ⚠️ Limits

- **The corpus is mine.** Documents and mutations are generated by templates I wrote, so "100%" means the proof is airtight on these 26 classes, not on every edit an LLM could invent. Real LLM output was not measured.
- **Four languages**, synthetic sentences with numbers, a table, a quote, a code block and two markers. Real documents (HTML, nested lists, footnotes, math) are not in the corpus.
- **Accepted by design:** removing or moving emphasis that already existed in the original; in `ignore` mode, moving spaces; a literal `==a==` pair in the original is treated as markup on both sides, so deleting those `==` passes; list items are not protected blocks, so a bullet list can be reflowed; adding emphasis can still change the *meaning* (it is formatting, not semantics).
- Markdown handling is deliberately small: fenced and inline code, plus the line prefixes you configure. Indented code blocks and HTML are plain text unless you protect them with a regex.
- Splitting a paragraph that contains a quote or table line is rejected (the whole paragraph is the protected unit), which can be stricter than CommonMark rendering.
- Tested on Python 3.12 only; the code avoids 3.10+ syntax at runtime but I did not run 3.9.
- Speed was timed on one machine; the 5 to 9 ms spread between runs is noise from the desktop, not a benchmark of the algorithm.

## ⭐ If this helped

A star helps others find it. Issues with a real LLM output that slipped through are the most useful kind.

## 📄 License

MIT, see [LICENSE](LICENSE). All test texts are synthetic and generated by `analysis/corpus.py`; nothing third-party is bundled.
