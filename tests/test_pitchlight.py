import unittest

from pitchlight import advice, metrics, xt


def event(index, team, kind, location=(60, 40), **extra):
    return {"index": index, "period": 1, "minute": index, "team": {"name": team},
            "type": {"name": kind}, "location": list(location), **extra}


def pass_(index, team, passer, receiver, end=(70, 40), **detail):
    return event(index, team, "Pass", player={"name": passer},
                 **{"pass": {"recipient": {"name": receiver}, "end_location": list(end), **detail}})


def shot(index, team, location, outcome, xg=0.2):
    return event(index, team, "Shot", location,
                 shot={"outcome": {"name": outcome}, "statsbomb_xg": xg, "type": {"name": "Open Play"}})


class ExpectedThreat(unittest.TestCase):
    def test_zone_near_goal_is_worth_more(self):
        grid = xt.train([[pass_(1, "A", "x", "y", end=(110, 40)), shot(2, "A", (110, 40), "Goal")]])
        self.assertEqual(grid[xt.cell((110, 40))], 1.0)
        self.assertEqual(grid[xt.cell((60, 40))], 1.0)

    def test_failed_passes_lower_the_value(self):
        lost = pass_(3, "A", "x", "y", end=(110, 40), outcome={"name": "Incomplete"})
        grid = xt.train([[pass_(1, "A", "x", "y", end=(110, 40)), lost, shot(2, "A", (110, 40), "Goal")]])
        self.assertEqual(grid[xt.cell((60, 40))], 0.5)

    def test_cells_stay_inside_the_pitch(self):
        self.assertEqual(xt.cell((120, 80)), xt.COLS * xt.ROWS - 1)


class Metrics(unittest.TestCase):
    def test_network_stops_at_first_substitution(self):
        events = [pass_(1, "A", "x", "y"), event(2, "A", "Substitution"), pass_(3, "A", "x", "y")]
        network = metrics.passing_network(events, "A")
        self.assertEqual(network["passes"], 1)
        self.assertEqual(network["links"], {("x", "y"): 1})

    def test_own_goal_counts_and_shootout_does_not(self):
        starts = [event(1, "A", "Starting XI"), event(2, "B", "Starting XI")]
        shootout = {**shot(4, "B", (108, 40), "Goal"), "period": 5}
        self.assertEqual(metrics.score(starts + [event(3, "A", "Own Goal For"), shootout]), {"A": 1, "B": 0})


class Rules(unittest.TestCase):
    def test_defenders_are_never_the_player_to_cut_off(self):
        network = {"passes": 100, "involved": {"cb": 60, "mid": 20, "fw": 18}, "defensive": {"cb"}}
        self.assertIsNone(advice.key_connector("A", "B", {"network": network}))

    def test_no_rule_claims_high_confidence(self):
        stats = {"goals": 5, "own_goals_for": 0, "xg": 0.5}
        found = advice.scoreline_gap("A", "B", stats)
        self.assertEqual(found.confidence, "medium")

    def test_balanced_attack_gives_no_advice(self):
        stats = {"xt": 3.0, "xt_lanes": {"left": 1.0, "centre": 1.0, "right": 1.0}}
        self.assertIsNone(advice.lopsided_attack("A", "B", stats))


if __name__ == "__main__":
    unittest.main()
