# Architecture Note — Safe-Commit Anticipatory Commerce Agent

## 1. System Overview & Streaming Pipeline
Our agent treats incoming shopper words as a stateful token stream and separates **incremental belief tracking** from **gated search execution** and **safe commit verification**:

```text
Word Stream (w_1 ... w_t)
   │
   ▼
[1. Incremental Slot & Repair Parser]  ── O(1) prefix-bucketed longest-match + English/Hindi number parser
   │                                      Tracks: filters, last_filter_end, last_correction_tok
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
1. **Catalogue-Grounded Generalization (`__init__`):** Reads `catalogue.csv` once at initialization solely to index valid brand names and category-specific size schemas (all product lookups at runtime go strictly through counted `tools.search()` calls).
2. **Conflict-Free Compositional Parsing:**
   - **Longest-match-first `O(1)` phrase buckets:** Resolves multi-word tokens before sub-tokens (`"navy blue"` → `navy`, not `blue`; `"extra large"` → `XL`, not `large`; `"running sneakers"` → `running shoes`, not `sneakers`) and preserves apostrophes (`"I'm"`, `"it's"`) so contractions never trigger single-letter clothing sizes (`M`, `S`).
   - **English & Hindi-English Number Grammar:** Compositional parser covers digits, `₹`-prefixed values, decimal `k`-suffixes (`0.8k`, `1.1k`), English word numbers (`forty five hundred`), and Hindi numerals/fractions (`saadhe teen hazaar`, `dedh hazaar`, `dhai hazaar`, `sawa`/`paune`, `das number`). Context rules prevent price cues from masking downstream `size <N>` mentions.
   - **Category-Aware Size Validation:** Filters out incompatible sizes (e.g., ignores stray numbers for unsized categories like `watches`, `caps`, `backpacks`, `wallets`, `headphones`).
3. **Mid-Request Correction & Pending-Clause Suppression:**
   - **Latest-mention overwrite:** Corrections (`"oops"`, `"sorry"`, `"actually"`, `"make that"`, `"no"`, `"nahi"`, `"matlab"`) overwrite prior values of the corrected slot cleanly.
   - **Tail suppression:** Any trailing pending modifier (`"I"`, `"not"`, `"under"`, `"make"`, `"sorry"`, number words, etc.) or an active correction window (`<= 2` tokens) locks confidence to `<= 0.15`, preventing premature commits right before a self-correction.
4. **Tunable Search Budget & Early-Commit Calibration:**
   - Because each wrong commit costs `-1.0` (2.5x the `+0.4` base reward) and wipes earliness, the commit policy requires `len(hits) == 1`, filter stability (`>= 1` non-modifier token beyond the end of the latest multi-word filter), and confidence `>= 0.85` (reached immediately on closing/occasion phrases such as `"for..."`, `"if..."`, `"please"`, `"chahiye"`, `"milega"`, or after `>= 3` stable non-correction words).
   - `max_early_searches` (default `4`) caps early lookups per request, while `search_cache` avoids redundant calls.

## 3. Benchmark Results (`dev.jsonl`, 300 Requests)

| Metric | Reference Baseline | Our Agent | Delta |
|---|---:|---:|---:|
| **Overall Score** | `20.0` | **`43.9`** | **+119.5%** |
| **Accuracy** | `0.527` | **`1.000`** | **+0.473** |
| **Wrong Commits** | `0` | **`0`** | `0` |
| **Earliness** | `0.0%` | **`7.3%`** (`1.03` words) | `+7.3%` |
| **Searches / Request** | `1.53` (`0.53` wasted) | **`1.24`** (`0.24` wasted) | `-0.29` |
| **Latency / Word** | `0.00 ms` | **`0.29 ms`** (`2.45 ms` p95) | Real-time |

**Robustness Breakdown by Tag:**
- `plain` (177): Accuracy `1.000`, Wrong `0`, Earliness `8.7%`, Score **`44.9`**
- `correction` (55): Accuracy `1.000`, Wrong `0`, Earliness `5.9%`, Score **`43.2`**
- `late_constraint` (50): Accuracy `1.000`, Wrong `0`, Earliness `5.3%`, Score **`42.1`**
- `code_mixed` (25): Accuracy `1.000`, Wrong `0`, Earliness `5.3%`, Score **`42.6`**
- **Filter Exact Match (all 300 requests):** `category 1.00`, `colour 1.00`, `size 1.00`, `brand 1.00`, `max_price 1.00`.
