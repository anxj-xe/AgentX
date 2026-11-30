"""Interactive / scripted word-by-word demo for Anticipatory Commerce (AgentX Challenge 1).

Usage:
    python demo.py                        # run curated showcase scenarios
    python demo.py "black Pacevo ..."     # stream a custom request word-by-word
    python demo.py --interactive          # type or stream words interactively
"""
import argparse
import time
from agent import Agent
from evaluate import Tools
from search import search


SHOWCASE = [
    (
        "1. Early Commit (Plain Request)",
        "hi, I want Loomsy navy blue casual sneakers within forty five hundred, size 7 if you have it",
    ),
    (
        "2. Mid-Request Correction (Zero Wrong Commits)",
        "I'd like Kudova sneakers below 3500 rupees, in navy, size 8 UK. sorry, I meant UK 9 for my dad",
    ),
    (
        "3. Late Constraint",
        "can you find me shirt budget 2,000, extra large, oh, and in blue",
    ),
    (
        "4. Hindi-English Code-Mixed",
        "mujhe like kaala Urbanyx jacket budget saadhe teen hazaar, M size milega?",
    ),
]


def stream_request(title, text, delay=0.12, max_early_searches=4):
    print(f"\n{'=' * 72}")
    print(f"SCENARIO: {title}")
    print(f"FULL TEXT: \"{text}\"")
    print(f"{'-' * 72}")

    tools = Tools()
    agent = Agent(tools, max_early_searches=max_early_searches)
    agent.start("demo")
    words = text.split()
    committed_at = None

    for idx, word in enumerate(words, 1):
        out = agent.observe(word) or {}
        filters = out.get("filters", {})
        conf = out.get("confidence", 0.0)
        commit = out.get("commit")
        status = f"COMMIT -> {commit}" if commit else ("committed" if committed_at else "wait")
        if commit and committed_at is None:
            committed_at = (idx, commit)
        print(
            f"  [{idx:02d}/{len(words):02d}] {word:16s} | searches={tools.searches} "
            f"| conf={conf:.2f} | {status:16s} | filters={filters}"
        )
        if delay > 0:
            time.sleep(delay)

    final_id = agent.finish() or (committed_at[1] if committed_at else None)
    # Direct search() below is for demo display only (printing title/price);
    # Agent itself looks up products strictly via counted tools.search() calls.
    product = next((p for p in search("", {}, k=2000) if p["product_id"] == final_id), None)
    print(f"{'-' * 72}")
    if committed_at:
        early = len(words) - committed_at[0]
        if early > 0:
            print(f"  Early commit at word {committed_at[0]}/{len(words)} ({early} words early): {committed_at[1]}")
        else:
            print(f"  Committed on final word {committed_at[0]}/{len(words)}: {committed_at[1]}")
    else:
        print("  Waited safely for full request before committing.")
    if product:
        print(
            f"  Final verified product: {product['product_id']} | {product['title']} "
            f"| size={product['size'] or 'N/A'} | Rs.{product['price']}"
        )
    else:
        print(f"  Final verified product: {final_id}")
    print(f"  Total searches used: {tools.searches} (wasted: {max(0, tools.searches - 1)})")


def main():
    ap = argparse.ArgumentParser(description="Stream shopping requests word-by-word.")
    ap.add_argument("query", nargs="*", help="Custom shopping request text")
    ap.add_argument("--delay", type=float, default=0.08, help="Delay per word in seconds")
    ap.add_argument("--max-early-searches", type=int, default=4, help="Tunable limit on early searches")
    ap.add_argument("--interactive", action="store_true", help="Prompt for custom queries in a loop")
    args = ap.parse_args()

    if args.query:
        stream_request("Custom Request", " ".join(args.query), delay=args.delay, max_early_searches=args.max_early_searches)
        return

    if args.interactive:
        print("Interactive Anticipatory Commerce Demo (Ctrl+C or empty line to exit)")
        while True:
            try:
                line = input("\nEnter shopping request: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not line:
                break
            stream_request("Interactive Request", line, delay=args.delay, max_early_searches=args.max_early_searches)
        return

    for title, text in SHOWCASE:
        stream_request(title, text, delay=args.delay, max_early_searches=args.max_early_searches)


if __name__ == "__main__":
    main()
