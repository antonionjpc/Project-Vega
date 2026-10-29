"""Host-independent tests for the Vega 3D Measure coordinate math."""

import importlib.util
import math
import os
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATH_MODULE = os.path.join(
    ROOT,
    "extensions",
    "JPC Vega.extension",
    "Vega.tab",
    "Drawing Set.panel",
    "3D Measure.pushbutton",
    "measure_math.py",
)
SPEC = importlib.util.spec_from_file_location("vega_measure_math_test", MATH_MODULE)
measure_math = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(measure_math)


class MeasureMathTests(unittest.TestCase):
    def test_horizontal_measurement(self):
        result = measure_math.calculate_distances((0, 0, 0), (3, 4, 0))

        self.assertEqual(result[:4], (3, 4, 0, 5))
        self.assertEqual(result[4], 0)

    def test_vertical_measurement(self):
        result = measure_math.calculate_distances((0, 0, 1), (0, 0, 6))

        self.assertEqual(result[:4], (0, 0, 5, 5))
        self.assertEqual(result[4], math.pi / 2.0)

    def test_diagonal_measurement(self):
        result = measure_math.calculate_distances((0, 0, 0), (2, 3, 6))

        self.assertEqual(result[:4], (2, 3, 6, 7))
        self.assertAlmostEqual(result[4], math.atan(6 / math.sqrt(13.0)))

    def test_reversed_points_keep_absolute_measurements(self):
        forward = measure_math.calculate_distances((1, 2, 3), (4, 6, 8))
        reverse = measure_math.calculate_distances((4, 6, 8), (1, 2, 3))

        self.assertEqual(reverse, forward)

    def test_coincident_points(self):
        result = measure_math.calculate_distances((2, 2, 2), (2, 2, 2))

        self.assertEqual(result, (0, 0, 0, 0, math.pi / 2.0))


if __name__ == "__main__":
    unittest.main()
