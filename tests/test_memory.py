import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kscope import memory as M
from kscope.utils import ValidationError, generate_locality_refs

REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


class TestPageReplacement(unittest.TestCase):
    def test_textbook_fault_counts(self):
        self.assertEqual(M.fifo(REFS, 3).faults, 15)
        self.assertEqual(M.lru(REFS, 3).faults, 12)
        self.assertEqual(M.optimal(REFS, 3).faults, 9)

    def test_optimal_is_lower_bound(self):
        for n in range(1, 8):
            opt = M.optimal(REFS, n).faults
            self.assertLessEqual(opt, M.fifo(REFS, n).faults)
            self.assertLessEqual(opt, M.lru(REFS, n).faults)

    def test_belady_anomaly(self):
        self.assertEqual(M.fifo(BELADY, 3).faults, 9)
        self.assertEqual(M.fifo(BELADY, 4).faults, 10)
        self.assertEqual(M.detect_belady(BELADY, 6)[:2], (3, 4))

    def test_lru_has_no_belady(self):
        curve = M.fault_curve(BELADY, 8)["lru"]
        self.assertEqual(curve, sorted(curve, reverse=True))

    def test_hits_plus_faults_equals_references(self):
        r = M.clock(REFS, 3)
        self.assertEqual(r.hits + r.faults, len(REFS))

    # boundary
    def test_one_frame_every_change_is_a_fault(self):
        self.assertEqual(M.fifo([1, 2, 1, 2], 1).faults, 4)

    def test_enough_frames_only_cold_misses(self):
        self.assertEqual(M.lru(REFS, 10).faults, len(set(REFS)))

    def test_single_reference(self):
        self.assertEqual(M.optimal([5], 2).faults, 1)

    def test_all_same_page(self):
        self.assertEqual(M.fifo([3] * 10, 2).faults, 1)

    # invalid
    def test_zero_frames_rejected(self):
        with self.assertRaises(ValidationError):
            M.fifo(REFS, 0)

    def test_empty_reference_string_rejected(self):
        with self.assertRaises(ValidationError):
            M.lru([], 3)

    def test_non_numeric_frames_rejected(self):
        with self.assertRaises(ValidationError):
            M.fifo(REFS, "abc")

    def test_generated_refs_are_deterministic(self):
        self.assertEqual(generate_locality_refs(50, 8, 1), generate_locality_refs(50, 8, 1))


class TestAllocation(unittest.TestCase):
    BLOCKS, REQS = [100, 500, 200, 300, 600], [212, 417, 112, 426]

    def test_first_fit_fails_on_last_request(self):
        self.assertEqual(M.allocate("first", self.BLOCKS, self.REQS).failed, [426])

    def test_best_fit_places_everything(self):
        self.assertEqual(M.allocate("best", self.BLOCKS, self.REQS).failed, [])

    def test_request_larger_than_every_block(self):
        self.assertEqual(M.allocate("first", [10, 20], [50]).failed, [50])

    def test_bad_strategy(self):
        with self.assertRaises(ValidationError):
            M.allocate("random", self.BLOCKS, self.REQS)


if __name__ == "__main__":
    unittest.main()