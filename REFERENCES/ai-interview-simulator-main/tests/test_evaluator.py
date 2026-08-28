"""Evaluator: per-competency scoring, running aggregation, and JSON repair.

Mirrors web/src/evaluator.js + util.js via tests/interview_logic.py — no key,
no network.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import interview_logic as L  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def comp(cid, name, weight=1):
    return {"id": cid, "name": name, "weight": weight}


def turn(cid, *scores, who="candidate"):
    """A candidate turn whose eval scores `scores` = [(competencyId, score), ...]."""
    return {
        "who": who, "competencyId": cid,
        "eval": {"scores": [{"competencyId": c, "score": s} for c, s in scores],
                 "signal": L.signal_from_score(scores[0][1]) if scores else "weak"},
    }


def session(comps, turns, scale=5):
    return {
        "config": {"maxQuestions": 6, "difficulty": "medium"},
        "difficulty": "medium",
        "plan": {"competencies": comps, "rubric": {"scale": scale}},
        "turns": turns,
    }


class SignalTest(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(L.signal_from_score(5), "strong")
        self.assertEqual(L.signal_from_score(4), "strong")
        self.assertEqual(L.signal_from_score(3), "adequate")
        self.assertEqual(L.signal_from_score(2), "weak")
        self.assertEqual(L.signal_from_score(1), "weak")

    def test_coerce_score_clamps_and_parses(self):
        self.assertEqual(L.coerce_score(4), 4)
        self.assertEqual(L.coerce_score("4"), 4)      # numeric string
        self.assertEqual(L.coerce_score("score: 5"), 5)
        self.assertEqual(L.coerce_score(9), 5)        # clamp high
        self.assertEqual(L.coerce_score(0), 1)        # clamp low
        self.assertEqual(L.coerce_score("nonsense"), 3)  # default
        self.assertEqual(L.coerce_score(3.6), 4)      # round half up


class AggregateTest(unittest.TestCase):
    def setUp(self):
        self.comps = [comp("a", "Alpha"), comp("b", "Beta"), comp("c", "Gamma")]

    def test_single_answers(self):
        s = session(self.comps, [turn("a", ("a", 4), ("b", 2)), turn("b", ("b", 4))])
        agg = L.aggregate_competencies(s)
        per = {p["id"]: p for p in agg["perComp"]}
        self.assertEqual(per["a"]["score"], 4.0)
        self.assertEqual(per["a"]["count"], 1)
        self.assertEqual(per["b"]["score"], 3.0)   # (2 + 4) / 2
        self.assertEqual(per["b"]["count"], 2)
        self.assertIsNone(per["c"]["score"])       # never scored
        self.assertEqual(per["c"]["count"], 0)
        self.assertEqual(agg["answered"], 2)

    def test_running_average_updates(self):
        s = session(self.comps, [turn("a", ("a", 2))])
        self.assertEqual(L.aggregate_competencies(s)["perComp"][0]["score"], 2.0)
        s["turns"].append(turn("a", ("a", 5)))
        self.assertEqual(L.aggregate_competencies(s)["perComp"][0]["score"], 3.5)

    def test_weighted_overall(self):
        comps = [comp("a", "Alpha", weight=3), comp("b", "Beta", weight=1)]
        s = session(comps, [turn("a", ("a", 4)), turn("b", ("b", 2))])
        agg = L.aggregate_competencies(s)
        # (4*3 + 2*1) / (3+1) = 14/4 = 3.5
        self.assertEqual(agg["overall"], 3.5)

    def test_empty_has_no_overall(self):
        s = session(self.comps, [])
        agg = L.aggregate_competencies(s)
        self.assertIsNone(agg["overall"])
        self.assertEqual(agg["answered"], 0)

    def test_sample_session_is_consistent(self):
        """The shipped offline-demo session must agree with the aggregator."""
        path = os.path.join(ROOT, "samples", "completed-session-swe.json")
        with open(path, encoding="utf-8") as fh:
            sess = json.load(fh)
        agg = L.aggregate_competencies(sess)
        live = {p["id"]: p["score"] for p in agg["perComp"]}
        for radar in sess["report"]["radar"]:
            self.assertAlmostEqual(live[radar["id"]], radar["score"], places=1,
                                   msg="radar score for %s drifted from turns" % radar["id"])
        self.assertEqual(agg["overall"], sess["report"]["overall"])


class JsonRepairTest(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(L.repair_json('{"a":1}'), {"a": 1})

    def test_fenced(self):
        self.assertEqual(L.repair_json('```json\n{"a":1}\n```'), {"a": 1})

    def test_prose_wrapped(self):
        self.assertEqual(L.repair_json('Sure! {"a":1} hope that helps'), {"a": 1})

    def test_trailing_comma(self):
        self.assertEqual(L.repair_json('{"a":1,}'), {"a": 1})

    def test_truncated_is_closed(self):
        out = L.repair_json('{"scores":[{"competency":"X","score":4}')
        self.assertEqual(out["scores"][0]["score"], 4)

    def test_curly_quotes(self):
        self.assertEqual(L.repair_json('{“a”:1}'), {"a": 1})

    def test_irreparable_raises(self):
        with self.assertRaises(ValueError):
            L.repair_json("not json at all")


if __name__ == "__main__":
    unittest.main()
