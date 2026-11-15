---
name: elementor-headless
description: Build and modify Elementor pages without the visual editor. Three ways to work: (1) Describe a page in natural language → I generate Elementor JSON; (2) Upload/paste HTML → I convert to Elementor; (3) Write JSON directly with full control. Use for creating pages, containers, widgets, templates, WooCommerce layouts, display conditions, responsive breakpoints, custom CSS. Query the schema for control names, JSON value shapes, Free/Pro tiers. Vibe-coding friendly. 中文觸發：Elementor 頁面、不開編輯器做頁面、HTML 轉 Elementor、_elementor_data、容器、按鈕、內距、外距、斷點、滑鼠移入／懸停、Elementor Pro 才有的功能、免費版能不能用、版型匯入匯出。
license: MIT
user-invocable: true
---

# Headless Elementor

Build Elementor pages by writing `_elementor_data` directly. The editor is one
client of the data model; it is not the format, and you do not need it.

**Scope: page construction.** "Make this page exist / look like this." Not site
health checks, plugin audits or media cleanup.

## Sources

| | |
|---|---|
| Surface | Extracted from a live install: **Elementor 4.2.4 / Pro 4.2.3, extracted 2026-09-12**, every other plugin switched off per dump (four isolated dumps, see `## Maintenance`) |
| Size | 173 widgets (74 free + 99 Pro) and 3 elements, 13227 stored controls plus 211 shared Advanced-tab controls. Current counts: `python tools/el.py stats` - do not quote numbers from memory |
| Free / Pro | Measured: one dump with Pro, one with `wp --skip-plugins=elementor-pro`, diffed. Never inferred from how advanced a feature looks |
| Rendered proof | CSS, class, browser, widget and hover sweeps ran on Elementor 4.1.4 / Pro 4.1.2 (2026-07-12) and are folded into the current build; controls new in 4.2.x have no rendered verdict yet. Detail: [verification-evidence.md](references/verification-evidence.md) |
| Provenance columns | `controls.csv`, `common-controls.csv`, `widgets.csv`, `pro-only-*.csv` carry `measured_on` (version + date) and `trust` on every row. `terms-zh.csv` carries `source` + `trust` |
| Trust levels | `measured` (read off a live install or rendered) > `documented` (official source, e.g. Elementor's zh-TW translation, snapshot 2026-11-10) > `inferred` / `house-style` (never present these as Elementor's rules) |
| Last checked | 2026-11-15: self-test and SKILL.md number check pass; open gaps in `data/pending.csv` |

## Usage

**Use it for:** building or changing an Elementor page, container, widget tree,
template or Theme Builder layout; converting HTML to Elementor; answering "what
is the control called / what shape is the value / is it Pro / does it exist on
this site".

**Do not use it for:**

| Request | Go to |
|---|---|
| WordPress block editor (Gutenberg) pages | `gutenberg-headless` |
| Mosaic Pro (Nextend) sites | `mosaic-headless` |
| Writing SEO articles / Rank Math scores | `rankmath-seo-wp` |
| Packaging a plugin for wordpress.org | `wporg-plugin-submit` |
| Site security, plugin updates, health checks, media cleanup | out of scope - say so; this skill has no data for it |
| Elementor V4 atomic elements (`e-heading`, `e-flexbox`...) | look them up (`el.py widget e-heading`) but `validate-page.py` refuses them; say the skill does not model them |

**The front door is `tools/el.py`.** Every answer starts with a lookup there.

| User-run tools (stdlib only) | Does |
|---|---|
| `tools/el.py` | query the schema - **the front door** |
| `tools/validate-page.py` | pre-flight a page tree; exit 1 on any error |
| `tools/convert-html.py` | HTML → Elementor JSON (`--validate free\|pro` gates it) |
| `tools/apply-page.php` | `wp eval-file`: write tree + meta, rebuild CSS, drop the HTML cache |
| `tools/export-template.php` / `import-template.php` | move a block between sites through Elementor's own import (media re-mapped) |
| `tools/verify-live.py` | does the page **the public gets** contain the tree, CSS and classes |
| `tools/verify-schema.py` | does the shipped schema match your install (exit 1 on drift) |
| `tools/test_elementor.py` | self-test (offline) |

| Maintainer tools | Does | Extra dependency |
|---|---|---|
| `extract-elementor-schema.php` | dump a live install's control surface | WP-CLI |
| `build-indexes.py`, `provenance.py`, `build-hotdata.py` | dump → `data/` | `tiktoken` (token report only) |
| `check_numbers.py` | every number in this file vs the data | - |
| `sweep-controls.py`, `sweep-classes.py`, `verify-render.py` | render every control and assert it | a test site |
| `sweep-browser.py`, `sweep-widgets.py`, `sweep-hover.py`, `verify-browser.py`, `verify-interactions.py` | computed style, widgets, hover, behaviour in Chromium | `playwright` |
| `from-description.py` | natural language → JSON through the API | `anthropic` + API key |
| `benchmark-tokens.py` | reproduce the token numbers | `tiktoken` |
| `install-skill.py`, `bin/install.mjs` | install into other agent platforms | Node for the `.mjs` |

Dependencies come in two layers. The user path (query, validate, convert, test)
is Python standard library only. Third-party packages are for maintainers and
are listed in `requirements.txt`; nothing on the user path imports them.

## Routing

**Iron rule: look it up first, never answer from memory. Not in the data → say so, mark it 待補 (pending), record it in `data/pending.csv`, and do not guess.**
Elementor accepts anything in `_elementor_data`, renders what it understands and
silently drops the rest. A page that is 90% right looks exactly like one that is
100% right until someone notices the padding never applied.

Chinese and colloquial terms work directly: `data/terms-zh.csv` expands them to
Elementor's English names (`按鈕` → button, `內距` → padding, `懸停` → hover).
When a Chinese query finds nothing, `el.py` names the words it could not map.

| The user says | Data | Command |
|---|---|---|
| 「有哪些 widget」「有沒有按鈕／表單元件」 | widgets | `el.py widgets --grep 按鈕` |
| 「標題的樣式欄位叫什麼」 | one widget's controls | `el.py widget heading --tab style` |
| 「容器怎麼排版」「flex／grid」 | container | `el.py container --tab layout` |
| 「內距／外距／自訂 CSS 在哪」 | shared Advanced controls | `el.py common --grep 內距` |
| 「這個值 JSON 要怎麼寫」 | control types | `el.py type slider` · `el.py group typography` |
| 「哪個欄位控制 border-radius」 | CSS → control | `el.py css border-radius` |
| 「平板／手機版可以分開設嗎」 | responsive | `el.py breakpoints` · `el.py widget X --grep Y` → `rwd:` |
| 「免費版做得到嗎」「這是 Pro 嗎」 | Free/Pro diff | `el.py pro --check custom_css sticky` (exit 1 = needs Pro); `el.py pro` also prints what Pro injects per element (container / section / column) |
| 「前台量到的值不一樣」「被覆寫了嗎」 | rendered sweeps (4.1.4) | [verification-evidence.md](references/verification-evidence.md) · `grep <control> data/browser-verification.csv` |
| 「這個網站有這個 widget 嗎」 | site gates | `el.py widget <name>` → `requires:` · `el.py widgets --requires woocommerce` |
| 「動態標籤」「綁 ACF／商品價格」 | dynamic tags (all Pro) | `el.py tags --group woocommerce` |
| 「隱藏頁面標題」「Canvas 版型」 | page settings | `el.py page-settings` |
| 「全域色彩／字型」 | the Kit | `el.py kit --section section_global_colors` |
| 「範本類型有哪些」 | document types | `el.py doctypes` |
| 「給我一個能用的起手架構」 | skeleton | `el.py skeleton` |
| a word that matches nothing | - | retry in English; still nothing → `data/pending.csv` |

`--grep` is a plain substring match, not a regex (`a|b` finds nothing). `--json`
is global and goes before the subcommand: `el.py --json widget heading`. Add
`--minimal` on `widget` / `container`
/ `common` for compact rows, and `el.py quick widgets|container|types` for the
small hot index. **Never read `data/elementor-schema.json` into context** - it is
megabytes of JSON; `el.py` is its query. `data/*.csv` are for `grep`.

## Tasks

| Task | Steps | Output / done when |
|---|---|---|
| **Describe → page** (vibe code) | `el.py skeleton` → look up every widget and control as you write → `validate-page.py page.json --target free\|pro` | a page JSON that validates with 0 errors |
| **HTML → page** | `convert-html.py page.html -o page.json --custom-css out.css --js-hints hints.md --validate free` → fix what it flags → re-run | exit 0 from the built-in validate; leftover CSS/JS listed in the hints file |
| **Natural language through the API** (maintainer) | `from-description.py "<description>" -o page.json --validate free` | exit 0; needs `anthropic` and a key |
| **Write JSON by hand** | look up each control (`el.py widget X --grep Y`), its type (`el.py type`), its tier (`el.py pro --check`) | `validate-page.py` 0 errors |
| **Change an existing page** | read its `_elementor_data`, edit, validate, `apply-page.php` | `verify-live.py` PASS on the public URL |
| **Publish** | `wp eval-file tools/apply-page.php <post_id> page.json` | writes the 4 meta keys, rebuilds CSS, deletes the rendered-HTML cache |
| **Reuse a block across sites** | `export-template.php <post_id> > block.json`; `wp --user=1 eval-file tools/import-template.php block.json [<target_post_id>]` | images re-downloaded and re-mapped by Elementor's own `on_import`. Never copy raw `_elementor_data` between sites: media ids point at different images |
| **Ship to a site you do not control** | `el.py pro --check <every control used>`; `validate-page.py --target free`; `--have woocommerce` only if the site has it | exit 0 from both |

**The data model, briefly.** `_elementor_data` is a JSON list of nodes
`{ "id", "elType", "settings", "elements" }`:

- `id`: unique 7-char lowercase hex; duplicates break the editor
- `elType`: `container` | `section` | `column` | `widget`; widgets also need `widgetType`
- every node needs `elements` (`[]` on leaves, widgets included)
- `settings` is flat (`padding`, not `advanced.layout.padding`); responsive is a suffix (`padding_tablet`), only for active breakpoints
- also required: `_elementor_edit_mode = builder`, `_elementor_template_type`, `_elementor_version`; then the CSS must be rebuilt. `apply-page.php` does all of it

**Why a setting silently does nothing** - each is printed by `el.py`, caught by
`validate-page.py`, and explained in [gates-and-classes.md](references/gates-and-classes.md):
the widget does not exist on that site (`requires:`); a condition is unmet
(`needs:` / `needs-adv:`); a CSS dependency is empty (`needs-value-of:`); a
responsive suffix Elementor never renders (`rwd-BROKEN`); a class control with a
remapped value, a device prefix, a switcher `return_value` (`on:'hidden-tablet'`,
not `"yes"`) or a numeric `0` that must be the string `"0"`.

**Free vs Pro: label it, do not reason about it.** Every note, code sample and
comment must say which features, controls and parameters are **Elementor Pro
only**. Border and Box Shadow feel premium and are free; `_attributes` feels
basic and is Pro. Pro injects motion effects, sticky, `custom_css`,
`_attributes` and `e_display_conditions` into every widget, free ones included -
`el.py pro` prints the full list for the shipped version. A Pro control on a
free widget saves, renders for you, and does nothing on a site without Pro.

| Reference | What's in it |
|---|---|
| [data-model.md](references/data-model.md) | the tree, the meta keys, `__globals__`, `__dynamic__`, the Kit, caches |
| [control-types.md](references/control-types.md) | value shapes, group controls, conditions, units, the icon-name trap |
| [containers-and-layout.md](references/containers-and-layout.md) | container flex + grid, sizing children, section/column legacy |
| [responsive.md](references/responsive.md) | breakpoints, suffixes, why `padding_tablet` has no control object |
| [templates-and-conditions.md](references/templates-and-conditions.md) | template CRUD, Display Conditions, priority - **Pro** |
| [import-export.md](references/import-export.md) | Elementor's JSON interchange format; moving blocks without breaking media |
| [html-to-elementor.md](references/html-to-elementor.md) | what `convert-html.py` maps and what it leaves to you |
| [gates-and-classes.md](references/gates-and-classes.md) | site gates, control gates, class controls, V4 atomic |
| [extraction-traps.md](references/extraction-traps.md) | the ways a schema goes silently wrong, and how this one is verified |
| [verification-evidence.md](references/verification-evidence.md) | the sweeps, their versions, the live proof |
| [verification-tool-limits.md](references/verification-tool-limits.md) | when a validator FAIL does not mean broken |
| [token-efficiency.md](references/token-efficiency.md) | the token figures and the script that reproduces them |

## Verify

Every output has a gate. Run it; do not report success without it.

| Output | Validator | Pass when |
|---|---|---|
| any page tree | `python tools/validate-page.py page.json --target free\|pro [--have woocommerce]` | `0 error(s)`, exit 0. Errors: unknown controls, wrong value shapes, illegal units or options, duplicate ids, unmet dependencies, numeric `0` in a class control, Pro controls on a Free target, widgets the site cannot have |
| HTML conversion | `convert-html.py ... --validate free\|pro` | exit 0 (it runs validate-page on its own output) |
| API generation | `from-description.py ... -o page.json --validate free\|pro` | exit 0 |
| Free-site safety | `python tools/el.py pro --check <controls>` | exit 0 |
| the published page | `python tools/verify-live.py page.json https://<site>/<page>/` | `PASS` - checks what the public receives, through theme, page cache and CDN, across every stylesheet the page links |
| the schema vs your install | `wp eval-file tools/extract-elementor-schema.php core+pro > mine.json`; same with `wp --skip-plugins=elementor-pro` > `mine-free.json`; `python tools/verify-schema.py mine.json --free-dump mine-free.json` | exit 0 (otherwise rebuild, see `## Maintenance`) |
| this skill | `python tools/test_elementor.py` | all pass (offline; add `--live` only with a test site) |

If validation fails, look at the rendered page before trusting either side:
gradient backgrounds, mode-driven control rewrites and computed overrides can
trip the live check on a correct page
([verification-tool-limits.md](references/verification-tool-limits.md)).

## Maintenance

For maintainers. Full procedure, with the reasons behind each rule:
[maintenance.md](references/maintenance.md).

- **Rebuild `data/`** from four isolated dumps (`iso-core`, `iso-pro`,
  `iso-woofree`, `iso-woo`), every other plugin skipped, from a site that has
  WooCommerce; then `build-indexes.py` (stamps `measured_on` / `trust` through
  `provenance.py`), `build-hotdata.py`, and `verify-schema.py` must exit 0.
  `data/` is generated - never hand-edit it.
- **After an upgrade**: rebuild, then `python tools/check_numbers.py --fix` and
  `python tools/check_numbers.py` (every number in this file is whitelisted and
  checked against `el.py stats`), `python tools/test_elementor.py`, re-verify
  the demo page with `verify-live.py`, and re-run the evals (`evals/grade.py`,
  results in `evals/RESULTS.md`).
- **Release gate** (`.github/workflows/publish.yml`, mirrored by
  `test_elementor.py`): PHP lint, `el.py stats`, the example pages validate, the
  installer smoke test, and a tarball without build intermediates.
- **Pending gaps** live in `data/pending.csv`; close a row only with a measured
  or documented source.
