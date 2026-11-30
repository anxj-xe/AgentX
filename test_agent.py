"""Unit tests for unseen paraphrases, corrections, code-mixing, and search budget."""
import unittest
from agent import Agent
from evaluate import Tools


def run_stream(text, **agent_kwargs):
    tools = Tools()
    agent = Agent(tools, **agent_kwargs)
    agent.start("test")
    commits = []
    last_filters = {}
    for idx, w in enumerate(text.split(), 1):
        out = agent.observe(w) or {}
        if out.get("filters") is not None:
            last_filters = out["filters"]
        if out.get("commit"):
            commits.append((idx, out["commit"]))
    final = agent.finish() or (commits[-1][1] if commits else None)
    return final, commits, last_filters, tools.searches


class TestAnticipatoryAgent(unittest.TestCase):
    def test_unseen_english_synonyms(self):
        _, _, filters, _ = run_stream("I need crimson earbuds by Audora within rs. 7,000 please")
        self.assertEqual(filters.get("colour"), "red")
        self.assertEqual(filters.get("category"), "headphones")
        self.assertEqual(filters.get("brand"), "Audora")
        self.assertEqual(filters.get("max_price"), 7000)

    def test_unseen_hinglish_fractions(self):
        _, _, f1, _ = run_stream("mujhe chappal chandi? nahi safed chahiye dedh hazaar tak")
        self.assertEqual(f1.get("category"), "sandals")
        self.assertEqual(f1.get("colour"), "white")
        self.assertEqual(f1.get("max_price"), 1500)

        _, _, f2, _ = run_stream("ek kurti in m sawa teen hazaar tak")
        self.assertEqual(f2.get("category"), "kurtas")
        self.assertEqual(f2.get("size"), "M")
        self.assertEqual(f2.get("max_price"), 3250)

        _, _, f3, _ = run_stream("shirt paune do hazaar tak in L")
        self.assertEqual(f3.get("max_price"), 1750)
        self.assertEqual(f3.get("size"), "L")

    def test_no_wrong_commit_on_late_correction(self):
        final, commits, filters, _ = run_stream(
            "I want Loomsy navy blue sneakers size 7 under 4500. sorry, I meant size 8 for my brother"
        )
        self.assertEqual(filters.get("size"), "8")
        for _, cid in commits:
            self.assertEqual(cid, final)

    def test_apostrophe_not_treated_as_size(self):
        _, _, filters, _ = run_stream("I'm looking for grey Pacevo tshirt it's for office")
        self.assertNotIn("size", filters)

    def test_tunable_search_budget_enforced(self):
        _, _, _, searches = run_stream(
            "hi I want Loomsy navy sneakers within 4500 size 7 in blue sorry navy for my dad please",
            max_early_searches=1,
        )
        # At most 1 early search + 1 final lookup (cached if filters unchanged)
        self.assertLessEqual(searches, 2)


if __name__ == "__main__":
    unittest.main()
