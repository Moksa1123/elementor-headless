#!/usr/bin/env python3
"""
scrub-site-data.py - remove what the extraction site leaked into data/.

The extractor reads a live install, so a few values are the site's, not
Elementor's: controls the active theme registers, select options Elementor
fills from the site (menus, sidebars, term ids, product attributes), the
kit / document defaults (site name, favicon, post title) and the site's host
in asset URLs. Run after every extraction; idempotent.

    python tools/scrub-site-data.py           # rewrite data/ in place
    python tools/scrub-site-data.py --check   # exit 1 if anything would change
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Controls a theme registers onto Elementor elements (Blocksy: blocksy_*).
THEME_CONTROL = re.compile(r"^blocksy_")

# (owner, control) whose options/default Elementor fills from the site.
SITE_OPTIONS = {
    ("nav-menu", "menu"),                       # wp_get_nav_menus()
    ("sidebar", "sidebar"),                     # $wp_registered_sidebars (theme)
    ("wc-categories", "categories"),            # get_terms(product_cat)
    ("wc-categories", "parent"),
    ("wc-products", "posts_product_brand_ids"), # get_terms(product_brand)
}

# Document / kit fields whose default is the extraction post's or site's value.
DOC_DEFAULTS = {
    "site_name": "", "site_description": "", "post_title": "", "post_excerpt": "",
    "menu_order": 0,
    "site_logo": {"url": "", "id": "", "size": ""},
    "site_favicon": {"url": "", "id": "", "size": ""},
    "post_featured_image": {"url": "", "id": "", "size": ""},
}

# Product attribute taxonomies are created per store.
SITE_TAXONOMY = re.compile(r"^pa_")

# Asset URLs are built from the site's own host (ELEMENTOR_ASSETS_URL).
SITE_HOST = re.compile(r"https?://(?!example\.com/)[^/\"'\s()]+(?=/wp-content/)", re.I)
NEUTRAL_HOST = "https://example.com"

# Form email defaults are get_option('admin_email'), "email@<site domain>" and
# the blog name. Data holds no other e-mail addresses.
EMAIL = re.compile(r"\b([\w.+-]+)@(?!example\.com\b)[\w-]+(?:\.[\w-]+)+")
BLOG_NAME_FIELDS = re.compile(r"^email_from_name(_\d+)?$")
SUBJECT = re.compile(r'(New message from \\?")[^"\\]*(\\?")')
SITE_NAME = "Site Name"


def scrub_str(s: str) -> str:
    s = SITE_HOST.sub(NEUTRAL_HOST, s)
    s = EMAIL.sub(lambda m: ("email" if m.group(1) == "email" else "admin") + "@example.com", s)
    return SUBJECT.sub(lambda m: m.group(1) + SITE_NAME + m.group(2), s)


def scrub_options(opts):
    if isinstance(opts, list):
        return [o for o in opts if not (isinstance(o, str) and SITE_TAXONOMY.match(o))]
    return opts


def scrub_json(o, owner: str = "", doc: bool = False):
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            if isinstance(k, str) and THEME_CONTROL.match(k):
                continue
            sub_owner = owner
            if owner == "@" or k in ("widgets", "elements", "documents", "page_settings"):
                sub_owner = k if owner == "@" else "@"
            sub_doc = doc or k in ("kit_settings", "page_settings", "documents")
            out[k] = scrub_json(v, sub_owner, sub_doc)
        if isinstance(o.get("controls"), list):
            dropped = len(o["controls"]) - len(out["controls"])
            for k in ("controls_total", "controls_own"):
                if dropped and isinstance(out.get(k), int):
                    out[k] -= dropped
        name = out.get("name")
        if isinstance(name, str):
            if (owner, name) in SITE_OPTIONS:
                if "options" in out:
                    out["options"] = []
                if "default" in out and out["default"] not in (0, "", None):
                    out["default"] = ""
            elif "options" in out:
                out["options"] = scrub_options(out["options"])
            if BLOG_NAME_FIELDS.match(name) and isinstance(out.get("default"), str):
                out["default"] = SITE_NAME
            if doc and name in DOC_DEFAULTS and "default" in out:
                out["default"] = DOC_DEFAULTS[name]
        return out
    if isinstance(o, list):
        return [scrub_json(x, owner, doc) for x in o
                if not (isinstance(x, dict) and isinstance(x.get("name"), str)
                        and THEME_CONTROL.match(x["name"]))]
    if isinstance(o, str):
        return scrub_str(o)
    return o


def scrub_csv(text: str) -> str:
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows:
        return text
    head = rows[0]
    ci = head.index("control") if "control" in head else None
    oi = head.index("owner") if "owner" in head else None
    opt = head.index("options") if "options" in head else None
    dfl = head.index("default") if "default" in head else None
    out = [head]
    for r in rows[1:]:
        if ci is not None and ci < len(r) and THEME_CONTROL.match(r[ci]):
            continue
        r = [scrub_str(c) for c in r]
        if ci is not None and dfl is not None and BLOG_NAME_FIELDS.match(r[ci]) and r[dfl]:
            r[dfl] = SITE_NAME
        if oi is not None and ci is not None and (r[oi], r[ci]) in SITE_OPTIONS:
            if opt is not None:
                r[opt] = ""
            if dfl is not None and r[dfl] not in ("", "0"):
                r[dfl] = ""
        elif opt is not None and r[opt].startswith("["):
            try:
                v = json.loads(r[opt])
                nv = scrub_options(v)
                if nv != v:
                    r[opt] = json.dumps(nv, ensure_ascii=False, separators=(",", ":"))
            except json.JSONDecodeError:
                pass
        out.append(r)
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\n").writerows(out)
    return buf.getvalue()


def sync_counts(text: str) -> str:
    """widgets.csv control counts follow the (scrubbed) schema."""
    schema = json.loads((DATA / "elementor-schema.json").read_text(encoding="utf-8"))
    src = {**schema.get("widgets", {}), **schema.get("elements", {})}
    rows = list(csv.reader(io.StringIO(text, newline="")))
    head = rows[0]
    ni, oi, ti = head.index("name"), head.index("controls_own"), head.index("controls_total")
    for r in rows[1:]:
        w = src.get(r[ni])
        if not w:
            continue
        if "controls_total" in w:
            r[ti] = str(w["controls_total"])
        own = w.get("controls_own", w.get("controls_total"))
        if own is not None:
            r[oi] = str(own)
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def scrub_file(p: Path) -> str | None:
    raw = p.read_text(encoding="utf-8")
    if p.suffix == ".json":
        data = json.loads(raw)
        new_data = scrub_json(data, owner="")
        if new_data == data:
            return None
        compact = "\n" not in raw.strip()
        new = json.dumps(new_data, ensure_ascii=False,
                         separators=(",", ":") if compact else None,
                         indent=None if compact else 2)
        return new + ("\n" if raw.endswith("\n") else "")
    if p.suffix == ".csv":
        if p.name == "pending.csv":
            return None
        new = scrub_csv(raw)
        if p.name == "widgets.csv":
            new = sync_counts(new)
        return None if new == raw else new
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="report only; exit 1 if dirty")
    a = ap.parse_args()
    dirty = []
    for p in sorted(DATA.iterdir()):
        if p.suffix not in (".json", ".csv"):
            continue
        new = scrub_file(p)
        if new is None:
            continue
        dirty.append(p.name)
        if not a.check:
            p.write_text(new, encoding="utf-8", newline="")
    for n in dirty:
        print(("would scrub " if a.check else "scrubbed ") + n)
    if not dirty:
        print("data/ clean")
    return 1 if (a.check and dirty) else 0


if __name__ == "__main__":
    sys.exit(main())
