import unittest

import numpy as np

from pitchlight import video


def frame(time, a, b, ball=None):
    return {"time": time, "teams": [np.array(a, float), np.array(b, float)], "ball": ball}


class Teams(unittest.TestCase):
    def test_shirts_split_into_two_groups(self):
        colours = [(200, 128, 128), (90, 180, 160)] * 5 + [(195, 130, 127)]
        centres = video.two_teams(colours)
        group = video.nearest(colours, centres)
        self.assertEqual(len(set(group[::2])), 1)
        self.assertNotEqual(group[0], group[1])


    def test_one_odd_colour_does_not_become_a_team(self):
        colours = [(200, 128, 128)] * 10 + [(90, 180, 160)] * 10 + [(0, 0, 0)]
        group = video.nearest(colours[:20], video.two_teams(colours))
        self.assertEqual((len(set(group[:10])), len(set(group[10:]))), (1, 1))
        self.assertNotEqual(group[0], group[10])


class Sides(unittest.TestCase):
    def test_direction_follows_change_of_ends(self):
        first = [frame(t, [(30, 30)], [(50, 30)]) for t in range(0, 600, 60)]
        second = [frame(t, [(70, 30)], [(50, 30)]) for t in range(3600, 4200, 60)]
        self.assertEqual(video.attacking_right(first + second), [True] * 10 + [False] * 10)

    def test_turning_the_pitch_swaps_both_axes(self):
        self.assertEqual(video.orient([(100, 60)], False).tolist(), [[5, 8]])


class Shape(unittest.TestCase):
    def test_too_few_players_gives_nothing(self):
        self.assertIsNone(video.shape(np.zeros((5, 2))))

    def test_one_stray_player_barely_counts(self):
        block = [(40 + i, 30) for i in range(10)]
        self.assertLess(video.shape(np.array(block + [(100, 30)], float))["length"], 15)

    def test_ball_decides_where_the_play_is(self):
        frames = [frame(0, [(50, 34)] * 6, [(55, 34)] * 6, ball=np.array([90.0, 5.0]))]
        self.assertEqual(video.summarise(frames, 0, [True])["thirds"], [0, 0, 1])
        self.assertEqual(video.summarise(frames, 0, [True])["lanes"], [1, 0, 0])
        self.assertEqual(video.summarise(frames, 1, [True])["lanes"], [0, 0, 1])


try:
    import cv2

    from pitchlight import pitch
except ImportError:
    cv2 = None


@unittest.skipUnless(cv2, "video tools not installed")
class Calibration(unittest.TestCase):
    def test_green_shirt_is_not_taken_for_grass(self):
        image = np.full((100, 100, 3), (50, 110, 60), np.uint8)
        image[20:80, 40:60] = (80, 255, 120)
        light = video.shirt_colour(image, (40, 20, 60, 80))[0]
        self.assertGreater(light, 200)

    def test_wrong_guess_is_pulled_onto_the_lines(self):
        image_corners = np.float32([[500, 300], [1500, 300], [1900, 1000], [100, 1000]])
        world = np.float32([[20, 0], [85, 0], [80, 68], [25, 68]])
        true = cv2.getPerspectiveTransform(image_corners, world)
        image = np.full((1080, 1920, 3), (60, 130, 50), np.uint8)
        points = cv2.perspectiveTransform(np.float32([pitch.LINES]), np.linalg.inv(true))[0]
        for x, y in points:
            if 0 <= x < 1920 and 0 <= y < 1080:
                cv2.circle(image, (int(x), int(y)), 2, (240, 240, 240), -1)
        guess = cv2.getPerspectiveTransform(image_corners + np.float32([[18, 6], [15, 6], [-12, 8], [-15, 5]]), world)
        distance, area = pitch._line_distance(image)
        better = pitch.refine(guess, distance, area)
        spot = np.float32([[1000, 600]])
        gap = np.linalg.norm(pitch.to_pitch(better, spot) - pitch.to_pitch(true, spot))
        self.assertLess(gap, 0.3)
        self.assertGreater(pitch.line_match(better, distance, area), 0.95)


if __name__ == "__main__":
    unittest.main()
