"""Wrap any LLM call with the guard. Run: python examples/wrap_llm.py

`llm` is any function str -> str: an OpenAI/Anthropic/Ollama/llama.cpp client, a CLI via subprocess, anything.
The guard never makes network calls itself.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from llm_format_guard import FormatError, Rules, format_with

text = (Path(__file__).parent / "original.md").read_text(encoding="utf-8")
rules = Rules(protect=(r"\[IMAGE:[^\]]*\]",))  # keep [IMAGE: ...] markers byte-identical


# 1) replace this fake with your own call, e.g.
#    def llm(prompt): return client.chat.completions.create(model=..., messages=[{"role": "user", "content": prompt}]).choices[0].message.content
attempts = iter([(Path(__file__).parent / "bad_number.md"), (Path(__file__).parent / "good.md")])


def llm(prompt: str) -> str:
    return next(attempts).read_text(encoding="utf-8")  # first answer changes a number, second is clean


try:
    print(format_with(llm, text, rules, retries=1))  # rejected answers are retried, then FormatError
except FormatError as e:
    print("giving up:", e)
