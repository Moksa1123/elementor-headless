# Why a setting silently does nothing: site gates, control gates, class controls

Moved out of SKILL.md (2026-11-15). Counts are not written here on purpose:
`el.py stats`, `el.py widgets --requires X` and `el.py widget <name>` print the
current numbers for the shipped data.

## Not every widget exists on every install

The widget surface is a property of the **site**, not of Elementor. The same
Elementor + Pro version registers different widget sets on different machines,
and nothing is broken - the extra ones need something the first machine lacks.
A schema that just lists "N widgets" is not incomplete, it is wrong: ask it for
`woocommerce-product-price` on a site without WooCommerce and it says Elementor
has no such widget.

So every widget carries what it needs, read off its module's own `is_active()`
gate in Elementor's source: `plugin:woocommerce`, `experiment:container`,
`experiment:nested-elements`, `experiment:e_components`, the V4 experiments,
or a WP legacy widget some plugin registers.

```bash
python tools/el.py stats                       # current counts per requirement
python tools/el.py widgets --requires woocommerce
python tools/validate-page.py page.json --have woocommerce   # else it errors
```

Without `--have`, `validate-page.py` **errors** on a widget the target site
cannot have: on that site the `widgetType` does not resolve, the element
vanishes, and nothing warns you.

## Elementor V4 atomic elements are a different data model

`e-heading`, `e-button`, `e-flexbox`, `e-form-*` have no controls. They take a
prop schema with type-tagged values and a separate `styles` array:

```
classic:  "header_size": "h2"
atomic:   "tag": { "$$type": "string", "value": "h2" }
```

`el.py widget e-heading` prints the prop schema. `validate-page.py` refuses
them: this skill models the classic tree.

## A control can be gated four different ways

| Shown by el.py as | What it means |
|---|---|
| `needs:{...}` | the simple `condition` - another setting must have a given value |
| `needs-adv:...` | the advanced `conditions` form - a boolean tree with `and`/`or` and operators (`>`, `!==`, `in`); some controls are gated only this way |
| `needs-value-of:a,b` | not a condition: the control's CSS interpolates `a` and `b`, and Elementor throws away the whole declaration if either is empty |
| `rwd-BROKEN:tablet` | Elementor says the `_tablet` suffix is legal; rendering says it emits nothing. Believe the rendering |

The third is the quiet killer. Set `background_background: "gradient"` plus
`background_gradient_angle`, satisfy every documented condition, and you still
get no gradient - the declaration interpolates `background_color`, which you
never set.

**When you set `X_tablet`, set `_tablet` on everything X depends on too.** If a
control and its dependency are both responsive, Elementor checks the
dependency's tablet value when building the tablet rule.

## Controls that emit a CLASS, not CSS

Many controls act by appending a class to the element wrapper. `el.py` prints
`class:` for those, and there are four ways to get them wrong:

| | |
|---|---|
| the value is remapped | `classes_dictionary` rewrites it first. `icon-box` `position: "top"` is not in the option list and renders `elementor-position-block-start` anyway. `el.py` prints `legacy:top->block-start` |
| the device prefix is a different string | no `_tablet` suffix on a class: `position_tablet` renders `elementor-tablet-position-...`. `el.py` prints `class-rwd:` |
| a switcher stores its `return_value` | not `true`, not always `"yes"`. `hide_tablet: "yes"` renders `elementor-yes` and hides nothing; the value is `"hidden-tablet"`. `el.py` prints `on:'hidden-tablet'` |
| zero must be a string | `"columns": 0` emits nothing; `"columns": "0"` emits `elementor-grid-0` (PHP `empty()` plus a strict `'0' !==` check) |

## Widgets that render nothing on a bare page

`template`, `loop-grid`, `sidebar` and many `wp-widget-*` bridges render no
markup without site context. Place one and you get an invisible element with no
error. `el.py widget <name>` warns you.

Detail on how each of these was found: [extraction-traps.md](extraction-traps.md).
