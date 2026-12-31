#!/usr/bin/env python3
"""Hermetic tests for the Mandelbrot renderer.

Anchored on well-known mathematical facts about the Mandelbrot set:
points in the main cardioid and the period-2 bulb are members; points with
|c| > 2 are never members.
"""

import hashlib
import math
import os
import random
import tempfile
import unittest

import mandelbrot as m


MAX_ITER = 1000


class TestKnownMembership(unittest.TestCase):
    """Points whose membership in the Mandelbrot set is well established."""

    # (c, expected_in_set, human description)
    KNOWN_INSIDE = [
        (0 + 0j, "origin, centre of main cardioid"),
        (-1 + 0j, "period-2 bulb centre"),
        (-0.5 + 0j, "inside main cardioid"),
        (-0.1 + 0j, "inside main cardioid"),
        (0.1 + 0j, "inside main cardioid"),
        (-0.75 + 0j, "cardioid/bulb junction, inside"),
        (-1.0 + 0.05j, "inside period-2 bulb"),
        (-0.12 + 0.65j, "inside a period-3 bulb"),
        (0.25 + 0j, "cusp of cardioid (boundary, stays bounded)"),
        (-0.2 + 0.3j, "inside main cardioid"),
        (0 + 0.5j, "inside main cardioid"),
        (-1.3 + 0j, "inside period-2 antenna region"),
    ]

    KNOWN_OUTSIDE = [
        (2 + 0j, "escapes immediately"),
        (0.3 + 0.6j, "escapes"),
        (1 + 1j, "|c|>1, escapes"),
        (-2.5 + 0j, "left of the set, escapes"),
        (0.5 + 0.5j, "escapes"),
        (-0.75 + 0.4j, "just outside, escapes"),
        (0.4 + 0j, "right of cusp, escapes"),
        (1 + 0j, "escapes"),
    ]

    def test_known_inside(self):
        for c, desc in self.KNOWN_INSIDE:
            with self.subTest(c=c, desc=desc):
                self.assertTrue(
                    m.in_set(c, MAX_ITER),
                    f"{c} ({desc}) should be IN the set",
                )

    def test_known_outside(self):
        for c, desc in self.KNOWN_OUTSIDE:
            with self.subTest(c=c, desc=desc):
                self.assertFalse(
                    m.in_set(c, MAX_ITER),
                    f"{c} ({desc}) should be OUT of the set",
                )

    def test_escape_on_last_update(self):
        self.assertFalse(m.in_set(3 + 0j, 1))
        self.assertTrue(m.in_set(2 + 0j, 1))
        self.assertFalse(m.in_set(2 + 0j, 2))
        self.assertTrue(m.in_set(0j, 1))

    def test_c0_never_escapes(self):
        # z stays exactly 0 forever.
        self.assertEqual(m.escape_count(0 + 0j, MAX_ITER), MAX_ITER)

    def test_c2_escapes_fast(self):
        # 0 -> 2 -> 6 -> ... escapes almost immediately.
        self.assertLess(m.escape_count(2 + 0j, MAX_ITER), 5)

    def test_at_least_a_dozen_points(self):
        self.assertGreaterEqual(
            len(self.KNOWN_INSIDE) + len(self.KNOWN_OUTSIDE), 12
        )


class TestEscapeRadius(unittest.TestCase):
    """|c| > 2 implies the point is always outside the set."""

    def test_large_magnitude_always_outside(self):
        rng = random.Random(12345)
        for _ in range(500):
            r = rng.uniform(2.0001, 50.0)
            theta = rng.uniform(0, 6.283185307179586)
            c = complex(r * math.cos(theta), r * math.sin(theta))
            self.assertGreater(abs(c), 2.0)
            with self.subTest(c=c):
                self.assertFalse(m.in_set(c, 200),
                                 f"|c|={abs(c):.3f} > 2 must be outside")


class TestCardioidFormula(unittest.TestCase):
    """Closed-form cardioid / bulb tests agree with iteration."""

    def test_cardioid_points_are_in_set(self):
        rng = random.Random(999)
        checked = 0
        for _ in range(2000):
            x = rng.uniform(-1.0, 0.5)
            y = rng.uniform(-0.75, 0.75)
            c = complex(x, y)
            if m.in_main_cardioid(c):
                checked += 1
                self.assertTrue(
                    m.in_set(c, MAX_ITER),
                    f"cardioid point {c} must be in the set",
                )
        self.assertGreater(checked, 20, "expected many cardioid samples")

    def test_bulb_points_are_in_set(self):
        rng = random.Random(777)
        checked = 0
        for _ in range(2000):
            x = rng.uniform(-1.3, -0.7)
            y = rng.uniform(-0.3, 0.3)
            c = complex(x, y)
            if m.in_period2_bulb(c):
                checked += 1
                self.assertTrue(
                    m.in_set(c, MAX_ITER),
                    f"bulb point {c} must be in the set",
                )
        self.assertGreater(checked, 20, "expected many bulb samples")


class TestRenderDeterminism(unittest.TestCase):
    """render() is reproducible and the PGM file is well formed."""

    ARGS = (120, 90, -2.5, 1.0, -1.25, 1.25, 80)

    def test_render_is_deterministic(self):
        a = m.render(*self.ARGS)
        b = m.render(*self.ARGS)
        self.assertEqual(a, b)
        ha = hashlib.sha256(repr(a).encode()).hexdigest()
        hb = hashlib.sha256(repr(b).encode()).hexdigest()
        self.assertEqual(ha, hb)

    def test_render_dimensions(self):
        grid = m.render(*self.ARGS)
        self.assertEqual(len(grid), 90)
        for row in grid:
            self.assertEqual(len(row), 120)

    def test_pgm_header_and_length(self):
        width, height = 120, 90
        max_iter = 80
        grid = m.render(width, height, -2.5, 1.0, -1.25, 1.25, max_iter)
        fd, path = tempfile.mkstemp(suffix=".pgm")
        os.close(fd)
        try:
            m.write_pgm(path, grid, max_iter)
            with open(path, "rb") as fh:
                data = fh.read()
            self.assertTrue(data.startswith(b"P5\n"))
            header = f"P5\n{width} {height}\n255\n".encode("ascii")
            self.assertTrue(data.startswith(header))
            body = data[len(header):]
            self.assertEqual(len(body), width * height)
        finally:
            os.remove(path)

    def test_ppm_header_and_length(self):
        width, height = 60, 40
        max_iter = 50
        grid = m.render(width, height, -2.5, 1.0, -1.25, 1.25, max_iter)
        fd, path = tempfile.mkstemp(suffix=".ppm")
        os.close(fd)
        try:
            m.write_ppm(path, grid, max_iter)
            with open(path, "rb") as fh:
                data = fh.read()
            header = f"P6\n{width} {height}\n255\n".encode("ascii")
            self.assertTrue(data.startswith(header))
            body = data[len(header):]
            self.assertEqual(len(body), width * height * 3)
        finally:
            os.remove(path)


class TestInterior(unittest.TestCase):
    """The classic view should contain a substantial black interior."""

    def test_interior_present(self):
        max_iter = 100
        grid = m.render(120, 90, -2.5, 1.0, -1.25, 1.25, max_iter)
        interior = sum(
            1 for row in grid for v in row if v >= max_iter
        )
        total = 120 * 90
        # The set occupies a meaningful fraction of this framing.
        self.assertGreater(interior, 0.1 * total)
        self.assertLess(interior, 0.9 * total)


if __name__ == "__main__":
    unittest.main(verbosity=2)
