import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kscope import scheduler as S
from kscope.scheduler import Process
from kscope.utils import ValidationError

TEXTBOOK = [Process("P1", 0, 8, 3), Process("P2", 1, 4, 1), Process("P3", 2, 9, 4), Process("P4", 3, 5, 2)]


class TestScheduler(unittest.TestCase):
    # ---- valid inputs: textbook answers
    def test_fcfs_average_waiting(self):
        self.assertAlmostEqual(S.fcfs(TEXTBOOK).avg_waiting, 8.75)

    def test_sjf_average_waiting(self):
        self.assertAlmostEqual(S.sjf(TEXTBOOK).avg_waiting, 7.75)

    def test_srtf_average_waiting(self):
        self.assertAlmostEqual(S.srtf(TEXTBOOK).avg_waiting, 6.5)

    def test_priority_nonpreemptive(self):
        procs = [Process("P1", 0, 10, 3), Process("P2", 0, 1, 1), Process("P3", 0, 2, 4),
                 Process("P4", 0, 1, 5), Process("P5", 0, 5, 2)]
        self.assertAlmostEqual(S.priority_np(procs).avg_waiting, 8.2)

    def test_round_robin_textbook(self):
        procs = [Process("P1", 0, 24), Process("P2", 0, 3), Process("P3", 0, 3)]
        r = S.round_robin(procs, 4)
        self.assertAlmostEqual(r.avg_waiting, 17 / 3)
        self.assertEqual(r.metrics["P2"]["waiting"], 4)

    def test_waiting_equals_turnaround_minus_burst(self):
        for r in S.run_all(TEXTBOOK, 3):
            for p in TEXTBOOK:
                m = r.metrics[p.pid]
                self.assertEqual(m["waiting"], m["turnaround"] - p.burst)

    def test_gantt_covers_all_burst_time(self):
        for r in S.run_all(TEXTBOOK, 3):
            busy = sum(e - s for pid, s, e in r.gantt if pid != "IDLE")
            self.assertEqual(busy, sum(p.burst for p in TEXTBOOK))

    # ---- boundary inputs
    def test_single_process(self):
        r = S.fcfs([Process("A", 0, 5)])
        self.assertEqual(r.avg_waiting, 0)
        self.assertEqual(r.cpu_utilization, 100.0)

    def test_idle_gap_lowers_utilisation(self):
        r = S.fcfs([Process("A", 0, 2), Process("B", 10, 2)])
        self.assertIn(("IDLE", 2, 10), r.gantt)
        self.assertAlmostEqual(r.cpu_utilization, 100 * 4 / 12)

    def test_quantum_larger_than_all_bursts_behaves_like_fcfs(self):
        self.assertAlmostEqual(S.round_robin(TEXTBOOK, 100).avg_waiting, S.fcfs(TEXTBOOK).avg_waiting)

    def test_quantum_one(self):
        r = S.round_robin([Process("A", 0, 3), Process("B", 0, 3)], 1)
        self.assertEqual(sum(e - s for _, s, e in r.gantt), 6)

    def test_late_first_arrival(self):
        r = S.fcfs([Process("A", 5, 3)])
        self.assertEqual(r.gantt[0], ("IDLE", 0, 5))

    # ---- invalid inputs
    def test_zero_quantum_rejected(self):
        with self.assertRaises(ValidationError):
            S.round_robin(TEXTBOOK, 0)

    def test_empty_list_rejected(self):
        with self.assertRaises(ValidationError):
            S.fcfs([])

    def test_duplicate_pid_rejected(self):
        with self.assertRaises(ValidationError):
            S.fcfs([Process("A", 0, 1), Process("A", 1, 1)])

    def test_unknown_algorithm(self):
        with self.assertRaises(ValidationError):
            S.run_one("magic", TEXTBOOK)


if __name__ == "__main__":
    unittest.main()