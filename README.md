# Anticipatory Commerce Agent (Techfest IIT Bombay 2026–27 — AgentX Challenge 1)

A real-time streaming shopping agent built in **pure Python standard library** (Python 3.9+, zero external dependencies, **$0** inference/API cost; no external LLM APIs or Rezolve Labs services used). As requests arrive one word at a time, the agent predicts filters (`category`, `colour`, `size`, `brand`, `max_price`, `min_price`), gates catalogue lookups to minimize wasted searches, and commits early only when a single SKU is safely pinned down.

## Results on Public Dev Set (`dev.jsonl`, 300 Requests)

| Metric | Reference Baseline | Our Agent (`agent.py`) |
|---|---:|---:|
| **Score** | `20.0` | **`43.9`** |
| **Accuracy (public dev set)** | `0.527` | **`1.000` (100%)** |
| **Wrong Commits (of 300)** | `0` | **`0`** |
| **Earliness** | `0.0%` (`0.00` words) | **`7.3%` (`1.03` words)** |
| **Searches / Request** | `1.53` (`0.53` wasted) | **`1.24` (`0.24` wasted)** |
| **Latency / Word** | `0.00 ms` | **`0.23 ms`** (`1.59 ms` p95) |

*Note: Metrics above are on the 300-request public `dev.jsonl`; hidden-set performance may differ on unseen phrasing.*

**Tag Breakdown (`dev.jsonl`):**
* `plain` (`177`): accuracy `1.000`, wrong `0`, earliness `8.7%`, score **`44.9`**
* `correction` (`55`): accuracy `1.000`, wrong `0`, earliness `5.9%`, score **`43.2`**
* `late_constraint` (`50`): accuracy `1.000`, wrong `0`, earliness `5.3%`, score **`42.1`**
* `code_mixed` (`25`): accuracy `1.000`, wrong `0`, earliness `5.3%`, score **`42.6`**

## Approach
1. **Incremental Compositional Parser ([agent.py](agent.py)):**
   * `O(1)` first-token phrase buckets ordered longest-match-first (`navy blue` before `blue`, `extra large` before `large`, `running sneakers` before `sneakers`) + apostrophe preservation (`I'm`, `it's`).
   * English & Hindi–English synonym and compositional number grammar (`forty five hundred`, `1.5 k`, `saadhe teen hazaar`, `dedh hazaar`, `sawa`/`paune`, `das number`).
   * Negation & slot resets (`not blue`, `I don't want black`, `any brand`, `any budget is fine`), price bounds (`above 2000`, `between 1000 and 3000`), and conservative typo fallback (`blak sneekers`).
   * Mid-request corrections overwrite prior slot values via latest-mention tracking while locking early commits during repair windows.
2. **Search Gate & Tunable Search Budget:** Delays early `tools.search()` calls until filters stabilize past pending modifiers and enforces a configurable `max_early_searches` cap (default `4`).
3. **Zero-Wrong-Commit Confidence Gate & Verifier:** Commits early only when `len(hits) == 1` and confidence `>= 0.85` (reached immediately upon closing/occasion cues or after `>= 3` stable tokens), then re-verifies the final request in `finish()`.

## Quick Start

```powershell
# Run full benchmark against reference baseline and save per-request logs
python evaluate.py --agent agent.py --log dev_results.jsonl

# Run unit tests (negations, price ranges, Hinglish fractions, typos, search budget)
python test_agent.py

# Stream curated demo scenarios word-by-word
python demo.py --delay 0.12

# Stream a custom query
python demo.py "black Pacevo running shoes size 9 under 4k if you have it"
```

## Repository Contents
* `agent.py` — Streaming anticipatory commerce `Agent`
* `demo.py` — Word-by-word CLI streaming visualizer
* `test_agent.py` — Unit tests for edge cases and unseen paraphrases
* `evaluate.py`, `search.py`, `catalogue.csv`, `dev.jsonl` — Competition harness and public dev dataset
* `dev_results.jsonl` — Logged benchmark outputs on `dev.jsonl`
* `ABSTRACT.md`, `ARCHITECTURE.md`, `ARCHITECTURE.pdf`, `DEMO_GUIDE.md` — Round 1 submission documents
