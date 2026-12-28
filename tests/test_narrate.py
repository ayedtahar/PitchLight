import os
import unittest
from unittest import mock

from pitchlight import narrate

DEEP = {"statement": "defends deeper than its opponents", "advice": "Be patient.",
        "gap": "6 m", "count": 7, "matches": 7}
LATE = {"statement": "drops back late", "advice": "Attack late.", "gap": "5 m", "count": 6, "matches": 7}
GOOD = "They drop back late in 6 of 7 matches, by 5 m. Attack late."


class Check(unittest.TestCase):
    def test_faithful_text_passes(self):
        self.assertIsNone(narrate.problem(GOOD, LATE))

    def test_bad_texts_are_refused(self):
        for text in ("", GOOD + " They lost 12 duels.", GOOD + " A 5.5 m gap.", GOOD + " That is 7%.",
                     "They drop back late. Attack late.", GOOD + " again" * 100):
            self.assertIsNotNone(narrate.problem(text, LATE), text[:60])

    def test_figure_of_another_habit_is_refused(self):
        self.assertIsNotNone(narrate.problem("They defend deeper in 6 of 7 matches.", DEEP))


class Narrate(unittest.TestCase):
    def test_second_try_after_an_invented_figure(self):
        answers = iter([GOOD + " They scored 31 goals.", GOOD])
        seen = []
        text = narrate.narrate([LATE], ask=lambda m: seen.append(m) or next(answers))
        self.assertEqual(text, GOOD)
        self.assertIn("31", seen[1][-1]["content"])

    def test_gives_up_when_figures_stay_wrong(self):
        with self.assertRaises(narrate.NarrationError):
            narrate.narrate([LATE], ask=lambda m: "99")

    def test_nothing_is_asked_without_habits(self):
        with self.assertRaises(narrate.NarrationError):
            narrate.narrate([], ask=lambda m: self.fail("model called"))

    def test_absent_server_is_a_clear_error(self):
        with mock.patch.dict(os.environ, {"PITCHLIGHT_LLM_URL": "http://127.0.0.1:9/v1"}):
            with self.assertRaisesRegex(narrate.NarrationError, "no model server"):
                narrate.narrate([LATE])


if __name__ == "__main__":
    unittest.main()
