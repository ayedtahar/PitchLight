import contextlib
import io
import os
import unittest
from unittest import mock

from pitchlight import narrate, scout

LATE = narrate.Point("a coach", "Team B drops back late in 6 of 7 matches. The average gap is 5 m.", "Attack late.",
                     "6 of 7")
DEEP = narrate.Point("a coach", "Team B defends deeper in 7 of 7 matches. The average gap is 6 m.", "Be patient.",
                     "7 of 7")
BUSY = narrate.Point("the coach of France", "Brozović took part in 35% of Croatia's passes. 27% is usual.",
                     "Cut the supply to Brozović.", "35%", "Marking one player frees space elsewhere.")
GOOD = "They drop back late in 6 of 7 matches, by 5 m. Attack late."


class Check(unittest.TestCase):
    def test_faithful_text_passes(self):
        self.assertIsNone(narrate.problem(GOOD, LATE))
        self.assertIsNone(narrate.problem("Brozović was in 35 percent of Croatia's passes. Cut the supply to "
                                             "Brozović. Marking one player frees space elsewhere.", BUSY))

    def test_bad_texts_are_refused(self):
        for text in ("", GOOD + " They lost 12 duels.", GOOD + " A 5.5 m gap.", GOOD + " That is 7%.",
                     "They drop back late. Attack late.", GOOD + " again" * 100, GOOD + " Mark Mbappé."):
            self.assertIsNotNone(narrate.problem(text, LATE), text[:60])

    def test_figure_moved_from_elsewhere_is_refused(self):
        self.assertIsNotNone(narrate.problem("They defend deeper in 6 of 7 matches.", DEEP))

    def test_changed_meaning_is_refused(self):
        good = "Brozović took part in 35% of Croatia's passes, against 27% usually. Cut the supply to Brozović. "
        doubt = "But marking one player frees space elsewhere."
        self.assertIsNone(narrate.problem(good + doubt, BUSY))
        for text in (good, good.replace("against 27% usually", "27% more than usual") + doubt,
                     good.replace("Cut the supply to", "Stay close to") + doubt,
                     good.replace("Croatia's passes", "your passes") + doubt):
            self.assertIsNotNone(narrate.problem(text, BUSY), text)

    def test_one_match_is_not_told_as_a_habit(self):
        point = narrate.Point("a coach", "In one match, team A stays narrower: 35 m against 44 m.", "Use the wings.", "35 m")
        self.assertIsNone(narrate.problem("In one match, team A stays narrower: 35 m against 44 m. Use the wings.", point))
        self.assertIsNotNone(narrate.problem("Team A stays narrower: 35 m against 44 m. Use the wings.", point))

    def test_percent_sign_matters(self):
        self.assertIsNotNone(narrate.problem("35 of Croatia's passes were for Brozović. Cut the supply to Brozović. "
                                                "Marking one player frees space elsewhere.", BUSY))


    def test_added_ideas_are_refused(self):
        self.assertIsNotNone(narrate.problem(GOOD + " This will exploit their tired defenders.", LATE))


class Section(unittest.TestCase):
    def test_second_try_after_an_invented_figure(self):
        answers = iter([GOOD + " They scored 31 goals.", GOOD])
        seen = []
        lines = narrate.section([("Against B", [LATE])], ask=lambda m: seen.append(m) or next(answers))
        self.assertIn(GOOD, lines)
        self.assertIn("31", seen[1][-1]["content"])

    def test_finding_itself_is_used_when_the_model_keeps_failing(self):
        self.assertIn(f"{LATE.seen} {LATE.advice}", narrate.section([(None, [LATE])], ask=lambda m: "99"))

    def test_nothing_to_say(self):
        with contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertEqual(narrate.section([(None, [])], ask=lambda m: self.fail("model called")), [])
        self.assertIn("nothing to describe", said.getvalue())

    def test_absent_server_is_a_clear_error(self):
        with mock.patch.dict(os.environ, {"PITCHLIGHT_LLM_URL": "http://127.0.0.1:9/v1"}):
            with self.assertRaisesRegex(narrate.NarrationError, "no model server"):
                narrate.describe(LATE)


class Points(unittest.TestCase):
    def test_every_measure_has_a_plain_sentence(self):
        self.assertEqual(set(scout.PLAIN), set(scout.MEASURES))

    def test_player_point_keeps_how_often(self):
        fact = "their busiest midfielder or forward in 6 of 7 matches"
        [(_, points)] = scout.points("France", [], [("Tchouaméni", fact, "Press this player.")])
        self.assertEqual(points[0].must, "6 of 7")


if __name__ == "__main__":
    unittest.main()
