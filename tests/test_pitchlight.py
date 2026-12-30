import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pitchlight import advice, benchmarks, data, matches, metrics, moments, scout, xt


def event(index, team, kind, location=(60, 40), **extra):
    return {"index": index, "period": 1, "minute": index, "team": {"name": team},
            "type": {"name": kind}, "location": list(location), **extra}


def pass_(index, team, passer, receiver, end=(70, 40), **detail):
    return event(index, team, "Pass", player={"name": passer},
                 **{"pass": {"recipient": {"name": receiver}, "end_location": list(end), **detail}})


def shot(index, team, location, outcome, xg=0.2):
    return event(index, team, "Shot", location,
                 shot={"outcome": {"name": outcome}, "statsbomb_xg": xg, "type": {"name": "Open Play"}})


class Lists(unittest.TestCase):
    def test_matches_are_sorted_and_filtered_by_team(self):
        rows = [{"match_id": number, "match_date": day, "home_team": {"home_team_name": home}, "home_score": 4,
                 "away_team": {"away_team_name": away}, "away_score": 2}
                for number, day, home, away in ((2, "2018-07-15", "France", "Croatia"),
                                                (1, "2018-07-11", "Croatia", "England"),
                                                (3, "2018-07-14", "Belgium", "England"))]
        self.assertEqual([line.split()[0] for line in matches.fixtures(rows, "croatia")], ["1", "2"])
        self.assertIn("15 Jul 2018   France 4-2 Croatia", matches.fixtures(rows)[-1])

    def test_copy_already_here_is_used_without_connection(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("urllib.request.urlopen", side_effect=OSError):
            target = Path(folder) / "list.json"
            with self.assertRaises(OSError):
                data.download("http://x", target, again=True)
            target.write_text("[]")
            self.assertEqual(data.download("http://x", target, again=True), target)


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


def team_stats(**changes):
    stats = {"goals": 1, "own_goals_for": 0, "xg": 1.0, "penalty_xg": 0.0, "shots": 10,
             "pass_share": 0.5, "ppda": 12.0, "xt": 3.0,
             "xt_lanes": {"left": 1.0, "centre": 1.0, "right": 1.0},
             "network": {"passes": 100, "involved": {"cb": 60, "mid": 20}, "defensive": {"cb"}}}
    return {**stats, **changes}


NORMS = {name: [i / 100 for i in range(1, 101)] for name in ("weak_lane", "connector_share", "xg_per_shot")}
NORMS["ppda"] = list(range(1, 101))
NORMS["finishing_gap"] = [i / 20 for i in range(100)]


class Benchmarks(unittest.TestCase):
    def test_share_below_and_above(self):
        self.assertEqual(benchmarks.below([1, 2, 3, 4], 3), 0.5)
        self.assertEqual(benchmarks.above([1, 2, 3, 4], 3), 0.25)

    def test_defenders_are_never_the_connector(self):
        self.assertEqual(benchmarks.measures(team_stats())["connector_share"], 0.2)


class Rules(unittest.TestCase):
    def test_usual_value_gives_no_advice(self):
        self.assertIsNone(advice.passive_press("A", "B", team_stats(ppda=50), NORMS))

    def test_unusual_value_gives_advice(self):
        self.assertEqual(advice.passive_press("A", "B", team_stats(ppda=90), NORMS).confidence, "low")

    def test_no_rule_claims_high_confidence(self):
        found = advice.scoreline_gap("A", "B", team_stats(goals=9), NORMS)
        self.assertEqual(found.confidence, "medium")


def timed(period, minutes, team, kind, **extra):
    return {"period": period, "minute": minutes, "timestamp": f"00:{minutes % 45:02d}:00.000",
            "team": {"name": team}, "type": {"name": kind}, **extra}


class Moments(unittest.TestCase):
    def test_second_half_follows_first_half_stoppage(self):
        events = [timed(1, 44, "A", "Pass"), timed(2, 55, "A", "Pass")]
        clock, length = moments.timeline(events)
        self.assertEqual([time for time, _ in clock], [44 * 60, 54 * 60])

    def test_substitutions_close_together_are_one_moment(self):
        def change(minute, on, off):
            return timed(1, minute, "A", "Substitution", player={"name": off},
                         substitution={"replacement": {"name": on}})

        clock, _ = moments.timeline([change(20, "c", "a"), change(21, "d", "b")])
        found = moments.key_moments(clock)
        self.assertEqual([m["label"] for m in found], ["A substitution (c for a, d for b)"])

    def test_no_comparison_close_to_kick_off(self):
        self.assertEqual(moments.swings([], 5400, "A", 300, []), {})


class Scouting(unittest.TestCase):
    def test_how_many_matches_make_a_habit(self):
        self.assertEqual([scout.needed(n) for n in (3, 4, 5, 7)], [None, 4, 5, 6])

    def test_habit_needs_nearly_every_match(self):
        everyone = {name: [0.1, 0.3, 0.5] for name in scout.MEASURES}
        quiet = dict.fromkeys(scout.MEASURES)
        mine = [{**quiet, "attack_left": 0.6} for _ in range(6)] + [{**quiet, "attack_left": 0.2}]
        found = scout.habits(mine, everyone)
        self.assertEqual([(h["count"], h["direction"]) for h in found], [(6, "above")])
        self.assertEqual(found[0]["advice"], "Reinforce your right side when defending.")
        mine[0] = {**quiet, "attack_left": 0.2}
        self.assertEqual(scout.habits(mine, everyone), [])


if __name__ == "__main__":
    unittest.main()
