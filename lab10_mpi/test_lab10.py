# Lab 10 — automated tests (DC_manual.pdf Experiment 10)
"""Run: py test_lab10.py   or   py lab10.py test"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

_LAB10_PATH = Path(__file__).resolve().parent / "lab10.py"
_spec = importlib.util.spec_from_file_location("lab10", _LAB10_PATH)
assert _spec and _spec.loader
lab10 = importlib.util.module_from_spec(_spec)
sys.modules["lab10"] = lab10
_spec.loader.exec_module(lab10)


def _sieve(maximum: int) -> list[int]:
    if maximum < 2:
        return []
    is_p = [True] * (maximum + 1)
    is_p[0] = is_p[1] = False
    for i in range(2, int(maximum**0.5) + 1):
        if is_p[i]:
            for j in range(i * i, maximum + 1, i):
                is_p[j] = False
    return [i for i in range(2, maximum + 1) if is_p[i]]


class TestSumarray(unittest.TestCase):
    def test_sum_1_to_40(self) -> None:
        total, expected = lab10.compute_sumarray(40, 4)
        self.assertEqual(total, expected)
        self.assertEqual(expected, 820.0)

    def test_is_prime_small(self) -> None:
        self.assertTrue(lab10.is_prime(2))
        self.assertTrue(lab10.is_prime(17))
        self.assertFalse(lab10.is_prime(15))


class TestPrimesMPI(unittest.TestCase):
    def test_primes_up_to_30(self) -> None:
        got = lab10.find_primes_mpi(30, 4)
        self.assertEqual(got, _sieve(30))

    def test_primes_up_to_100(self) -> None:
        got = lab10.find_primes_mpi(100, 4)
        self.assertEqual(got, _sieve(100))


class TestTokenRing(unittest.TestCase):
    def test_token_increments_per_rank(self) -> None:
        n = 4
        # rank0 sends 0; each rank adds 1 -> final = n-1
        self.assertEqual(lab10.capture_token_value(n), n - 1)

    def test_token_three_procs(self) -> None:
        self.assertEqual(lab10.capture_token_value(3), 2)


if __name__ == "__main__":
    unittest.main()
