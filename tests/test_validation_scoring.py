import unittest

from muqattaat_theory.scoring import (
    boundary_score,
    deterministic_random_boundaries,
    discourse_marker_boundaries,
    ensure_annotation_usable,
    equal_size_boundaries,
    equal_size_ranges,
    ranges_from_boundaries,
    segment_overlap_score,
    theme_crossing_rate,
)


class BoundaryScoringTests(unittest.TestCase):
    def test_exact_boundary_match_scores_full_credit(self):
        score = boundary_score(predicted=[26, 48, 74], observed=[26, 48, 74])

        self.assertEqual(3, score.exact)
        self.assertEqual(0, score.near)
        self.assertEqual(0, score.miss)
        self.assertEqual(1.0, score.score)

    def test_off_by_one_boundary_scores_partial_credit(self):
        score = boundary_score(predicted=[26], observed=[27])

        self.assertEqual(0, score.exact)
        self.assertEqual(1, score.near)
        self.assertEqual(0, score.miss)
        self.assertEqual(0.5, score.score)

    def test_missing_boundary_scores_zero(self):
        score = boundary_score(predicted=[26], observed=[40])

        self.assertEqual(0, score.exact)
        self.assertEqual(0, score.near)
        self.assertEqual(1, score.miss)
        self.assertEqual(0.0, score.score)

    def test_annotation_denominator_penalizes_omitted_observed_boundaries(self):
        score = boundary_score(predicted=[26], observed=[26, 48])

        self.assertEqual(1, score.exact)
        self.assertEqual(0, score.near)
        self.assertEqual(0, score.miss)
        self.assertEqual(1, score.omitted)
        self.assertEqual(0.5, score.score)


class SegmentOverlapTests(unittest.TestCase):
    def test_identical_segments_score_full_overlap(self):
        score = segment_overlap_score(predicted=[(1, 10), (11, 20)], observed=[(1, 10), (11, 20)])

        self.assertEqual(1.0, score)

    def test_partial_segments_score_fractional_overlap(self):
        score = segment_overlap_score(predicted=[(1, 10)], observed=[(6, 15)])

        self.assertEqual(1 / 3, score)


class BaselineControlTests(unittest.TestCase):
    def test_equal_size_boundaries_are_deterministic(self):
        self.assertEqual([22, 44, 66], equal_size_boundaries(total_verses=88, segment_count=4))

    def test_equal_size_ranges_cover_all_verses(self):
        self.assertEqual([(1, 22), (23, 44), (45, 66), (67, 88)], equal_size_ranges(total_verses=88, segment_count=4))

    def test_seeded_random_boundaries_are_deterministic(self):
        first = deterministic_random_boundaries(total_verses=88, boundary_count=3, seed=38)
        second = deterministic_random_boundaries(total_verses=88, boundary_count=3, seed=38)

        self.assertEqual(first, second)
        self.assertEqual(sorted(first), first)

    def test_discourse_marker_boundaries_pick_strongest_frozen_markers(self):
        verses = ["Opening", "Say, reset the address", "And remember a new story", "Plain continuation"]

        self.assertEqual(
            [1, 2],
            discourse_marker_boundaries(
                verse_texts=verses,
                boundary_count=2,
                marker_weights={"Say": 5, "And remember": 4},
            ),
        )

    def test_ranges_from_boundaries_cover_all_verses(self):
        self.assertEqual([(1, 26), (27, 48), (49, 88)], ranges_from_boundaries([26, 48], total_verses=88))


class ThemeCrossingTests(unittest.TestCase):
    def test_theme_crossing_detects_substantial_second_theme(self):
        rate = theme_crossing_rate(predicted=[(1, 20)], observed=[(1, 12), (13, 20)])

        self.assertEqual((1.0, 1.0), rate)

    def test_theme_crossing_ignores_minor_boundary_drift(self):
        rate = theme_crossing_rate(predicted=[(1, 20)], observed=[(1, 18), (19, 20)])

        self.assertEqual((0.0, 0.0), rate)


class AnnotationValidationTests(unittest.TestCase):
    def test_clean_annotation_packet_is_accepted(self):
        ensure_annotation_usable(
            {
                "surah": "Sad",
                "major_ranges": [(1, 26), (27, 48)],
                "contaminated": False,
                "evidence": "blind annotation",
            }
        )

    def test_contaminated_annotation_packet_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "contaminated"):
            ensure_annotation_usable(
                {
                    "surah": "Sad",
                    "major_ranges": [(1, 26)],
                    "contaminated": True,
                    "evidence": "saw predictions",
                }
            )

    def test_missing_annotation_ranges_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "major_ranges"):
            ensure_annotation_usable({"surah": "Sad", "contaminated": False})


if __name__ == "__main__":
    unittest.main()
