import unittest
from material_reader import parse_result
from settings_store import validate


class MaterialTests(unittest.TestCase):
    def test_numeric_results(self):
        self.assertEqual(parse_result([([], "450", "0.91")]), 450)
        self.assertIsNone(parse_result([([], "45x", "0.95")]))
        self.assertIsNone(parse_result([([], "450", "0.4")]))
        self.assertIsNone(parse_result(None))

    def test_regions(self):
        regions = [[0.1, 0.2, 0.1, 0.05]] * 3
        self.assertEqual(validate({"material_regions": regions})["material_regions"], regions)
        self.assertEqual(validate({"material_regions": [[1, 0, 1, 1]] * 3})["material_regions"], [])
