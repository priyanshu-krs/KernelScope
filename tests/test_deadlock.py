import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kscope import deadlock as D
from kscope.utils import ValidationError

NAMES = ["P0", "P1", "P2", "P3", "P4"]
AVAIL = [3, 3, 2]
ALLOC = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
MAX = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]


class TestBankers(unittest.TestCase):
    def test_safe_sequence_textbook(self):
        res = D.is_safe(NAMES, AVAIL, MAX, ALLOC)
        self.assertTrue(res.safe)
        self.assertEqual(res.sequence, ["P1", "P3", "P4", "P0", "P2"])

    def test_need_matrix(self):
        self.assertEqual(D.compute_need(MAX, ALLOC)[0], [7, 4, 3])

    def test_unsafe_state(self):
        res = D.is_safe(["P0", "P1"], [0, 0], [[2, 1], [1, 2]], [[1, 0], [0, 1]])
        self.assertFalse(res.safe)
        self.assertEqual(res.sequence, [])

    def test_request_granted_when_safe(self):
        self.assertTrue(D.request_resources(NAMES, "P1", [1, 0, 2], AVAIL, MAX, ALLOC).granted)

    def test_request_denied_when_unsafe(self):
        res = D.request_resources(NAMES, "P4", [3, 3, 0], AVAIL, MAX, ALLOC)
        self.assertFalse(res.granted)
        self.assertIn("UNSAFE", res.reason)

    def test_request_exceeds_max_claim(self):
        res = D.request_resources(NAMES, "P1", [9, 9, 9], AVAIL, MAX, ALLOC)
        self.assertFalse(res.granted)
        self.assertIn("maximum", res.reason)

    def test_request_exceeds_available_must_wait(self):
        res = D.request_resources(NAMES, "P0", [0, 0, 3], [0, 0, 0], MAX, ALLOC)
        self.assertFalse(res.granted)

    def test_zero_request_is_safe(self):
        self.assertTrue(D.request_resources(NAMES, "P1", [0, 0, 0], AVAIL, MAX, ALLOC).granted)

    def test_unknown_process(self):
        with self.assertRaises(ValidationError):
            D.request_resources(NAMES, "P9", [0, 0, 0], AVAIL, MAX, ALLOC)

    def test_wrong_vector_length(self):
        with self.assertRaises(ValidationError):
            D.request_resources(NAMES, "P1", [1, 0], AVAIL, MAX, ALLOC)

    def test_negative_request(self):
        with self.assertRaises(ValidationError):
            D.request_resources(NAMES, "P1", [-1, 0, 0], AVAIL, MAX, ALLOC)


class TestDetection(unittest.TestCase):
    ALLOC = [[0, 1, 0], [2, 0, 0], [3, 0, 3], [2, 1, 1], [0, 0, 2]]

    def test_no_deadlock(self):
        req = [[0, 0, 0], [2, 0, 2], [0, 0, 0], [1, 0, 0], [0, 0, 2]]
        self.assertEqual(D.detect_deadlock(NAMES, [0, 0, 0], self.ALLOC, req).deadlocked, [])

    def test_deadlock_found(self):
        req = [[0, 0, 0], [2, 0, 2], [0, 0, 1], [1, 0, 0], [0, 0, 2]]
        self.assertEqual(D.detect_deadlock(NAMES, [0, 0, 0], self.ALLOC, req).deadlocked,
                         ["P1", "P2", "P3", "P4"])

    def test_process_holding_nothing_never_deadlocked(self):
        res = D.detect_deadlock(["A"], [0], [[0]], [[5]])
        self.assertEqual(res.deadlocked, [])


if __name__ == "__main__":
    unittest.main()