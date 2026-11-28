import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kscope import disk as K
from kscope.utils import ValidationError

REQ, HEAD, CYL = [98, 183, 37, 122, 14, 124, 65, 67], 53, 200


class TestDisk(unittest.TestCase):
    def test_textbook_totals(self):
        got = {r.algorithm: r.total_movement for r in K.run_disk_all(REQ, HEAD, CYL, "up")}
        self.assertEqual(got, {"FCFS": 640, "SSTF": 236, "SCAN": 331, "C-SCAN": 382, "LOOK": 299, "C-LOOK": 322})

    def test_excluding_return_jump(self):
        self.assertEqual(K.clook(REQ, HEAD, CYL, "up", count_return=False).total_movement, 153)
        self.assertEqual(K.cscan(REQ, HEAD, CYL, "up", count_return=False).total_movement, 183)

    def test_every_request_is_served_exactly_once(self):
        for r in K.run_disk_all(REQ, HEAD, CYL, "down"):
            self.assertEqual(sorted(r.served), sorted(REQ))

    def test_scan_down_direction(self):
        r = K.scan(REQ, HEAD, CYL, "down")
        self.assertEqual(r.served[:2], [37, 14])
        self.assertEqual(r.total_movement, 53 + 183)

    def test_sstf_never_worse_than_fcfs_here(self):
        self.assertLess(K.sstf(REQ, HEAD, CYL).total_movement, K.fcfs(REQ, HEAD, CYL).total_movement)

    # boundary
    def test_single_request(self):
        r = K.fcfs([10], 10, 100)
        self.assertEqual(r.total_movement, 0)
        self.assertEqual(r.avg_seek, 0)

    def test_head_and_requests_on_edges(self):
        got = {r.algorithm: r.total_movement for r in K.run_disk_all([0, 199, 100], 0, 200, "up")}
        self.assertEqual(got["FCFS"], 298)
        self.assertEqual(got["SCAN"], 199)
        self.assertEqual(got["C-SCAN"], 398)

    def test_all_requests_on_one_side(self):
        r = K.look([10, 20, 30], 50, 100, "up")
        self.assertEqual(r.served, [30, 20, 10])

    def test_duplicate_requests(self):
        r = K.fcfs([5, 5, 5], 5, 10)
        self.assertEqual(r.total_movement, 0)

    # invalid
    def test_unknown_algorithm(self):
        with self.assertRaises(ValidationError):
            K.run_disk_one("zigzag", REQ, HEAD, CYL)


if __name__ == "__main__":
    unittest.main()