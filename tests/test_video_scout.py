import unittest

import numpy as np

from pitchlight import video_scout as scout


def match(seconds, own_x, drop=0):
    """A team of ten whose block sits at own_x, and falls back by `drop` metres at the end."""
    frames = []
    for time in range(0, seconds + 1, 60):
        shift = drop if time > seconds * 2 / 3 else 0
        block = [(own_x - shift + 3 * i, 20 + 3 * i) for i in range(10)]
        other = [(60 + 3 * i, 20 + 3 * i) for i in range(10)]
        frames.append({"time": time, "teams": [np.array(block, float), np.array(other, float)], "ball": None})
    return frames


class Shirts(unittest.TestCase):
    def test_colours_measured_on_real_matches(self):
        green, red, white = "#baf28d", "#b9705f", "#eae5d6"
        self.assertEqual(scout.pick_team([scout.hex_to_lab(green), scout.hex_to_lab(red)], scout.COLOURS["red"]), 1)
        self.assertEqual(scout.pick_team([scout.hex_to_lab(white), scout.hex_to_lab(red)], scout.COLOURS["red"]), 1)
        self.assertEqual(
            scout.pick_team([scout.hex_to_lab(white), scout.hex_to_lab(green)], scout.COLOURS["lightgreen"]), 1)

    def test_unclear_colour_is_refused(self):
        centres = [scout.hex_to_lab("#f5f5f5"), scout.hex_to_lab("#e8e8e8")]
        self.assertIsNone(scout.pick_team(centres, scout.COLOURS["red"]))

    def test_colour_nobody_wears_is_refused(self):
        centres = [(105, 133, 134), (216, 126, 125)]  # dark and white shirts, measured
        self.assertIsNone(scout.pick_team(centres, scout.COLOURS["red"]))

    def test_unknown_colour_name(self):
        with self.assertRaises(ValueError):
            scout.parse_colour("tartan")


class Habits(unittest.TestCase):
    def test_falling_back_late_is_found(self):
        found, _ = scout.habits([scout.match_measures(match(5400, 30, drop=8), 0) for _ in range(4)])
        self.assertIn("drops back in the last third of the match", [h["statement"] for h in found])

    def test_short_videos_do_not_compare_start_and_end(self):
        self.assertIsNone(scout.match_measures(match(600, 30, drop=8), 0)["late_height"])

    def test_one_match_against_the_trend_of_four_is_not_a_habit(self):
        quiet = dict.fromkeys(scout.MEASURES)
        matches = [{**quiet, "height": 6} for _ in range(3)] + [{**quiet, "height": -6}]
        self.assertEqual(scout.habits(matches), ([], 1))

    def test_tiny_gaps_do_not_count(self):
        quiet = dict.fromkeys(scout.MEASURES)
        self.assertEqual(scout.habits([{**quiet, "height": 1} for _ in range(6)])[0], [])


class StandsOut(unittest.TestCase):
    def test_deeper_team_is_told_apart(self):
        frames = match(600, 10)
        rows = scout.stands_out(frames, [True] * len(frames))
        first = next(r for r in rows if r[0] == 0)
        self.assertTrue(first[1].startswith("defends deeper than the other team: 24 m from its own goal"), first)


if __name__ == "__main__":
    unittest.main()
