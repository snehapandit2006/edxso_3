"""Adaptive interviewer policy: opening, follow-up vs advance, difficulty
adaptation, coverage, and termination. Mirrors web/src/interviewer.js."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import interview_logic as L  # noqa: E402

COMPS = [
    {"id": "a", "name": "Alpha", "weight": 1},
    {"id": "b", "name": "Beta", "weight": 1},
    {"id": "c", "name": "Gamma", "weight": 1},
]


def iv(cid, mode="new"):
    return {"who": "interviewer", "competencyId": cid, "mode": mode}


def ans(cid, score):
    return {"who": "candidate", "id": "ans-" + cid, "competencyId": cid,
            "eval": {"scores": [{"competencyId": cid, "score": score}],
                     "signal": L.signal_from_score(score)}}


def sess(turns, max_q=6, difficulty="medium"):
    return {
        "config": {"maxQuestions": max_q, "difficulty": "medium"},
        "difficulty": difficulty,
        "plan": {"competencies": COMPS, "rubric": {"scale": 5}},
        "turns": turns,
    }


class OpeningTest(unittest.TestCase):
    def test_first_move_is_opening_on_first_competency(self):
        m = L.decide_next_move(sess([]))
        self.assertEqual(m["mode"], "opening")
        self.assertEqual(m["competencyId"], "a")
        self.assertEqual(m["difficulty"], "medium")  # baseline


class FollowupTest(unittest.TestCase):
    def test_weak_answer_triggers_followup_same_competency(self):
        s = sess([iv("a", "opening"), ans("a", 2)], difficulty="medium")
        m = L.decide_next_move(s)
        self.assertEqual(m["mode"], "followup")
        self.assertEqual(m["competencyId"], "a")
        self.assertEqual(m["difficulty"], "easy")          # weak -> down a notch
        self.assertEqual(m["followupOf"], "ans-a")

    def test_no_followup_after_two_probes(self):
        # Same competency already probed twice -> must advance, not follow up again.
        s = sess([iv("a", "opening"), ans("a", 2), iv("a", "followup"), ans("a", 2)])
        m = L.decide_next_move(s)
        self.assertNotEqual(m["mode"], "followup")
        self.assertEqual(m["mode"], "new")

    def test_adequate_answer_does_not_followup(self):
        s = sess([iv("a", "opening"), ans("a", 3)])
        m = L.decide_next_move(s)
        self.assertEqual(m["mode"], "new")


class AdvanceTest(unittest.TestCase):
    def test_strong_answer_advances_and_raises_difficulty(self):
        s = sess([iv("a", "opening"), ans("a", 5)], difficulty="medium")
        m = L.decide_next_move(s)
        self.assertEqual(m["mode"], "new")
        self.assertEqual(m["difficulty"], "hard")          # strong -> up a notch
        self.assertEqual(m["competencyId"], "b")           # least-covered next

    def test_advance_picks_least_covered_competency(self):
        # a and b covered once each, c never -> target must be c.
        s = sess([iv("a", "opening"), ans("a", 4), iv("b"), ans("b", 4)])
        m = L.decide_next_move(s)
        self.assertEqual(m["mode"], "new")
        self.assertEqual(m["competencyId"], "c")


class DifficultyTest(unittest.TestCase):
    def test_adapt_clamps(self):
        self.assertEqual(L.adapt_difficulty("hard", "strong"), "hard")   # cannot exceed
        self.assertEqual(L.adapt_difficulty("easy", "weak"), "easy")     # cannot go below
        self.assertEqual(L.adapt_difficulty("medium", "strong"), "hard")
        self.assertEqual(L.adapt_difficulty("medium", "weak"), "easy")
        self.assertEqual(L.adapt_difficulty("medium", "adequate"), "medium")


class TerminationTest(unittest.TestCase):
    def test_wrapup_when_budget_reached(self):
        turns = []
        for cid in ("a", "b", "c", "a"):
            turns += [iv(cid), ans(cid, 4)]
        s = sess(turns, max_q=4)
        self.assertEqual(L.decide_next_move(s)["mode"], "wrapup")

    def test_wrapup_when_all_covered(self):
        # Every competency probed at least once and asked >= len(comps).
        turns = []
        for cid in ("a", "b", "c"):
            turns += [iv(cid), ans(cid, 4)]
        s = sess(turns, max_q=8)
        self.assertEqual(L.decide_next_move(s)["mode"], "wrapup")

    def test_no_competencies_wraps_up(self):
        s = {"config": {}, "plan": {"competencies": []}, "turns": []}
        self.assertEqual(L.decide_next_move(s)["mode"], "wrapup")


class FullLoopTest(unittest.TestCase):
    def test_loop_terminates_within_budget(self):
        """Drive the policy end-to-end with canned answers; it must wrap up."""
        s = sess([], max_q=6)
        guard = 0
        score_cycle = [4, 2, 5, 2, 3, 4, 4, 4]
        while guard < 20:
            guard += 1
            m = L.decide_next_move(s)
            if m["mode"] == "wrapup":
                break
            s["turns"].append(iv(m["competencyId"], m["mode"]))
            s["difficulty"] = m.get("difficulty", s["difficulty"])
            sc = score_cycle[(guard - 1) % len(score_cycle)]
            s["turns"].append(ans(m["competencyId"], sc))
        self.assertEqual(L.decide_next_move(s)["mode"], "wrapup")
        self.assertLessEqual(L.asked_count(s), 6)
        self.assertGreaterEqual(L.asked_count(s), 3)


if __name__ == "__main__":
    unittest.main()
