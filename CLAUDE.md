# Project instructions for AI assistants

本專案總機：elementor-headless 總機，守則在 總機/總機規則.md；工作 session 交辦與健康由它管。

Read by Claude Code, Cursor and other agents when they open this repository. It
supplements `SKILL.md` (the user-facing contract) with conventions for editing the
skill itself.

## Identity

- Project: `elementor-headless`
- Maintainer: **moksa** ([moksaweb.com](https://moksaweb.com)) · MIT
- Purpose: build and modify Elementor pages entirely through `_elementor_data` —
  headless, no visual editor.
- **Not** a site health-check, plugin-audit or media-cleanup tool. That was tried
  once in this project's history and deliberately removed. Keep it out.
- Sibling: [rankmath-seo-wp](https://github.com/moksa1123/rankmath-seo-wp) — same
  multi-platform install architecture.

## Layout

```
SKILL.md                     the contract, auto-loaded by agents
README.md (+ zh-TW/ja/ko)    entry point
data/                        generated. NEVER hand-edit.
references/                  long-form docs
tools/                       extract -> build -> query -> validate -> apply -> verify
examples/demo-page.json      the published proof page
assets/diagrams/             architecture.svg
assets/templates/platforms/  per-platform install configs
```

## The rule this whole project exists to enforce

**Nothing about Elementor gets written from memory. It gets measured.**

Elementor does not validate `_elementor_data`. It stores whatever you give it and
renders what it understands. Every mistake is therefore silent, which means a
confident guess and a correct answer are indistinguishable until a human notices
the padding never applied. So: no claim about a control name, a value shape, an
option, a unit, or a Free/Pro boundary goes into this repo unless it came out of
an extraction or a verifier.

This repo has shipped wrong data every time it reasoned instead of measuring (the
cases: [docs/claude-details.md](docs/claude-details.md#why-measuring-what-shipped-wrong)).

- Read `references/extraction-traps.md` before touching the extractor.
- Watch verify-schema's drift count, not just the verdict.
- **A verifier only finds bugs in the channel it reads.** Before adding a "verified"
  claim anywhere, ask what artefact it was read out of, and what an identical bug in
  a different artefact would look like.

## Regenerating data/

`data/` is generated output. Do not hand-edit it.

**Four dumps, and every other plugin switched off.** Not two, not three, and not on a
site with its plugins running:

```bash
# build the skip-list: everything active EXCEPT the ones whose surface you want
ALL=$(wp plugin list --field=name --status=active)

wp --skip-plugins="<all but elementor>"                           eval-file tools/extract-elementor-schema.php core+pro > iso-core.json
wp --skip-plugins="<all but elementor,elementor-pro>"             eval-file tools/extract-elementor-schema.php core+pro > iso-pro.json
wp --skip-plugins="<all but elementor,woocommerce>"               eval-file tools/extract-elementor-schema.php core+pro > iso-woofree.json
wp --skip-plugins="<all but elementor,elementor-pro,woocommerce>" eval-file tools/extract-elementor-schema.php core+pro > iso-woo.json

python tools/build-indexes.py iso-woo.json \
    --free-dump   iso-woofree.json \
    --gated-dump  woocommerce=iso-pro.json \
    --verification data/control-verification.csv \
    --class-verification data/class-verification.csv --out data/
python tools/scrub-site-data.py      # drop the theme's controls and the site's own values
python tools/build-hotdata.py
python tools/verify-schema.py iso-woo.json --free-dump iso-woofree.json   # must exit 0
```

Why each dump and each step, with the measured failures: [docs/claude-details.md](docs/claude-details.md#regenerating-data-why-each-step).

- `--free-dump` is always `iso-woofree` (WooCommerce held constant), never `iso-core`.
- `verify-schema.py` takes exactly two dumps (main + free); it has no `--gated-dump`.
- Without `--free-dump`, leave `tier: unknown` as is; never guess.
- Run `build-hotdata.py` after `build-indexes.py`.
- Isolate every other plugin (`--skip-plugins`); a widget count that shrinks after
  isolation is the fix, not a regression.
- Extract from a site that has WooCommerce (trap 10).
- Always pass both `--*-verification` files; the rendered result overrides
  Elementor's metadata.
- `build-indexes.py` refuses a dump taken with control optimisation on. Do not
  loosen that check.

### The ordering rule

**Anything measured PER WIDGET is stamped onto controls AFTER `compute_common()`,
never before**, or the shared-control set shatters. `extract-elementor-schema.php`
has **three canaries** that abort rather than emit degraded data; do not weaken them
to make a build pass. Details: [docs/claude-details.md](docs/claude-details.md#the-ordering-rule-and-the-canaries).

## Free vs Pro

Every architecture note, code sample and comment must state explicitly which
features, APIs and parameters are **Elementor Pro only**. Never let Free and Pro
blur together — that is the skill's headline promise.

Never infer a tier from how advanced a feature looks. The tier comes from the
Free-vs-Pro diff, full stop. Note the semantics: a *control's* tier answers
"assuming I can use this widget at all, does this control additionally need Pro?"
On a widget that is itself Pro that question is circular, so per-control tier there
carries no information and is not checked.

## wp eval-file takes positional args only

No `--` separator, no `--flag=value`. WP-CLI intercepts any `--foo=bar` token as
one of its own global parameters and errors out before your script runs.

```bash
wp eval-file tools/apply-page.php 123 page.json        # yes
wp eval-file tools/apply-page.php --post-id=123        # no - WP-CLI eats the flag
wp --skip-plugins=elementor-pro eval-file tools/…      # fine: a real WP-CLI global
```

## Local checks before committing

```bash
for f in tools/*.php; do php -l "$f"; done
python tools/el.py stats
python tools/validate-page.py examples/demo-page.json --target free   # must be clean
python tools/benchmark-tokens.py --elementor-src /path/to/plugins/elementor
```

Anything generated for the SERVER (`RUN.sh`, `render.php`) must be written with
`newline="\n"`. Python's `write_text()` on Windows emits CRLF, and bash reads
`set -u\r` as an invalid option.

Any change to the extractor must be run against a live WordPress + Elementor at
least once. `php -l` only proves it parses.

If you change `examples/demo-page.json`, apply it and run **`verify-live.py` against
the public URL** (not `verify-render.py`). Never publish the demo URL in this repo.
Details: [docs/claude-details.md](docs/claude-details.md#the-demo-page).

## Sanitisation

This is published publicly and distilled from a real client's site. Never commit
real SSH hosts, IPs, usernames, key filenames, managed-WP paths, personal Windows
paths, client names, or template/post IDs presented as if universal. Use
placeholders: `user@your-wp-host.example.com`, `/path/to/wordpress`,
`<template_id>`.

The schema picks up the extraction site's own values and the active theme's
controls (`--skip-plugins` does not isolate the theme). Run
`tools/scrub-site-data.py` after every build; `test_elementor.py` fails if any come
back; extend its rules when an extraction host brings a new one. Do not reintroduce
the demo page URL. Details: [docs/claude-details.md](docs/claude-details.md#sanitisation-what-the-extraction-site-leaks).

## Adding a platform config

Verify the current convention independently — do not copy it from another skill or
from memory. 3 of 8 platforms drifted in six weeks the last time this was checked
(`references/multiplatform-install-verification.md`). Set `verifiedAsOf`, and write
a `verificationNote` if any doubt remains.

## Style

- English in code, comments and identifiers.
- Markdown: ATX headings, LF endings, no trailing whitespace.
- PHP: WordPress core conventions (tabs) — these run inside WP-CLI's bootstrap.
- Python: PEP 8, stdlib only. `tiktoken` is the single exception and it is needed
  only by `benchmark-tokens.py`.
- No emoji.

## Session habits

- Context at 200k: write progress to a file, then `/compact`. At 300k, 15+ compactions
  or a 150MB log: write a handoff and start a fresh session.
- Unrelated work: `/clear` first.
- Only kill processes whose PID you recorded yourself; never close other terminals.
- Deletions go to the Recycle Bin, never permanent.
