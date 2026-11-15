# Verification evidence: what was rendered, and on which version

Moved out of SKILL.md (2026-11-15) so SKILL.md stays a workflow document. The
numbers here are **historical measurements** and are dated: they are not
recomputed when `data/` is rebuilt.

## Which version each measurement ran on

| Measurement | Ran on | When | Per-row file |
|---|---|---|---|
| CSS render sweep (`sweep-controls.py`) | Elementor 4.1.4 / Pro 4.1.2 | 2026-07-12 | `data/control-verification.csv` |
| Wrapper-class sweep (`sweep-classes.py`) | Elementor 4.1.4 / Pro 4.1.2 | 2026-07-12 | `data/class-verification.csv` |
| Browser computed-style sweep (`sweep-browser.py`) | Elementor 4.1.4 / Pro 4.1.2 | 2026-07-12 | `data/browser-verification*.csv` |
| Widget functional sweep (`sweep-widgets.py`) | Elementor 4.1.4 / Pro 4.1.2, two sites | 2026-07-12 | `data/widget-verification.csv` |
| Hover sweep (`sweep-hover.py`) | Elementor 4.1.4 / Pro 4.1.2 | 2026-07-13 | `data/hover-verification.csv` |
| Schema extraction (the surface itself) | Elementor 4.2.4 / Pro 4.2.3 | 2026-09-12 | `data/elementor-schema.json`, `el.py stats` |

The 4.2.4 build folds the 4.1.4 sweep results back in through
`--verification` / `--class-verification`. A control that is new in 4.2.x has
no row in those files and therefore no rendered verdict; `el.py` shows no
`verified` mark for it. Re-sweeping on 4.2.x is an open item in
`data/pending.csv`.

## The sweeps (4.1.4 / Pro 4.1.2)

Every control got a value unique to it, was written into a real page, compiled
by Elementor, and asserted against what came out. A pass means *that* control
produced *that* value.

```
CSS      25,259 CSS-driving controls   99.4% swept, 0 failures   (the delivered stylesheet)
CLASS     3,308 wrapper-class controls 99.8% swept, 0 failures   (the delivered HTML)
BROWSER  32,261 computed-style probes  6,177 verified in Chromium (getComputedStyle on
                                       the node each rule targets, on the public URL)
WIDGETS  168 of 168 placeable widgets  functionally rendered, ONE PER PAGE, across two
                                       live sites: content markers echoed, element
                                       screenshot, 3 viewports, JS errors attributed
INTERACT 5/5 behaviours pass           tabs switch, accordions open, toggles toggle,
                                       carousels advance - real pointer events
HOVER    3,882 :hover probes           hovered with a real pointer: 297 verified by
                                       value; overrides are all same-element seed
                                       collisions, disclosed per-row in the CSV
```

Widgets: 126 rendered with content or markers, 38 correctly empty without site
context (cart/checkout/loop widgets on a bare page), 4 context-dependent, 0
broken. V4 atomic widgets are a different data model and excluded by design.

The 157 CSS controls for which no test could be synthesised are labelled
`skipped`, not counted as passes; the CSVs are per-control, so any gap is
visible rather than averaged away.

## The one systemic override the browser pass found

`_element_width` / `_element_custom_width` compile a `max-width` that
Elementor's own `frontend.css` overrides on every widget directly inside a
container: `.elementor.elementor .e-con > .elementor-widget { max-width: 100% }`
is specificity (0,4,0); the post-CSS rule is (0,3,0). The width still applies
through `--container-widget-width`; the max-width is dead. 242 of 292
browser-detected overrides are this one fact.

## Where Elementor's own metadata was wrong

The rendered result wins: controls that advertise a responsive breakpoint they
never emit are marked `rwd-BROKEN`, and widgets that render no markup on a bare
page are marked as such. `el.py widget <name>` prints both.

## Live proof

`examples/demo-page.json` was built headlessly, published, and passed
`verify-live.py` at three viewports without being opened in the editor:

```
elements delivered      : 8/8
CSS properties delivered: 94  (across 46 settings)
  value-exact           : 43
  property only         : 3  (Elementor rewrites the value; the sweep already proved which)
wrapper-class assertions: 17 passed
not assertable          : 24 settings drive neither CSS nor a class
PASS
```

The demo page URL is deliberately not published.
