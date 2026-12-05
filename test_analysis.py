import unittest

from analysis import ranking_reference, score_query


class LargestBaselineTests(unittest.TestCase):
    def test_uses_the_query_before_size(self):
        # G2 is bigger, but only G1 uses both query techniques
        profiles = {"G1": {"T1", "T2"}, "G2": {"T1", "T3", "T4", "T5"}}
        row = score_query({"T1", "T2"}, "G1", ranking_reference(profiles))
        self.assertEqual(row["largest_top1"], 1)

    def test_breaks_ties_by_size(self):
        # Both groups use the only query technique, so the bigger one ranks first
        profiles = {"G1": {"T1"}, "G2": {"T1", "T2", "T3"}}
        reference = ranking_reference(profiles)
        self.assertEqual(score_query({"T1"}, "G2", reference)["largest_top1"], 1)
        self.assertEqual(score_query({"T1"}, "G1", reference)["largest_top1"], 0)


if __name__ == "__main__":
    unittest.main()
