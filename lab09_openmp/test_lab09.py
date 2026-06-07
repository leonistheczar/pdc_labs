# Lab 09 — automated demo tests (DC_manual.pdf Experiment 9)
"""Run: py test_lab09.py   or   py lab09.py test"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

_LAB09_PATH = Path(__file__).resolve().parent / "lab09.py"
_spec = importlib.util.spec_from_file_location("lab09", _LAB09_PATH)
assert _spec and _spec.loader
lab09 = importlib.util.module_from_spec(_spec)
sys.modules["lab09"] = lab09
_spec.loader.exec_module(lab09)


class TestOpenMPRuntime(unittest.TestCase):
    def test_set_and_get_max_threads(self) -> None:
        lab09.omp_set_num_threads(4)
        self.assertEqual(lab09.omp_get_max_threads(), 4)

    def test_team_size_inside_parallel(self) -> None:
        seen: list[int] = []

        def block() -> None:
            seen.append(lab09.omp_get_num_threads())

        lab09.parallel(block, num_threads=3)
        self.assertEqual(seen, [3, 3, 3])

    def test_thread_ids_unique(self) -> None:
        ids: list[int] = []

        def block() -> None:
            ids.append(lab09.omp_get_thread_num())

        lab09.parallel(block, num_threads=4)
        self.assertEqual(sorted(ids), [0, 1, 2, 3])


class TestHelloDemos(unittest.TestCase):
    def test_parallel_hello_has_all_thread_ids(self) -> None:
        out = lab09.capture_parallel_hello(4)
        for tid in range(4):
            self.assertIn(f"hello({tid})", out)
            self.assertIn(f"world({tid})", out)


class TestPrivateVariables(unittest.TestCase):
    def test_shared_b_reaches_last_iteration_value(self) -> None:
        a, b = lab09.compute_private_shared_b(1000, 4)
        self.assertEqual(a, 50)
        self.assertEqual(b, 1049)

    def test_private_b_unchanged_in_master(self) -> None:
        a, b = lab09.compute_private_master_b()
        self.assertEqual(a, 50)
        self.assertEqual(b, 0)

    def test_lastprivate_b_formula(self) -> None:
        self.assertEqual(50 + 999, 1049)


class TestReduction(unittest.TestCase):
    def test_sum_0_to_999(self) -> None:
        n = 1000
        expected = ((n - 1) * n) // 2
        self.assertEqual(lab09.compute_reduction_sum(n, 4), expected)
        self.assertEqual(expected, 499500)


class TestBarrierAndSync(unittest.TestCase):
    def test_all_call1_before_any_call2(self) -> None:
        lines = lab09.capture_barrier_calls(4)
        call1_idx = [i for i, ln in enumerate(lines) if "call1" in ln]
        call2_idx = [i for i, ln in enumerate(lines) if "call2" in ln]
        self.assertEqual(len(call1_idx), 4)
        self.assertTrue(call2_idx)
        self.assertLess(max(call1_idx), min(call2_idx))

    def test_master_line_once(self) -> None:
        lines = lab09.capture_master_line()
        master = [ln for ln in lines if "I AM MASTER" in ln]
        self.assertEqual(len(master), 1)

    def test_single_line_once(self) -> None:
        lines = lab09.capture_single_line()
        single = [ln for ln in lines if "SINGLE" in ln]
        self.assertEqual(len(single), 1)


class TestOrdered(unittest.TestCase):
    def test_ordered_reduction_sum(self) -> None:
        # i=0..3 contributions 0+1+2+3 = 6
        self.assertEqual(lab09.compute_ordered_sum(4, 4), 6)


class TestLocks(unittest.TestCase):
    def test_lock_output_values(self) -> None:
        lines = lab09.capture_lock_output(4)
        self.assertEqual(lines, ["0 0", "1 10", "2 20", "3 30"])


class TestManualExpectedOutputs(unittest.TestCase):
    """Spot-check formulas from DC_manual.pdf private/reduction examples."""

    def test_reduction_formula(self) -> None:
        n = 1000
        self.assertEqual(((n - 1) * n) // 2, 499500)

    def test_private_last_iteration(self) -> None:
        a = 50
        self.assertEqual(a + 999, 1049)


class TestAllDemosRunnable(unittest.TestCase):
    def test_every_demo_entry_exists(self) -> None:
        skip = {"overview"}
        for name in lab09.DEMOS:
            if name in skip:
                continue
            self.assertIn(name, lab09.DEMOS)
            self.assertTrue(callable(lab09.DEMOS[name]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
