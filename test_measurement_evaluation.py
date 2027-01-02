import unittest
from measurement_tables import measurement_level, parse_threshold


class EvaluationTests(unittest.TestCase):
    def test_signed_load_and_bound(self):
        row = {"bodyweight_lb": 180, **dict(zip(
            ("Beginner", "Novice", "Intermediate", "Advanced", "Elite"),
            (parse_threshold("-4 lb", "lb"), parse_threshold("+32 lb", "lb"),
             parse_threshold("+74 lb", "lb"), parse_threshold("+120 lb", "lb"), parse_threshold("+168 lb", "lb"))
        ))}
        self.assertEqual(measurement_level([row], 180, -3), "Beginner")
        row["Beginner"] = parse_threshold("< 1", "repetitions")
        self.assertIsNone(measurement_level([row], 180, 0))
        self.assertEqual(measurement_level([row], 180, 1), "Beginner")
        self.assertEqual(measurement_level([row], 180, 35), "Novice")

    def test_no_rows(self):
        self.assertIsNone(measurement_level([], 180, 10))


if __name__ == "__main__":
    unittest.main()
