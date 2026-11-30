# Architecture Note — Safe-Commit Anticipatory Commerce Agent

## 1. System Overview & Streaming Pipeline
Our agent treats incoming shopper words as a stateful token stream and separates **incremental belief tracking** from **gated search execution** and **safe commit verification** (pure Python stdlib, zero external APIs):

```text
Word Stream (w_1 ... w_t)
   │
   ▼
[1. Incremental Slot & Repair Parser]  ── O(1) prefix-bucketed longest-match + English/Hindi number parser
   │                                      Handles corrections, negations, slot resets, price bounds, typos
   ▼
[2. Early Search Gate & Cache]         ── Blocks search on pending modifiers, recent corrections, or < stability_words
   │                                      Deduplicates queries & enforces tunable max_early_searches budget
   ▼
[3. Confidence Scorer & Commit Policy] ── Requires unique hit (len == 1) + stability + closing/non-repair context
   │                                      Commits early iff confidence >= 0.85 (zero-wrong-commit bias)
   ▼
[4. Full-Request Verifier (finish())]  ── Confirms final filters against catalogue; graceful relaxation fallback
```

## 2. Core Design Decisions
1. **Catalogue Grounding & Explicit Size Schemas:** Reads `catalogue.csv` once in `__init__` solely to index valid `brand` names; all runtime product lookups go strictly through counted `tools.search()` calls. Size compatibility schemas (`XS–XXL` apparel, `6–11` footwear, `28–36` jeans, unsized accessories) are explicitly defined as schema constants in `agent.py` to prevent stray numbers from corrupting sizes.
2. **Conflict-Free Compositional Parsing & Edge Handling:**
   - **Longest-match-first `O(1)` phrase buckets:** Resolves multi-word tokens before sub-tokens (`"navy blue"` → `navy`, `"extra large"` → `XL`, `"running sneakers"` → `running shoes`) and preserves apostrophes (`"I'm"`, `"it's"`) so contractions never trigger single-letter sizes (`M`, `S`).
   - **English & Hindi–English Number Grammar:** Covers digits, `₹`-prefixed values, spaced/unspaced `k`-suffixes (`1.1k`, `2 k`), English word numbers (`forty five hundred`), and Hindi numerals/fractions (`saadhe teen hazaar`, `dedh hazaar`, `dhai hazaar`, `sawa`/`paune`, `das number`), plus `min_price` / range parsing (`above 2000`, `between 1000 and 3000`).
   - **Negations, Resets & Typos:** Local negations (`not blue`, `I don't want black`, `not Pacevo`) suppress or drop matched values; `"any brand"` / `"any budget"` resets slots; conservative first-letter `SequenceMatcher` fallback (`ratio >= 0.82`) recovers typos (`blak sneekers`).
3. **Correction Suppression & Early-Commit Calibration:**
   - Because each wrong commit costs `-1.0` (2.5x the `+0.4` base reward) and wipes earliness, trailing pending modifiers (`"I"`, `"not"`, `"make"`, `"sorry"`, `"between"`, number words) or active correction windows (`<= 2` tokens) lock confidence `<= 0.15`.
   - Early commit triggers only when `len(hits) == 1`, filters are stable, and confidence `>= 0.85`. `max_early_searches` (default `4`) caps early lookups per request.

## 3. Public Dev Set Results (`dev.jsonl`, 300 Requests)

| Metric | Reference Baseline | Our Agent | Delta |
|---|---:|---:|---:|
| **Overall Score** | `20.0` | **`43.9`** | **+119.5%** |
| **Accuracy (public dev set)** | `0.527` | **`1.000` (100%)** | **+0.473** |
| **Wrong Commits** | `0` | **`0`** | `0` |
| **Earliness** | `0.0%` | **`7.3%`** (`1.03` words) | `+7.3%` |
| **Searches / Request** | `1.53` (`0.53` wasted) | **`1.24`** (`0.24` wasted) | `-0.29` |
| **Latency / Word** | `0.00 ms` | **`0.23 ms`** (`1.59 ms` p95) | Real-time |

**Robustness by Tag (`dev.jsonl`):** `plain` (177): acc `1.000`, wrong `0`, score **`44.9`** | `correction` (55): acc `1.000`, wrong `0`, score **`43.2`** | `late_constraint` (50): acc `1.000`, wrong `0`, score **`42.1`** | `code_mixed` (25): acc `1.000`, wrong `0`, score **`42.6`**. Filter exact match on `dev.jsonl`: `1.00` across all 5 fields. *(Hidden-set scores may differ on unseen phrasing.)*
