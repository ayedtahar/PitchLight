import unittest

from pitchlight import radar


class Times(unittest.TestCase):
    def test_minutes_and_hours(self):
        self.assertEqual([radar.seconds(t) for t in ("95", "12:30", "1:02:30")], [95, 750, 3750])

    def test_nonsense_is_refused(self):
        for text in ("abc", "-5"):
            with self.assertRaises(ValueError):
                radar.seconds(text)


class Page(unittest.TestCase):
    def test_page_says_which_way_the_teams_attack(self):
        rows = [(0, "spreads wider than the other team", "Use the middle.", "40 m")]
        page = radar.render("final", ["#ffffff", "#ff0000"], 750, 10, False, rows)
        self.assertIn("10 seconds from 12:30", page)
        self.assertIn("| A | spreads wider than the other team | Use the middle. |", page)
        self.assertIn("team A attacks towards the left", page)

    def test_nothing_to_say(self):
        self.assertIn("did not differ", radar.render("final", ["#ffffff", "#ff0000"], 0, 10, True, []))


class Follow(unittest.TestCase):
    def test_small_moves_are_steadied(self):
        self.assertEqual(radar.follow([(10, 10, 0)], [(11, 10)], 0.1), [(10.5, 10, 0.1)])

    def test_missed_player_stays_briefly_then_goes(self):
        dots = radar.follow([(10, 10, 0)], [], 0.2)
        self.assertEqual(len(dots), 1)
        self.assertEqual(radar.follow(dots, [], 0.6), [])

    def test_two_players_do_not_share_a_dot(self):
        dots = radar.follow([(10, 10, 0)], [(10, 10), (11, 10)], 0.1)
        self.assertEqual(sorted(d[0] for d in dots), [10, 11])

    def test_far_point_is_another_player(self):
        self.assertEqual(len(radar.follow([(10, 10, 0)], [(30, 10)], 0.1)), 2)


if __name__ == "__main__":
    unittest.main()
