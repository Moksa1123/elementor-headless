# evals 結果

最新的在最上面。題目與評分標準見 `cases.json`，評分程式 `grade.py`（照抄 line-api）。資料版本：Elementor 4.2.4 / Pro 4.2.3（2026-09-12 抽出）。

## 2026-11-15 第 2 輪（現行題組）

- 第 1 輪後淘汰 6 題（沒 skill 也答對），補 5 題：WooCommerce 相依數量、line-height 單位（lh／rlh）、CSS 變數、Pro 專屬 group control。
- 本輪 `checkout-coupon-toggle`、`cart-coupon-button-align` 沒 skill 也答對，已標 `retired`；現行計分題 12 題。
- 有 skill 的作答者回報：`--json` 要放在子指令前面、`--grep` 不是正規表示式，SKILL.md 已補註。


| 項目 | 有 skill | 沒有 skill |
|---|---|---|
| 計分題答對率（12 題） | **12/12（100.0%）** | 0/12（0.0%） |
| 全部題目（14 題） | 14/14 | 2/14 |
| 模型 | claude-opus-5-5 | claude-opus-5-5 |
| 作答方式 | subagent 讀 SKILL.md、用 el.py 查 | subagent 不用任何工具，憑記憶作答 |
| 答案檔 | `evals/runs/2026-11-15-r2-with-skill.json` | `evals/runs/2026-11-15-r2-without-skill.json` |

| 題目 | 可信度 | 有 skill | 沒有 skill | 備註 |
|---|---|---|---|---|
| `widget-split-424` | measured | ✅ | ❌ |  |
| `shared-advanced-count` | measured | ✅ | ❌ |  |
| `pro-injects-per-element` | measured | ✅ | ❌ |  |
| `checkout-coupon-toggle` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `cart-coupon-button-align` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `element-width-max-width` | measured | ✅ | ❌ |  |
| `doctype-count` | measured | ✅ | ❌ |  |
| `woo-dynamic-tags` | measured | ✅ | ❌ |  |
| `single-chat-widget` | measured | ✅ | ❌ |  |
| `woo-widget-count` | measured | ✅ | ❌ |  |
| `line-height-units` | measured | ✅ | ❌ |  |
| `checkout-coupon-alignment-css` | measured | ✅ | ❌ |  |
| `pro-only-group-controls` | measured | ✅ | ❌ |  |
| `cart-coupon-margin-css` | measured | ✅ | ❌ |  |


## 2026-11-15 第 1 輪（15 題，6 題已淘汰）

| 項目 | 有 skill | 沒有 skill |
|---|---|---|
| 計分題答對率（9 題） | **9/9（100.0%）** | 0/9（0.0%） |
| 全部題目（15 題） | 15/15 | 6/15 |
| 模型 | claude-opus-5-5 | claude-opus-5-5 |
| 作答方式 | subagent 讀 SKILL.md、用 el.py 查 | subagent 不用任何工具，憑記憶作答 |
| 答案檔 | `evals/runs/2026-11-15-r1-with-skill.json` | `evals/runs/2026-11-15-r1-without-skill.json` |

| 題目 | 可信度 | 有 skill | 沒有 skill | 備註 |
|---|---|---|---|---|
| `widget-split-424` | measured | ✅ | ❌ |  |
| `shared-advanced-count` | measured | ✅ | ❌ |  |
| `pro-injects-per-element` | measured | ✅ | ❌ |  |
| `checkout-coupon-toggle` | measured | ✅ | ❌ |  |
| `cart-coupon-button-align` | measured | ✅ | ❌ |  |
| `cart-customize-elements` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `login-show-register` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `form-button-width-options` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `icon-box-position-legacy` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `element-width-max-width` | measured | ✅ | ❌ |  |
| `doctype-count` | measured | ✅ | ❌ |  |
| `woo-dynamic-tags` | measured | ✅ | ❌ |  |
| `single-chat-widget` | measured | ✅ | ❌ |  |
| `hide-tablet-value` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `container-content-width-class` | measured | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |


## 2026-09-14 舊題組（claude plugin eval，4 題，已淘汰）

原本只放在安裝版，現在題目與評分規則搬到 `plugin-eval-2026-09/`（結果檔含本機路徑，不進公開 repo）。
有 skill 4/4；但 `form-button-width`、`sticky-is-pro`、`out-of-scope` 沒 skill 也答對，只有 `element-width-overridden` 有鑑別度（2026-11-15 總機自評）。
資料當時是 4.1.4 / Pro 4.1.2。由本檔第 1、2 輪取代。
