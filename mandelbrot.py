#!/usr/bin/env python3
"""Mandelbrot renderer in pure Python (standard library only).

Escape-time algorithm: for each complex point c we iterate

    z_{n+1} = z_n^2 + c,   z_0 = 0

and count how many iterations pass before |z| > 2 (the escape radius).
A point that never escapes within ``max_iter`` iterations is treated as a
member of the Mandelbrot set.

Outputs a valid binary PGM (P5) grayscale image. Optionally a PPM (P6)
colour image. No external dependencies.
"""

from __future__ import annotations

import sys


# Once |z| > 2 the orbit is guaranteed to diverge, so 2 is the escape radius.
ESCAPE_RADIUS = 2.0
ESCAPE_RADIUS_SQ = ESCAPE_RADIUS * ESCAPE_RADIUS


def escape_count(c: complex, max_iter: int) -> int:
    """Return the number of iterations before ``c`` escapes.

    Iterates ``z = z*z + c`` starting from ``z = 0``. Returns the iteration
    index at which ``|z| > 2`` (the escape radius). If the point never
    escapes within ``max_iter`` iterations, ``max_iter`` is returned, which
    is interpreted as "inside the set".

    We compare squared magnitudes to avoid an unnecessary square root.
    """
    z_re = 0.0
    z_im = 0.0
    c_re = c.real
    c_im = c.imag
    for n in range(max_iter):
        # z*z + c using explicit real/imaginary arithmetic
        z_re2 = z_re * z_re
        z_im2 = z_im * z_im
        if z_re2 + z_im2 > ESCAPE_RADIUS_SQ:
            return n
        new_re = z_re2 - z_im2 + c_re
        new_im = 2.0 * z_re * z_im + c_im
        z_re = new_re
        z_im = new_im
    return max_iter


def in_set(c: complex, max_iter: int) -> bool:
    """True if ``c`` does not escape within ``max_iter`` iterations."""
    # escape_count checks z before each update and caps the result at its limit.
    # Include the check of z after the final requested update.
    return escape_count(c, max_iter + 1) > max_iter


def in_main_cardioid(c: complex) -> bool:
    """True if ``c`` lies inside the main cardioid of the Mandelbrot set.

    Closed-form membership test. A point in the main cardioid is provably
    inside the set (bounded orbit), so no iteration is needed.

    Condition: with q = (c - 1/4), the point is in the cardioid iff
        |q| * (|q| + Re(q)) < Im(c)^2 / 4
    (equivalently q*(q + 1/4) has real part < ... ); we use the standard
    form  q = (x - 1/4)^2 + y^2 ; q*(q + (x - 1/4)) < y^2/4 .
    """
    x = c.real
    y = c.imag
    q = (x - 0.25) * (x - 0.25) + y * y
    return q * (q + (x - 0.25)) < 0.25 * y * y


def in_period2_bulb(c: complex) -> bool:
    """True if ``c`` lies inside the period-2 bulb (disc around -1).

    Closed form: (x + 1)^2 + y^2 < 1/16.
    """
    x = c.real
    y = c.imag
    return (x + 1.0) * (x + 1.0) + y * y < 0.0625


def render(width: int, height: int,
           xmin: float, xmax: float, ymin: float, ymax: float,
           max_iter: int) -> list[list[int]]:
    """Render the region to a 2D array (rows of escape counts).

    Row 0 corresponds to ``ymax`` (top of the image), so the returned array
    is in image order (top-to-bottom). Deterministic: identical inputs yield
    an identical array.
    """
    if width < 1 or height < 1:
        raise ValueError("width and height must be >= 1")
    grid: list[list[int]] = []
    dx = (xmax - xmin) / (width - 1) if width > 1 else 0.0
    dy = (ymax - ymin) / (height - 1) if height > 1 else 0.0
    for row in range(height):
        y = ymax - row * dy
        line: list[int] = []
        for col in range(width):
            x = xmin + col * dx
            line.append(escape_count(complex(x, y), max_iter))
        grid.append(line)
    return grid


def _to_gray(count: int, max_iter: int) -> int:
    """Map an escape count to a 0..255 grayscale value.

    Interior (count == max_iter) is black (0). Points that escape early are
    bright; points that escape late fade toward the interior.
    """
    if count >= max_iter:
        return 0
    # Escaped: scale so quick escapers are bright.
    return 255 - int(255 * count / max_iter)


def write_pgm(path: str, grid: list[list[int]], max_iter: int) -> None:
    """Write ``grid`` as a binary PGM (P5) grayscale image."""
    height = len(grid)
    width = len(grid[0]) if height else 0
    header = f"P5\n{width} {height}\n255\n".encode("ascii")
    body = bytearray(width * height)
    i = 0
    for line in grid:
        for count in line:
            body[i] = _to_gray(count, max_iter)
            i += 1
    with open(path, "wb") as fh:
        fh.write(header)
        fh.write(body)


def _color(count: int, max_iter: int) -> tuple[int, int, int]:
    """Map an escape count to an (r, g, b) triple."""
    if count >= max_iter:
        return (0, 0, 0)
    t = count / max_iter
    r = int(255 * (t ** 0.5))
    g = int(255 * (t ** 1.5))
    b = int(255 * (0.5 + 0.5 * t))
    return (r, g, b)


def write_ppm(path: str, grid: list[list[int]], max_iter: int) -> None:
    """Write ``grid`` as a binary PPM (P6) colour image."""
    height = len(grid)
    width = len(grid[0]) if height else 0
    header = f"P6\n{width} {height}\n255\n".encode("ascii")
    body = bytearray(width * height * 3)
    i = 0
    for line in grid:
        for count in line:
            r, g, b = _color(count, max_iter)
            body[i] = r
            body[i + 1] = g
            body[i + 2] = b
            i += 3
    with open(path, "wb") as fh:
        fh.write(header)
        fh.write(body)


_ASCII_RAMP = " .:-=+*#%@"


def ascii_preview(grid: list[list[int]], max_iter: int) -> str:
    """Return an ASCII-art preview of the grid."""
    lines = []
    n = len(_ASCII_RAMP)
    for row in grid:
        chars = []
        for count in row:
            if count >= max_iter:
                chars.append("@")  # interior
            else:
                idx = int((count / max_iter) * (n - 1))
                chars.append(_ASCII_RAMP[idx])
        lines.append("".join(chars))
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: python mandelbrot.py out.pgm [width] [height] [max_iter]",
              file=sys.stderr)
        return 2
    path = argv[1]
    width = int(argv[2]) if len(argv) > 2 else 200
    height = int(argv[3]) if len(argv) > 3 else 150
    max_iter = int(argv[4]) if len(argv) > 4 else 100

    # Classic view of the whole set.
    xmin, xmax = -2.5, 1.0
    ymin, ymax = -1.25, 1.25

    grid = render(width, height, xmin, xmax, ymin, ymax, max_iter)

    if path.lower().endswith(".ppm"):
        write_ppm(path, grid, max_iter)
    else:
        write_pgm(path, grid, max_iter)
    print(f"wrote {path} ({width}x{height}, max_iter={max_iter})")

    # Small ASCII preview to the terminal (independent low-res render).
    preview = render(70, 30, xmin, xmax, ymin, ymax, max_iter)
    print(ascii_preview(preview, max_iter))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
