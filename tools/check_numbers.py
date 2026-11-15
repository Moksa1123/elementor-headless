#!/usr/bin/env python3
"""
check_numbers.py - every number in SKILL.md must be accounted for and match the data.

skill-SOP 6-1: numbers that change (versions, counts, dates) are not hand-written
unchecked. This is a whitelist, not a spot check: every number in SKILL.md
(outside code blocks, inline `code` and URLs) must be claimed by a rule below,
or the check fails. Adding a number means adding a rule.

Rule kinds:
    fact   computed from data/elementor-schema.json (the same values `el.py stats`
           prints); --fix rewrites SKILL.md when they drift
    fixed  not from the data (historical measurement, step number, pass criterion);
           the reason is written next to it

Engine copied from line-api's check_numbers.py; only FACTS and RULES are ours.

    python tools/check_numbers.py          # exit 1 on any problem
    python tools/check_numbers.py --fix    # rewrite drifted facts in SKILL.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILL_MD = ROOT / "SKILL.md"
SCHEMA = ROOT / "data" / "elementor-schema.json"

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# This skill's facts and rules
# ---------------------------------------------------------------------------
def _facts() -> dict:
    s = json.loads(SCHEMA.read_text(encoding="utf-8"))
    m = s["meta"]
    owners = {**s["elements"], **s["widgets"]}
    return {
        "elementor": m["elementor_version"],
        "pro": m["elementor_pro_version"],
        "extracted": m["extracted_at"],
        "widgets": str(m["counts"]["widgets"]),
        "widgets_free": str(m["counts"]["widgets_free"]),
        "widgets_pro": str(m["counts"]["widgets_pro"]),
        "elements": str(m["counts"]["elements"]),
        "stored": str(sum(w.get("controls_own", w.get("controls_total", 0)) for w in owners.values())),
        "shared": str(s["common_controls"]["count"]),
    }


# (regex, kind, arg). Group 1 is the claimed number; no group claims the whole match.
# Every number inside a matched span counts as claimed.
RULES: list[tuple[str, str, str]] = [
    # ---- from the data ----
    (r"Elementor (\d+\.\d+\.\d+) / Pro \d+\.\d+\.\d+, extracted", "fact", "elementor"),
    (r"Elementor \d+\.\d+\.\d+ / Pro (\d+\.\d+\.\d+), extracted", "fact", "pro"),
    (r"extracted (\d{4}-\d\d-\d\d)\*\*", "fact", "extracted"),
    (r"(\d+) widgets \(\d+ free", "fact", "widgets"),
    (r"widgets \((\d+) free", "fact", "widgets_free"),
    (r"free \+ (\d+) Pro\)", "fact", "widgets_pro"),
    (r"and (\d+) elements,", "fact", "elements"),
    (r"(\d+) stored controls", "fact", "stored"),
    (r"plus (\d+) shared Advanced-tab", "fact", "shared"),
    # ---- not from the data ----
    (r"Elementor 4\.1\.4 / Pro 4\.1\.2 \(2026-07-12\)", "fixed",
     "version and date of the render sweeps (references/verification-evidence.md); historical"),
    (r"controls new in 4\.2\.x", "fixed", "version family of the current extraction"),
    (r"rendered sweeps \(4\.1\.4\)", "fixed", "version the render sweeps ran on (verification-evidence.md); historical"),
    (r"snapshot 2026-11-10", "fixed", "PO-Revision-Date of Elementor's zh-TW translation used for terms-zh.csv"),
    (r"2026-11-15: self-test", "fixed", "date of the last full self-test + number check"),
    (r"\b7-char lowercase hex", "fixed", "Elementor element id format"),
    (r"writes the 4 meta keys", "fixed", "apply-page.php writes exactly four meta keys (data-model.md)"),
    (r"`?0 error\(s\)`?|exit [01]\b|0 errors|exit 1 = needs Pro|exit 1 on", "fixed", "validator pass criteria"),
    (r"V4 atomic|Elementor V4", "fixed", "product generation name"),
    (r"\(1\) Describe|\(2\) Upload|\(3\) Write", "fixed", "list numbering in the description"),
    (r"90% right looks exactly like one that is\s+100% right", "fixed", "illustration, not a measurement"),
]


# ---------------------------------------------------------------------------
# Engine (copied from line-api)
# ---------------------------------------------------------------------------
NUM = re.compile(r"\d+(?:[.,]\d+)*")
_MASKS = [
    re.compile(r"^```.*?^```", re.S | re.M),   # code blocks
    re.compile(r"`[^`\n]+`"),                  # inline code
    re.compile(r"\]\([^)\n]*\)"),              # markdown link targets
    re.compile(r"https?://[^\s)）（，、|]+"),    # URLs
]


def _masked(text: str, keep_inline: bool = False) -> str:
    """Blank out unchecked spans, keeping positions."""
    for i, rx in enumerate(_MASKS):
        if keep_inline and i == 1:
            continue
        text = rx.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    return text


def check(path: Path = SKILL_MD, fix: bool = False) -> tuple[list[str], int]:
    """(problems, numbers checked). fix=True rewrites drifted facts in place."""
    text = path.read_text(encoding="utf-8")
    scan = _masked(text)
    match_view = _masked(text, keep_inline=True)
    facts = _facts()
    problems: list[str] = []
    covered: set[int] = set()
    edits: list[tuple[int, int, str]] = []

    for pattern, kind, arg in RULES:
        found = list(re.finditer(pattern, match_view, re.M))
        if not found:
            problems.append(f"rule unused (SKILL.md wording changed?): {pattern}")
            continue
        for m in found:
            span = m.span(1) if m.re.groups else m.span()
            covered.update(range(*m.span()))
            if kind == "fact":
                got, want = text[span[0]:span[1]], facts[arg]
                if got != want:
                    problems.append(f"fact {arg}: SKILL.md says {got}, data says {want}")
                    edits.append((span[0], span[1], want))

    line_of = lambda pos: text.count("\n", 0, pos) + 1  # noqa: E731
    for m in NUM.finditer(scan):
        if not any(i in covered for i in range(*m.span())):
            problems.append(f"line {line_of(m.start())}: {m.group(0)} is not claimed by any rule")

    if fix and edits:
        for start, end, want in sorted(edits, reverse=True):
            text = text[:start] + want + text[end:]
        path.write_text(text, encoding="utf-8", newline="\n")
    return problems, sum(1 for _ in NUM.finditer(scan))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--fix", action="store_true", help="rewrite drifted facts in SKILL.md")
    args = ap.parse_args()
    problems, n = check(fix=args.fix)
    if not problems:
        print(f"all {n} numbers in SKILL.md are claimed and match the data.")
        return 0
    print(f"SKILL.md has {len(problems)} number problem(s):")
    for p in problems:
        print("  x", p)
    if args.fix:
        print("(facts rewritten; the rest needs a human)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
