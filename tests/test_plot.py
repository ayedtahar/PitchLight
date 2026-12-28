import unittest

from pitchlight import plot


class Labels(unittest.TestCase):
    def test_names_of_close_players_do_not_overlap(self):
        spots = {"Mandžukić": (75, 47, 2, 12), "Rebić": (76, 43, 2, 7), "Perišić": (78, 40, 2, 9)}
        placed = plot.place_labels(spots)
        boxes = [(x - spots[n][3] / 2, y - 1.3, x + spots[n][3] / 2, y + 1.3) for n, (x, y) in placed.items()]
        for i, box in enumerate(boxes):
            for other in boxes[i + 1:]:
                self.assertEqual(plot.overlap(box, other), 0)

    def test_name_avoids_a_line(self):
        self.assertLess(plot.place_labels({"A": (60, 40, 2, 5)})["A"][1], 40)  # above when free
        x, y = plot.place_labels({"A": (60, 40, 2, 5)}, [((60, 40), (60, 10), 1)])["A"]
        self.assertNotEqual((x, y < 40), (60, True))

    def test_name_stays_on_the_pitch(self):
        _, y = plot.place_labels({"A": (60, 2, 2, 5)})["A"]
        self.assertGreater(y, 0)


if __name__ == "__main__":
    unittest.main()
