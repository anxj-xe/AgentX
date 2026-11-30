"""Unit tests for unseen paraphrases, corrections, negations, price bounds, typos, and search budget."""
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

    def test_negations_and_slot_resets(self):
        _, _, f1, _ = run_stream("black sneakers not blue")
        self.assertEqual(f1.get("colour"), "black")
        self.assertEqual(f1.get("category"), "sneakers")

        _, _, f2, _ = run_stream("Pacevo shoes, no not Pacevo, any brand")
        self.assertNotIn("brand", f2)

        _, _, f3, _ = run_stream("shirt in black actually I don't want black")
        self.assertNotIn("colour", f3)

        _, _, f3b, _ = run_stream("I don't want a black jacket")
        self.assertEqual(f3b.get("category"), "jackets")
        self.assertNotIn("colour", f3b)

        _, _, f4, _ = run_stream("kurta under 1500, actually any budget is fine")
        self.assertNotIn("max_price", f4)
        self.assertNotIn("min_price", f4)

    def test_spaced_k_and_price_ranges(self):
        _, _, f1, _ = run_stream("sneakers under 2 k please")
        self.assertEqual(f1.get("max_price"), 2000)

        _, _, f2, _ = run_stream("sneakers under 1.5 k")
        self.assertEqual(f2.get("max_price"), 1500)

        _, _, f3, _ = run_stream("watch above 2000")
        self.assertEqual(f3.get("min_price"), 2000)
        self.assertNotIn("max_price", f3)

        _, _, f4, _ = run_stream("watch between 1000 and 3000")
        self.assertEqual(f4.get("min_price"), 1000)
        self.assertEqual(f4.get("max_price"), 3000)

        _, _, f5, _ = run_stream("sandals not more than 800")
        self.assertEqual(f5.get("max_price"), 800)
        self.assertNotIn("min_price", f5)

        for phrase in ("watch not above 2000", "watch not over 2000", "watch nothing above 2000"):
            _, _, f6, _ = run_stream(phrase)
            self.assertEqual(f6.get("max_price"), 2000, msg=phrase)
            self.assertNotIn("min_price", f6, msg=phrase)

    def test_typo_tolerance(self):
        _, _, filters, _ = run_stream("blak sneekers under 4000")
        self.assertEqual(filters.get("colour"), "black")
        self.assertEqual(filters.get("category"), "sneakers")
        self.assertEqual(filters.get("max_price"), 4000)

        _, _, f_noncat, _ = run_stream("white shorts")
        self.assertEqual(f_noncat.get("colour"), "white")
        self.assertNotIn("category", f_noncat)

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
        self.assertLessEqual(searches, 2)


if __name__ == "__main__":
    unittest.main()
