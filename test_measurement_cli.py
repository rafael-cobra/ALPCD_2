import unittest
from unittest.mock import patch
from typer.testing import CliRunner
import fitcli
from measurement_tables import LEVELS, parse_threshold


def rows(values):
    return [{"bodyweight_lb": 180, **{
        level: parse_threshold(str(value)) for level, value in zip(LEVELS, values)
    }}]


class CliTests(unittest.TestCase):
    def test_select_measurement_for_multiple_tables(self):
        exercise = {"name": "Pull Ups", "equipment": ["Bodyweight"]}
        index = [{"name": "Pull Ups", "slug": "pull-ups", "equipment": "Bodyweight"}]
        data = {"measurements": {
            "repetitions": {"male": rows([1, 7, 13, 21, 28])},
            "lb": {"male": rows([-4, 32, 74, 120, 168])},
        }, "allows_assistance": True, "standards_male": [], "standards_female": []}
        with patch.object(fitcli.main, "personal_workout", return_value={"Back": [exercise]}), \
             patch.object(fitcli, "exercise_index", return_value=index), \
             patch.object(fitcli, "full_index", return_value=index), \
             patch.object(fitcli, "scrape_exercise", return_value=data):
            runner = CliRunner()
            base = ["strength-workout", "Back", "1", "180", "0"]
            ambiguous = runner.invoke(fitcli.app, base)
            self.assertEqual(ambiguous.exit_code, 0, ambiguous.exception)
            self.assertIn("Choose --measurement", ambiguous.output)
            reps = runner.invoke(fitcli.app, base + ["--measurement", "repetitions", "--reps", "12"])
            self.assertEqual(reps.exit_code, 0, reps.exception)
            self.assertIn("Strength level: Novice", reps.output)
            assisted = runner.invoke(fitcli.app, ["strength-workout", "Back", "1", "180", "--measurement", "lb", "--", "-3"])
            self.assertEqual(assisted.exit_code, 0, assisted.exception)
            self.assertIn("Strength level: Beginner", assisted.output)

    def test_target_load(self):
        data = {
            "name": "Bench Press",
            "measurements": {
                "lb": {"male": rows([90, 135, 180, 225, 275])}
            }
        }

        with patch.object(fitcli.tp2, "scrape_exercise", return_value=data):
            result = CliRunner().invoke(
                fitcli.app,
                ["target-load", "bench-press", "180", "Advanced"]
            )

        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertIn("Reference load: 225", result.output)

    def test_individual_loads(self):
        exercises = [
            {"name": "Bench Press", "equipment": ["Barbell"]},
            {"name": "Dumbbell Bench Press", "equipment": ["Dumbbell"]}
        ]
        index = [
            {"name": "Bench Press", "slug": "bench-press", "equipment": "Barbell"},
            {"name": "Dumbbell Bench Press", "slug": "dumbbell-bench-press", "equipment": "Dumbbell"}
        ]
        data = {
            "standards_male": [],
            "standards_female": [],
            "measurements": {
                "lb": {"male": rows([90, 135, 180, 225, 275])}
            }
        }

        with patch.object(fitcli.main, "personal_workout", return_value={"Chest": exercises}), \
             patch.object(fitcli, "exercise_index", return_value=index), \
             patch.object(fitcli, "full_index", return_value=index), \
             patch.object(fitcli, "scrape_exercise", return_value=data):
            result = CliRunner().invoke(fitcli.app, [
                "strength-workout", "Chest", "2", "180",
                "--lifts", "bench-press=185,dumbbell-bench-press=60"
            ])

        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertIn("Strength level: Intermediate", result.output)
        self.assertIn("Strength level: Below Beginner", result.output)

if __name__ == "__main__":
    unittest.main()
