# Abstract — Safe-Commit Anticipatory Commerce Agent

**Challenge:** AgentX Challenge 1 (Anticipatory Commerce)

## Problem & Impact
Conventional shopping assistants wait until a shopper finishes typing before querying the catalogue, adding avoidable search latency and missing opportunities to surface high-confidence products mid-stream. However, naive early guessing is risky: shoppers frequently add late constraints or self-correct mid-sentence (*"black, oops, grey"*, *"size 8, sorry, I meant UK 9"*), where a wrong early commit severely degrades user trust and carries a `-1.0` scoring penalty. Our solution achieves **100% accuracy on the public dev set (`1.000` vs. `0.527` baseline)** with **zero wrong commits (`0 / 300`)**, raising the overall dev score by **+119.5% (`43.9` vs. `20.0`)** while querying the catalogue an average of only **`1.24` times per request** (`0.24` wasted searches); hidden-set accuracy may differ on unseen wording.

## Innovation
Instead of invoking expensive external LLM calls on every incoming token, we build a **two-stage deterministic streaming pipeline** using pure Python standard library:
1. **Incremental Compositional Slot & Repair Parser:** Processes English and Hindi–English code-mixed streams word-by-word using an `O(1)` first-token phrase index, resolving multi-word compounds longest-match-first (`navy blue` before `blue`, `extra small` before `small`, `running sneakers` before `sneakers`), compositional English/Hindi numbers (`forty five hundred`, `1.5 k`, `saadhe teen hazaar`, `dedh hazaar`), explicit negations and slot resets (`not blue`, `I don't want black`, `any brand`, `any budget`), price ranges (`above 2000`, `between 1000 and 3000`), conservative typo recovery (`blak sneekers`), and category-constrained size validation (`6–11` for footwear, `28–36` for jeans, `XS–XXL` for apparel, none for accessories). Mid-request corrections overwrite prior slot values via latest-mention updates while triggering a suppression window.
2. **Stability-Gated Confidence & Search Budget Policy:** Catalogue lookups are gated behind filter stability and pending-modifier checks (suppressing incomplete clauses like `"not more than"`, `"I"`, `"sorry"`, `"make that"`), enforced with a configurable `max_early_searches` cap. The agent commits early only when a query pins down a **single unique product** (`len(hits) == 1`) and confidence crosses a calibrated threshold (`0.85`), backed by full-request verification and fallback relaxation in `finish()`.

## Build Summary & Cost Estimate
Built in **pure Python standard library** with zero external runtime dependencies (`agent.py`, `demo.py`, `test_agent.py`) and no external LLM or Rezolve Labs APIs. On the 300-request public `dev.jsonl` benchmark, the agent achieves:
- **Accuracy (public dev set):** `1.000` (`1.000` on `plain`, `correction`, `late_constraint`, and `code_mixed`).
- **Wrong Commits:** `0` across all `300` requests.
- **Earliness:** `1.03` words early on average (`7.3%` vs. `16.3%` oracle ceiling), with `1.24` searches/request.
- **Latency & Cost:** **`0.23 ms/word`** average (`1.59 ms` p95) on a single CPU core and **`$0.00` inference/API cost**. At scale (**1 million shopping sessions/day**, ~15 words each = 15M token events), CPU compute is under **~1.0 CPU-hour/day (~$0.05/day)**—orders of magnitude cheaper and ~1,000x faster per word than streaming LLM-per-token agents.
