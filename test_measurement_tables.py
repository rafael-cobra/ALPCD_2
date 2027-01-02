import unittest

from bs4 import BeautifulSoup

from measurement_tables import extract_measurements, parse_threshold

from unittest.mock import patch
import main_2

def table(panel, cells):
    return (
        f'<div id="{panel}"><table>'
        '<tr><th>BW</th><th>Beg.</th><th>Nov.</th><th>Int.</th><th>Adv.</th><th>Elite</th></tr>'
        '<tr>' + ''.join(f'<td>{cell}</td>' for cell in cells) + '</tr></table></div>'
    )


class MeasurementTests(unittest.TestCase):
    def test_multiple_units_and_populations(self):
        html = '<h1>Pull Ups Standards (lb)</h1><h2>Male Pull Ups Standards</h2>'
        html += table('tabs-reps-by-weight-and-age-panel-1', ['180', '1', '7', '13', '21', '28'])
        html += table('tabs-1rm-weight-lb-panel-1', ['180', '-4 lb', '+32 lb', '+74 lb', '+120 lb', '+168 lb'])
        html += '<h2>Female Pull Ups Standards</h2>'
        html += table('tabs-reps-by-weight-and-age-panel-1', ['180', '&lt; 1', '&lt; 1', '5', '10', '16'])
        html += table('tabs-1rm-weight-lb-panel-1', ['180', '-45 lb', '-16 lb', '+17 lb', '+53 lb', '+91 lb'])
        result = extract_measurements(BeautifulSoup(html, 'html.parser'))
        self.assertEqual(result['lb']['male'][0]['Beginner']['value'], -4)
        self.assertEqual(result['repetitions']['female'][0]['Novice']['operator'], '<')
        self.assertEqual(result['repetitions']['male'][0]['Intermediate']['value'], 13)

    def test_generic_time_panel(self):
        html = '<h1>Plank Standards (lb)</h1><h2>Male Plank Standards</h2><h3>Time</h3>'
        html += table('tabs-by-weight-and-age-panel-1', ['110', '7 s', '43 s', '91 s', '147 s', '207 s'])
        result = extract_measurements(BeautifulSoup(html, 'html.parser'))
        self.assertEqual(result['s']['male'][0]['Beginner']['value'], 7)

    def test_unknown_value_rejected(self):
        with self.assertRaises(ValueError):
            parse_threshold("1 min 30 s", "s")

    def test_strength_standards_use_pounds(self):
        row = {
            "bodyweight_lb": 180,
            **{
                level: parse_threshold(str(value))
                for level, value in zip(
                    main_2.LEVELS, [90, 135, 180, 225, 275]
                )
            }
        }

        html = BeautifulSoup(
            "<h1>Pull Ups Strength Standards (lb)</h1>",
            "html.parser"
        )

        cases = [
            ({"lb": {"male": [row]}, "repetitions": {"male": [row]}}, True),
            ({"repetitions": {"male": [row]}}, False),
        ]

        for measurements, has_pounds in cases:
            with self.subTest(measurements=list(measurements)):
                with patch.object(main_2, "consume", return_value=html), \
                     patch(
                         "measurement_tables.extract_measurements",
                         return_value=measurements
                     ):
                    result = main_2.scrape_exercise("pull-ups")

                self.assertEqual(
                    bool(result["standards_male"]), has_pounds
                )
                self.assertEqual(result["measurements"], measurements)

if __name__ == '__main__':
    unittest.main()
