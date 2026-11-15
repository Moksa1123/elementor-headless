# Maintenance: rebuilding data/ and re-verifying

For maintainers. Summarised in SKILL.md's `## Maintenance`; this is the full
procedure (also in the repo's CLAUDE.md, which is not shipped).

## After an Elementor / Pro / WooCommerce upgrade, in order

| Step | Command | Done when |
|---|---|---|
| 1. Four isolated dumps | see "Regenerating data/" below | four JSON files, each from one `wp --skip-plugins=...` process |
| 2. Rebuild tables | `python tools/build-indexes.py iso-woo.json --free-dump iso-woofree.json --gated-dump woocommerce=iso-pro.json --verification data/control-verification.csv --class-verification data/class-verification.csv --out data/` | tables written; `provenance.py` stamps `measured_on` / `trust` |
| 3. Hot index | `python tools/build-hotdata.py` | `data/hotdata.json` shows the new version |
| 4. Drift check | `python tools/verify-schema.py iso-woo.json --free-dump iso-woofree.json` | exit 0; read the drift count, not just the verdict |
| 5. SKILL.md numbers | `python tools/check_numbers.py --fix`, then `python tools/check_numbers.py` | exit 0 |
| 6. Self-test | `python tools/test_elementor.py` | all pass |
| 7. Examples on a live site | `wp eval-file tools/apply-page.php <post_id> examples/demo-page.json`, then `python tools/verify-live.py examples/demo-page.json <public-url>` | PASS |
| 8. Re-sweep (optional, needs a test site) | `sweep-controls.py`, `sweep-classes.py`, `sweep-browser.py` | new verification CSVs; rebuild with them |
| 9. evals | `python evals/grade.py --questions`, answer with / without skill, `python evals/grade.py --with ... --without ... --write` | `evals/RESULTS.md` has a new dated entry |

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
python tools/build-hotdata.py
python tools/verify-schema.py iso-woo.json --free-dump iso-woofree.json   # must exit 0
```

Each dump answers a different question:

| dump | plugins | answers |
|---|---|---|
| `iso-core` | elementor | what Elementor alone ships - the pollution baseline |
| `iso-pro` | + elementor-pro | what Pro adds *without* WooCommerce - the `requires` diff |
| `iso-woofree` | elementor + woocommerce | what is FREE - the per-control tier, and the only thing verify-schema can check against |
| `iso-woo` | + elementor-pro + woocommerce | the full surface - what everything is built from |

**The free dump must hold WooCommerce constant.** `--free-dump` answers exactly one
question - "does this control additionally need *Pro*?" - so the only variable between
it and the main dump may be Pro. Hand it `iso-core` and every WooCommerce widget is
simply absent, and absence reads as "needs Pro": measured on 4.2.4, that is **2,475
spurious tier-wrong failures** against a schema that is fine.

That one fails loudly. The quiet one is the same mistake on the build side:
`build-indexes.py` given `iso-core` labels the 15 `wp-widget-woocommerce_*.wp` controls
Pro when they are free, verify-schema files it as safe-direction drift, and it ships.
Same 4.2.4 dumps, the two builds differ only in `--free-dump`:

| `--free-dump` | failures | drift | Pro-only controls |
|---|---|---|---|
| `iso-core` | 0 | 181 (15 wrongly Pro) | 10,793 |
| `iso-woofree` | 0 | 166 | 10,778 |

`verify-schema.py` has no `--gated-dump` and cannot be given one: a single free dump is
its whole definition of free. That is why the *build* needs four dumps while the *check*
uses exactly two of them.

`--skip-plugins` affects only that one CLI process, so all four are safe against a
production site. Without `--free-dump`, `build-indexes.py` marks every control
`tier: unknown` rather than guessing, and that is the correct behaviour: leave it
that way.

`build-indexes.py` does not write `data/hotdata.json` - run `build-hotdata.py` after it
or the query path keeps serving the previous version's surface. It exits non-zero
without `tiktoken`; that is the token report at the very end, after the file is already
written.

**Themes pollute it too.** `--skip-plugins` leaves the active theme loaded: the
4.2.4 build carries `section.blocksy_stretch_section`, injected by the Blocksy
theme (open in `data/pending.csv`). Add WP-CLI's `--skip-themes` to every dump,
or extract on a default theme.

**Extracting on a site with its other plugins loaded pollutes the schema.** Rank Math
injects `rank_math_add_faq_schema` into `accordion`; Unlimited Elements injects
`uc_background_*` into the container. The schema shipped both, as if they were
Elementor's. Isolate the plugins or the data is about your site, not about Elementor.

The 4.2.1 schema shipped six of these and nobody noticed, because a polluted widget
looks exactly like a real one: `wp-widget-ez_toc_widget_sticky`, `wp-widget-ezw_tco`,
`wp-widget-members-widget-login`, `wp-widget-members-widget-users`,
`wp-widget-nextend_social_login`, `wp-widget-wpforms-widget` - four unrelated plugins
on the extraction host. The 4.2.4 rebuild removed all six, which is why its widget
count went *down* (179 -> 173) across an Elementor upgrade. A shrinking count after a
properly isolated extraction is the expected shape of this fix, not a regression.

**And extract from a site that has WooCommerce.** Without it, Elementor Pro's
`woocommerce` module does not load, its 29 widgets do not exist, and the schema will
confidently tell people Elementor has no `woocommerce-product-price`. Trap 10.

The two `--*-verification` files are what let the RENDERED result override
Elementor's own metadata (`responsive_broken`, `class_verified`, `renders_bare`).
Without them the schema falls back to what Elementor claims, which is wrong in at
least 9 + 29 known places.

`build-indexes.py` refuses a dump taken with control optimisation on. Do not
"fix" that by loosening the check.

### The ordering rule

**Anything measured PER WIDGET is stamped onto controls AFTER `compute_common()`,
never before.** A shared control stays in the common set only while it is
byte-identical across all participating widgets. Stamp a per-widget measurement on it first
and the set shatters — 210 shared controls became 192, and the schema grew half a
megabyte. This has now happened with `tier` and again with `class_verified`. It will
happen a third time to whoever ignores this paragraph.

`extract-elementor-schema.php` has **three canaries** that abort rather than emit
degraded data (control stack intact / `container.padding` responsive /
`icon-box.position` keeps its per-device prefix and its `classes_dictionary`). Do
not weaken them to make a build pass.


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

If you change `examples/demo-page.json`, re-verify it end to end — apply it, then
run **`verify-live.py` against the public URL**. It is the repo's proof that the data
is real; a demo that renders wrong is worse than no demo.

```bash
python tools/verify-live.py examples/demo-page.json https://<the-demo-page-url>/
```

(The demo page lives on the maintainer's site; its URL is deliberately not
published anywhere in this repo.)

Prefer `verify-live.py` over `verify-render.py` for the demo. `verify-render.py`
reads one CSS file you hand it off the disk, and a page's styling is spread across
several (the Kit's globals live in a different file from the page's own). The live
check reads what the page actually links, through the cache, which is the only
definition of "it works" a visitor would recognise.

