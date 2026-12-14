"""Command line: `llm-format-guard check|apply ORIGINAL FORMATTED` (use - for stdin)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import FormatError, Rules, apply, check


def _read(p: str) -> str:
    return sys.stdin.read() if p == "-" else Path(p).read_text(encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="llm-format-guard", description=__doc__)
    ap.add_argument("cmd", choices=["check", "apply"])
    ap.add_argument("original", help="original file (for apply: the file to overwrite)")
    ap.add_argument("formatted", help="LLM output file, or - for stdin")
    ap.add_argument("--protect", action="append", default=[], metavar="REGEX", help="span that must stay identical (repeatable)")
    ap.add_argument("--emphasis", action="append", metavar="TOKEN", help="allowed markup token (repeatable; default ** __ * _ ==)")
    ap.add_argument("--prefix", action="append", metavar="P", help="line prefix of protected blocks (default | > #)")
    ap.add_argument("--whitespace", choices=["words", "ignore"], default="words")
    ap.add_argument("--backup-dir", help="apply: where to put the backup (default: next to the file)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    a = ap.parse_args(argv)
    for st in (sys.stdout, sys.stderr):  # a legacy console codepage must not crash on a diff message
        if hasattr(st, "reconfigure"):
            st.reconfigure(errors="backslashreplace")
    base = Rules()
    rules = Rules(emphasis=tuple(a.emphasis or base.emphasis), protect=tuple(a.protect),
                  line_prefixes=tuple(a.prefix or base.line_prefixes), whitespace=a.whitespace)
    try:
        formatted = _read(a.formatted)
        if a.cmd == "check":
            r = check(_read(a.original), formatted, rules)
            v = r.violation
        else:
            bak = apply(a.original, formatted, rules, a.backup_dir)
            v = None
    except FormatError as e:
        v = e.violation
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"ok": v is None, "kind": v and v.kind, "message": v and v.message}, ensure_ascii=False))
    elif v:
        print(f"REJECT [{v.kind}] {v.message}", file=sys.stderr)
    else:
        print("OK" if a.cmd == "check" else f"OK, applied; backup: {bak}")
    return 1 if v else 0


if __name__ == "__main__":
    sys.exit(main())
