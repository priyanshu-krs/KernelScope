"""Input-file validation, Bash bridge and end-to-end CLI behaviour."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kscope import utils
from kscope.utils import BashError, ValidationError

MAIN = [sys.executable, str(ROOT / "main.py")]


def run_cli(*args, stdin=None):
    return subprocess.run(MAIN + list(args), capture_output=True, text=True, input=stdin, timeout=60, cwd=ROOT)


class TestLoaders(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def write(self, name, text):
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_valid_process_file(self):
        procs = utils.load_processes(self.write("ok.csv", "pid,arrival,burst,priority\nA,0,5,1\n"))
        self.assertEqual(procs[0].burst, 5)

    def test_missing_file(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.tmp / "nope.csv")

    def test_empty_file(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.write("empty.csv", ""))

    def test_bad_header(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.write("h.csv", "a,b,c\n1,2,3\n"))

    def test_negative_burst(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.write("n.csv", "pid,arrival,burst\nA,0,-3\n"))

    def test_zero_burst(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.write("z.csv", "pid,arrival,burst\nA,0,0\n"))

    def test_text_in_number_column(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.write("t.csv", "pid,arrival,burst\nA,zero,3\n"))

    def test_duplicate_pid(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.write("d.csv", "pid,arrival,burst\nA,0,3\nA,1,2\n"))

    def test_header_only_file(self):
        with self.assertRaises(ValidationError):
            utils.load_processes(self.write("ho.csv", "pid,arrival,burst\n"))

    def test_page_refs_with_comments_and_commas(self):
        self.assertEqual(utils.load_page_refs(self.write("p.txt", "# note\n1, 2 3\n4")), [1, 2, 3, 4])

    def test_page_refs_negative_page(self):
        with self.assertRaises(ValidationError):
            utils.load_page_refs(self.write("p2.txt", "1 -2 3"))

    def test_invalid_json(self):
        with self.assertRaises(ValidationError):
            utils.load_json(self.write("bad.json", "{not json"))

    def test_disk_request_out_of_range(self):
        data = {"head": 5, "cylinders": 10, "requests": [3, 10]}
        with self.assertRaises(ValidationError):
            utils.load_disk(self.write("d.json", json.dumps(data)))

    def test_disk_head_out_of_range(self):
        data = {"head": 50, "cylinders": 10, "requests": [3]}
        with self.assertRaises(ValidationError):
            utils.load_disk(self.write("d2.json", json.dumps(data)))

    def test_disk_bad_direction(self):
        data = {"head": 1, "cylinders": 10, "requests": [3], "direction": "sideways"}
        with self.assertRaises(ValidationError):
            utils.load_disk(self.write("d3.json", json.dumps(data)))

    def test_deadlock_allocation_above_max(self):
        data = {"processes": ["A"], "resources": ["R"], "available": [1], "allocation": [[5]], "max": [[2]]}
        with self.assertRaises(ValidationError):
            utils.load_deadlock_state(self.write("dl.json", json.dumps(data)))

    def test_deadlock_matrix_shape_mismatch(self):
        data = {"processes": ["A", "B"], "resources": ["R"], "available": [1], "allocation": [[1]], "max": [[2]]}
        with self.assertRaises(ValidationError):
            utils.load_deadlock_state(self.write("dl2.json", json.dumps(data)))


class TestBashBridge(unittest.TestCase):
    def test_sysinfo_script_returns_key_values(self):
        out = utils.run_script("sysinfo.sh")
        self.assertIn("cpu_cores=", out)

    def test_missing_script(self):
        with self.assertRaises(BashError):
            utils.run_script("does_not_exist.sh")

    def test_capture_workload_rejects_bad_n(self):
        with self.assertRaises(BashError):
            utils.run_script("capture_workload.sh", "abc")


class TestCLI(unittest.TestCase):
    def test_schedule_success(self):
        r = run_cli("schedule", "--file", "data/scheduling/textbook_4proc.csv")
        self.assertEqual(r.returncode, 0)
        self.assertIn("SRTF", r.stdout)

    def test_missing_file_gives_clean_error(self):
        r = run_cli("schedule", "--file", "nope.csv")
        self.assertEqual(r.returncode, 2)
        self.assertIn("[ERROR]", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_invalid_quantum(self):
        r = run_cli("schedule", "--file", "data/scheduling/textbook_4proc.csv", "--quantum", "0")
        self.assertEqual(r.returncode, 2)

    def test_request_mode_without_pid(self):
        r = run_cli("deadlock", "--file", "data/deadlock/banker_safe.json", "--mode", "request")
        self.assertEqual(r.returncode, 2)

    def test_detect_mode_on_file_without_request_matrix(self):
        r = run_cli("deadlock", "--file", "data/deadlock/banker_safe.json", "--mode", "detect")
        self.assertEqual(r.returncode, 2)

    def test_menu_survives_invalid_choices_and_exits(self):
        r = run_cli(stdin="abc\n99\n1\n99\n0\n")
        self.assertEqual(r.returncode, 0)
        self.assertIn("[ERROR]", r.stdout)
        self.assertIn("Goodbye", r.stdout)

    def test_menu_closed_input_exits_cleanly(self):
        r = run_cli(stdin="")
        self.assertEqual(r.returncode, 0)

    def test_activity_log_written(self):
        run_cli("disk", "--file", "data/disk/classic_8.json")
        self.assertTrue((ROOT / "logs" / "activity.log").is_file())


if __name__ == "__main__":
    unittest.main()
    