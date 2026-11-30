# 3-Minute Demo Video & Submission Checklist

## 1. Pre-11:59 PM IST Submission Checklist
Upload these files into **one Google Drive folder** and have the **Team Leader** paste the folder link into `Submission Link` on `techfest.org`:
1. **Abstract (≤500 words):** [ABSTRACT.md](ABSTRACT.md) *(export to PDF/Google Doc if preferred, or include both `.md` and `.pdf`)*
2. **1-page Architecture Note:** [ARCHITECTURE.pdf](ARCHITECTURE.pdf) *(and [ARCHITECTURE.md](ARCHITECTURE.md))*
3. **Code Repository + Public Dev Outputs:**
   - GitHub repo link (`https://github.com/anxj-xe/AgentX`)
   - `dev_results.jsonl` (generated via `python evaluate.py --agent agent.py --log dev_results.jsonl`)
4. **3-Minute Demo Video** (record screen + mic using OBS / Windows Game Bar `Win+G` / Loom)

---

## 2. 3-Minute Demo Video Script (Exact Commands to Run)

- **0:00–0:30 — Problem & Approach:**
  - Explain Anticipatory Commerce: shopping words arrive one-by-one; the starter baseline waits until the end (`0.527` accuracy, `20.0` score).
  - Show `ARCHITECTURE.pdf`: Incremental English/Hinglish Parser → Search Gate → Safe Confidence Commit (`0` wrong commits) → Full-Request Verifier (pure Python stdlib, no external LLM or Rezolve Labs APIs).
- **0:30–1:45 — Live Streaming Demo:**
  Run:
  ```powershell
  python demo.py --delay 0.12
  ```
  Point out all 4 live scenarios as words stream:
  1. **Early Commit:** Commits to `P0086` at word 15/18 (`3` words early) with only `1` search.
  2. **Mid-Request Correction:** Holds back at `"size 8 UK."`, sees `"sorry, I meant UK 9"`, updates `size='9'`, and commits cleanly at word 18/20 (`2` words early) to `P0106` with **zero wrong commits**.
  3. **Late Constraint:** Waits safely until `"blue"` arrives at the end and picks `P0348`.
  4. **Hindi–English Code-Mixed:** Resolves `"kaala"` → `black`, `"saadhe teen hazaar"` → `3500`, `"M size"` → `M`, returning `P0732` cleanly in `1` search on the final word (`12/12`, `0` words early).
- **1:45–2:35 — Benchmark & Edge-Case Tests (`evaluate.py` + `test_agent.py`):**
  Run:
  ```powershell
  python evaluate.py --agent agent.py --log dev_results.jsonl
  python test_agent.py
  ```
  Highlight: **`100%` accuracy (`1.000` vs `0.527` baseline) on the public dev set**, **`0` wrong commits**, **`43.9` score vs `20.0`**, **`1.24` searches/request**, **`0.23 ms/word` latency**, `$0` API cost, and all `8/8` unit tests passing (including negations, price ranges, spaced `k`, and typo recovery).
- **2:35–3:00 — Cost, Scale & Wrap-up:**
  - Mention pure-stdlib footprint, configurable `max_early_searches`, ~$0.05/day per 1M sessions at `0.23 ms/word`, and readiness for hidden-set evaluation.
