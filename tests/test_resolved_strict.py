import unittest
from drmgitgraf.resolved_metadata import parse_resolution


def good():
    return {"format_version": 1, "packages": [{"id": "p"}],
            "resolve": {"nodes": [{"id": "p", "features": [], "deps": []}]}}


class StrictResolutionTests(unittest.TestCase):
    def test_real_format_version_field_supported(self):
        self.assertEqual(parse_resolution(good()).features, (("p", ()),))

    def test_duplicate_features_rejected(self):
        doc = good()
        doc["resolve"]["nodes"][0]["features"] = ["a", "a"]
        with self.assertRaises(ValueError):
            parse_resolution(doc)

    def test_invalid_dependency_kind_rejected(self):
        doc = good()
        doc["resolve"]["nodes"][0]["deps"] = [
            {"pkg": "p", "name": "p", "dep_kinds": [{"kind": "invented", "target": None}]}]
        with self.assertRaises(ValueError):
            parse_resolution(doc)

    def test_missing_dependency_kinds_rejected(self):
        doc = good()
        doc["resolve"]["nodes"][0]["deps"] = [{"pkg": "p", "name": "p", "dep_kinds": []}]
        with self.assertRaises(ValueError):
            parse_resolution(doc)
