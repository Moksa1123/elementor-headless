#!/usr/bin/env python3
"""
provenance.py - stamp every row of the main tables with where it came from.

skill-SOP data rule: each row carries a source column and a trust level
(measured > documented > inferred). The main tables are all generated from one
extraction, so the stamp is the same for every row of a table:

    measured_on   Elementor <ver> / Pro <ver> live install, extracted <date>
    trust         measured

What "measured" means per table:

    controls.csv, common-controls.csv   control names, types, defaults, options,
                                        conditions read off the live control stack;
                                        control_tier from the Free-vs-Pro dump diff
    widgets.csv                         registered on the live install; tier from the
                                        dump diff; `requires` read off each module's
                                        is_active() gate and confirmed by the
                                        isolated per-plugin dumps
    pro-only-controls.csv,              present in the Pro dump, absent from the
    pro-only-widgets.csv                Pro-less dump

build-indexes.py calls stamp() after writing the tables. Run it by hand only to
re-stamp tables that predate it:

    python tools/provenance.py data/
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

TABLES = ("controls.csv", "common-controls.csv", "widgets.csv",
          "pro-only-controls.csv", "pro-only-widgets.csv")
COLUMNS = ("measured_on", "trust")


def label(meta: dict) -> str:
    return (f"Elementor {meta['elementor_version']} / Pro {meta['elementor_pro_version']} "
            f"live install, extracted {meta['extracted_at']}")


def stamp(out: Path, meta: dict) -> list[str]:
    """Add or overwrite measured_on/trust on every main table in `out`. Returns the tables touched."""
    value = label(meta)
    done = []
    for name in TABLES:
        p = out / name
        if not p.exists():
            continue
        with p.open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        if not rows:
            continue
        head = rows[0]
        idx = [head.index(c) if c in head else None for c in COLUMNS]
        if None in idx:
            head = [h for h in head if h not in COLUMNS] + list(COLUMNS)
            keep = [i for i, h in enumerate(rows[0]) if h not in COLUMNS]
            rows = [head] + [[r[i] if i < len(r) else "" for i in keep] + [value, "measured"] for r in rows[1:]]
        else:
            for r in rows[1:]:
                r[idx[0]], r[idx[1]] = value, "measured"
        with p.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
        done.append(name)
    return done


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data")
    meta = json.loads((out / "elementor-schema.json").read_text(encoding="utf-8"))["meta"]
    for name in stamp(out, meta):
        print(f"stamped {name}: {label(meta)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
