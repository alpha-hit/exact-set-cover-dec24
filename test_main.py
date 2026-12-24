"""Tests for the exact set cover solver: sample, edge cases, brute force."""

import itertools
import random
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from main import solve_case  # noqa: E402


def brute_force(u, masks):
    full = (1 << u) - 1
    for k in range(len(masks) + 1):
        for combo in itertools.combinations(masks, k):
            union = 0
            for m in combo:
                union |= m
            if union == full:
                return k
    return -1


class TestSolver(unittest.TestCase):
    def test_sample_via_stdin(self):
        sample = ("2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n"
                  "4 3\n2 0 1\n2 1 2\n1 0\n")
        result = subprocess.run(
            [sys.executable, str(Path(__file__).parent / "main.py")],
            input=sample, capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.split(), ["2", "-1"])

    def test_edge_cases(self):
        self.assertEqual(solve_case(1, [0b1]), 1)
        self.assertEqual(solve_case(1, [0]), -1)
        self.assertEqual(solve_case(3, [0b111, 0b001]), 1)
        self.assertEqual(solve_case(3, [0b001, 0b010, 0b100]), 3)
        self.assertEqual(solve_case(4, [0b0011, 0b1100, 0b1111]), 1)
        self.assertEqual(solve_case(4, [0b0011, 0b0110]), -1)

    def test_against_brute_force(self):
        rng = random.Random(20261225)
        for _ in range(400):
            u = rng.randint(1, 14)
            m = rng.randint(1, 18)
            masks = []
            for _ in range(m):
                style = rng.randrange(3)
                if style == 0:
                    masks.append(sum(1 << e for e in range(u)
                                     if rng.random() < 0.3))
                elif style == 1:
                    k = rng.randint(0, min(u, 6))
                    masks.append(sum(1 << e for e in rng.sample(range(u), k))
                                 if k else 0)
                else:
                    masks.append(rng.randrange(1 << u))
            self.assertEqual(solve_case(u, masks), brute_force(u, masks))


if __name__ == "__main__":
    unittest.main()
