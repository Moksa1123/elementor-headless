#!/usr/bin/env python3
"""
test_elementor.py - the skill's self-test. Offline, standard library only.

Covers: the CI release gates (.github/workflows/publish.yml) that can run
locally, the validators as gates (non-zero on error), Chinese queries through
data/terms-zh.csv, provenance columns on the main tables, SKILL.md structure and
its numbers (check_numbers.py), and the evals file shape.

    python tools/test_elementor.py                 # offline
    python tools/test_elementor.py --live <url>    # also verify-live the demo page against <url>

Steps that need php / node / npm skip (and say so) when the binary is missing.
"""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
SKILL_MD = ROOT / "SKILL.md"
LIVE_URL: str | None = None

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

TRUST = {"measured", "documented", "inferred", "house-style"}


def run(*args: str, tool: str = "el.py") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HERE / tool), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", cwd=ROOT)


def el_json(*args: str):
    p = run("--json", *args)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def rows(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def meta() -> dict:
    return el_json("stats")


# ---------------------------------------------------------------------------
class ReleaseGates(unittest.TestCase):
    """The local half of .github/workflows/publish.yml."""

    def test_php_tools_parse(self):
        php = shutil.which("php")
        if not php:
            self.skipTest("php not installed - CI runs php -l")
        for f in sorted(HERE.glob("*.php")):
            p = subprocess.run([php, "-l", str(f)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, f"{f.name}: {p.stdout}{p.stderr}")

    def test_schema_loads_and_reports(self):
        p = run("stats")
        self.assertEqual(p.returncode, 0, p.stderr)
        m = meta()
        self.assertIn(m["elementor_version"], p.stdout)
        self.assertTrue(m["control_optimisation_disabled"])

    def test_examples_validate(self):
        for page, args in (("demo-page.json", ["--target", "free"]),
                           ("test-page.json", ["--target", "free"]),
                           ("wc-category-archive-template.json", ["--target", "pro", "--have", "woocommerce"])):
            p = run(str(ROOT / "examples" / page), *args, tool="validate-page.py")
            self.assertEqual(p.returncode, 0, f"{page}:\n{p.stdout}")
            self.assertIn("0 error(s)", p.stdout)

    def test_installer_smoke(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        if not (ROOT / "bin" / "install.mjs").exists():
            self.skipTest("installed copy: the npm installer is repo-only")
        inst = str(ROOT / "bin" / "install.mjs")
        with tempfile.TemporaryDirectory() as t:
            for argv in (["--list"], ["--dry-run", "claude-code"]):
                p = subprocess.run([node, inst, *argv], capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(p.returncode, 0, p.stderr)
            p = subprocess.run([node, inst, "claude-code", "--to", t, "--force"],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 0, p.stderr)
            base = Path(t) / "skills" / "elementor-headless"
            for f in ("SKILL.md", "data/elementor-schema.json", "data/hotdata.json", "tools/el.py"):
                self.assertTrue((base / f).is_file(), f)
            p = subprocess.run([node, inst, "cursor", "--to", t + "/r", "--force"],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertTrue((Path(t) / "r" / "rules" / "elementor-headless.mdc").is_file())

    def test_tarball_clean(self):
        npm = shutil.which("npm")
        if not npm:
            self.skipTest("npm not installed")
        if not (ROOT / "package.json").exists():
            self.skipTest("installed copy: package.json is repo-only")
        p = subprocess.run([npm, "pack", "--dry-run", "--json"], capture_output=True, text=True,
                           encoding="utf-8", cwd=ROOT, shell=os.name == "nt")
        self.assertEqual(p.returncode, 0, p.stderr)
        files = [f["path"] for f in json.loads(p.stdout)[0]["files"]]
        bad = [f for f in files if "__pycache__" in f or f.endswith(".pyc") or "schema-free" in f]
        self.assertEqual(bad, [])


# ---------------------------------------------------------------------------
class Validators(unittest.TestCase):
    """SOP 6-6: an error means a non-zero exit."""

    def test_validate_page_fails_on_errors(self):
        bad = [{"id": "zz", "elType": "widget", "widgetType": "heading",
                "settings": {"bogus_ctrl": 1, "custom_css": "a{}"}}]
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "bad.json"
            f.write_text(json.dumps(bad), encoding="utf-8")
            p = run(str(f), "--target", "free", tool="validate-page.py")
        self.assertEqual(p.returncode, 1)
        self.assertIn("bogus_ctrl", p.stdout)
        self.assertIn("PRO", p.stdout)

    def test_pro_check_exit_codes(self):
        self.assertEqual(run("pro", "--check", "custom_css").returncode, 1)
        self.assertEqual(run("pro", "--check", "_padding", "_margin").returncode, 0)

    def test_convert_html_output_passes_validate(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "conv.json"
            p = run(str(ROOT / "examples" / "test-page.html"), "-o", str(out), "--validate", "free",
                    tool="convert-html.py")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("0 error(s)", p.stdout)
            self.assertTrue(json.loads(out.read_text(encoding="utf-8")))

    def test_verify_live_demo(self):
        url = LIVE_URL or os.environ.get("ELH_LIVE_URL")
        if not url:
            self.skipTest("offline by default; pass --live <url> to check the published demo page")
        p = run(str(ROOT / "examples" / "demo-page.json"), url, tool="verify-live.py")
        self.assertEqual(p.returncode, 0, p.stdout[-2000:])
        self.assertIn("PASS", p.stdout)


# ---------------------------------------------------------------------------
# (query, command, expected name in the result)
ZH_ROUTES = [
    ("按鈕", "widgets", "button"),
    ("表單", "widgets", "form"),
    ("容器", "widgets", "container"),
    ("輪播", "widgets", "image-carousel"),
    ("商品價格", "widgets", "woocommerce-product-price"),
    ("社群圖示", "widgets", "social-icons"),
    ("內距", "common", "_padding"),
    ("外距", "common", "_margin"),
    ("自訂 CSS", "common", "custom_css"),
]


class ChineseQueries(unittest.TestCase):

    def test_routes(self):
        bad = []
        for q, cmd, want in ZH_ROUTES:
            out = el_json(cmd, "--grep", q)
            names = [r.get("name") for r in out]
            if want not in names:
                bad.append((q, cmd, want, names[:8]))
        self.assertEqual(bad, [])

    def test_widget_grep_and_search(self):
        hover = el_json("widget", "button", "--grep", "懸停")["controls"]
        self.assertTrue(hover and all("hover" in json.dumps(c).lower() for c in hover))
        radius = el_json("search", "圓角", "--all")
        self.assertIn("border_radius", {r["name"] for r in radius})

    def test_ascii_unchanged(self):
        self.assertEqual(len(el_json("widgets", "--grep", "button")),
                         len([r for r in el_json("widgets") if "button" in
                              f"{r['name']} {r['title']}".lower()]) or 1)

    def test_unknown_term_points_to_pending(self):
        p = run("widgets", "--grep", "咖啡機")
        self.assertIn("0 match", p.stdout)
        self.assertIn("pending.csv", p.stderr)
        self.assertIn("咖啡機", p.stderr)

    def test_terms_file(self):
        rs = rows("terms-zh.csv")
        self.assertGreaterEqual(len(rs), 50)
        for r in rs:
            self.assertIn(r["trust"], TRUST, r)
            self.assertTrue(r["en"].strip(), r)
            if r["trust"] == "documented":
                self.assertTrue(r["source"].startswith("https://"), r)
        self.assertEqual(len({r["zh"] for r in rs}), len(rs), "duplicate zh term")

    def test_routing_table_commands_run(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        section = text.split("## Routing", 1)[1].split("\n## ", 1)[0]
        cmds = re.findall(r"`el\.py ([^`]+)`", section)
        ran = 0
        for c in cmds:
            if re.search(r"<|\||\bX\b|\bY\b", c):
                continue
            args = c.split()
            p = run(*args)
            self.assertIn(p.returncode, (0, 1), f"el.py {c}: {p.stderr}")
            if args[0] != "pro":  # pro --check exits 1 by design when something needs Pro
                self.assertEqual(p.returncode, 0, f"el.py {c}: {p.stderr}")
            ran += 1
        self.assertGreaterEqual(ran, 10)


# ---------------------------------------------------------------------------
class Provenance(unittest.TestCase):

    def test_main_tables_stamped(self):
        m = meta()
        want = f"Elementor {m['elementor_version']} / Pro {m['elementor_pro_version']}"
        for name in ("controls.csv", "common-controls.csv", "widgets.csv",
                     "pro-only-controls.csv", "pro-only-widgets.csv"):
            rs = rows(name)
            self.assertTrue(rs, name)
            bad = [r for r in rs if r.get("trust") not in TRUST or want not in (r.get("measured_on") or "")]
            self.assertEqual(bad[:3], [], name)

    def test_widget_count_matches_table(self):
        m = meta()
        widgets = [r for r in rows("widgets.csv") if r["elType"] == "widget"]
        self.assertEqual(len(widgets), m["counts"]["widgets"])

    def test_pending_file(self):
        rs = rows("pending.csv")
        self.assertTrue(rs)
        for r in rs:
            for k in ("date", "question", "why_not_found", "asked_by", "status"):
                self.assertTrue(r.get(k), (k, r))

    def test_no_site_data(self):
        p = run("--check", tool="scrub-site-data.py")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_stamp_is_idempotent(self):
        sys.path.insert(0, str(HERE))
        from provenance import stamp
        with tempfile.TemporaryDirectory() as t:
            src = DATA / "pro-only-widgets.csv"
            dst = Path(t) / "pro-only-widgets.csv"
            dst.write_bytes(src.read_bytes())
            m = {"elementor_version": "9.9.9", "elementor_pro_version": "9.9.8", "extracted_at": "2099-01-01"}
            stamp(Path(t), m)
            once = dst.read_bytes()
            stamp(Path(t), m)
            self.assertEqual(once, dst.read_bytes())
            head = once.decode("utf-8").splitlines()[0].split(",")
            self.assertEqual(head[-2:], ["measured_on", "trust"])
            self.assertEqual(head.count("trust"), 1)


# ---------------------------------------------------------------------------
class SkillDoc(unittest.TestCase):

    def test_numbers(self):
        sys.path.insert(0, str(HERE))
        import check_numbers
        problems, n = check_numbers.check()
        self.assertEqual(problems, [])
        self.assertGreater(n, 10)

    def test_structure(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.encode("utf-8")), 20 * 1024)
        fm = text.split("---", 2)[1]
        self.assertRegex(fm, r"(?m)^user-invocable:\s*true")
        heads = re.findall(r"(?m)^## (\S+)", text)
        self.assertEqual(heads, ["Sources", "Usage", "Routing", "Tasks", "Verify", "Maintenance"])
        first = text.split("## Routing", 1)[1].strip().splitlines()[0]
        self.assertIn("never answer from memory", first)
        self.assertIn("pending.csv", first)

    def test_links_resolve(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
            if not target.startswith("http"):
                self.assertTrue((ROOT / target).exists(), target)

    def test_user_path_is_stdlib(self):
        stdlib = set(sys.stdlib_module_names) | {"__future__"}
        local = {p.stem for p in HERE.glob("*.py")} | {"provenance", "check_numbers"}
        for name in ("el.py", "validate-page.py", "convert-html.py", "verify-live.py",
                     "verify-schema.py", "check_numbers.py", "provenance.py", "test_elementor.py"):
            src = (HERE / name).read_text(encoding="utf-8")
            mods = re.findall(r"(?m)^\s*(?:import|from)\s+([A-Za-z_][\w]*)", src)
            bad = sorted({m for m in mods if m not in stdlib and m not in local})
            self.assertEqual(bad, [], name)

    def test_requirements_list_maintainer_deps(self):
        req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        for pkg in ("tiktoken", "playwright", "anthropic"):
            self.assertRegex(req, rf"(?m)^{pkg}\b")


class Evals(unittest.TestCase):

    def test_cases_shape(self):
        f = ROOT / "evals" / "cases.json"
        if not f.exists():
            self.skipTest("evals/cases.json not written yet")
        cases = [c for c in json.loads(f.read_text(encoding="utf-8"))["cases"] if not c.get("retired")]
        self.assertGreaterEqual(len(cases), 10)
        for c in cases:
            for k in ("id", "question", "must", "source", "trust"):
                self.assertIn(k, c, c.get("id"))
            for group in c["must"]:
                for pat in group:
                    re.compile(pat)
                    self.assertNotIn("\x08", pat, c["id"])


if __name__ == "__main__":
    if "--live" in sys.argv:
        i = sys.argv.index("--live")
        LIVE_URL = sys.argv[i + 1]
        del sys.argv[i:i + 2]
    unittest.main(verbosity=2)
