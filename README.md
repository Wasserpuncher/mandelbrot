# mandelbrot

A Mandelbrot-set renderer in **pure Python** (standard library only, no
dependencies). It produces a real image file and is anchored by tests
against well-known mathematical facts about the Mandelbrot set.

## What it does

- Escape-time iteration `z = z*z + c`, starting from `z = 0`, with escape
  radius 2 (`|z| > 2` guarantees divergence).
- `escape_count(c, max_iter)` returns the iteration count at escape, or
  `max_iter` if the point never escapes ("in the set").
- `in_set(c, max_iter)` -> bool.
- `render(width, height, xmin, xmax, ymin, ymax, max_iter)` -> a 2D array
  (list of rows) of escape counts, in image order (row 0 = top / ymax).
- **Image output:** `write_pgm(path, grid, max_iter)` writes a valid binary
  **PGM (P5)** grayscale image. `write_ppm(...)` writes a binary **PPM (P6)**
  colour image. Both are trivial, uncompressed formats recognised by `file`
  and any common image viewer.
- ASCII preview to the terminal.
- Closed-form membership helpers `in_main_cardioid(c)` and
  `in_period2_bulb(c)` (used to cross-check the iterative result).

## Usage

```sh
python3 mandelbrot.py out.pgm            # default 200x150, max_iter=100
python3 mandelbrot.py out.pgm 800 600 200
python3 mandelbrot.py out.ppm 400 300    # .ppm -> colour PPM
```

The default view frames the whole set: x in [-2.5, 1.0], y in [-1.25, 1.25].
An ASCII preview is printed after the file is written.

## Tests

```sh
python3 -m unittest -v
```

The test suite is hermetic (no network, temp files only) and checks:

- **Known membership facts.** A dozen-plus points with unambiguous
  membership: `c=0`, `c=-1`, `c=-0.5`, `c=0.25` (cusp) and others are IN the
  set; `c=2`, `c=0.3+0.6j`, `c=1+1j` and others are OUT.
- **`c=0` never escapes** and **`c=2` escapes in < 5 iterations.**
- **`|c| > 2` is always outside** — 500 random points with `|c| > 2`.
- **Closed-form cross-check.** Random points that satisfy the main-cardioid
  or period-2-bulb formula are confirmed to be IN the set by iteration.
- **Determinism.** `render(...)` yields byte-identical arrays across calls
  (SHA-256 compared against itself).
- **PGM/PPM well-formedness.** Correct `P5`/`P6` header, dimensions, and body
  length (`width*height` bytes for PGM, `*3` for PPM).
- **Interior sanity.** The default framing contains a substantial black
  interior (between 10% and 90% of pixels).

## What it does NOT do

- **Escape-time rendering only.** No distance-estimation, no boundary tracing,
  no normal-mapped/smooth-iteration shading beyond a simple grayscale/colour
  ramp.
- **No anti-aliasing / supersampling.** One sample per pixel.
- **No deep zoom.** Uses ordinary double-precision floats; there is no
  perturbation theory or arbitrary-precision arithmetic, so deep zooms lose
  precision like any naive `double` implementation.
- **Grayscale PGM by default** (colour PPM is opt-in via a `.ppm` path). It
  does **not** write a colourful PNG by default. (No PNG support at all in
  this version — the description's optional PNG-via-zlib was not implemented;
  PGM/PPM are used instead.)
- **Not optimised for speed.** Pure Python, one point at a time, no NumPy, no
  vectorisation, no multiprocessing. Fine for modest sizes; slow for large
  high-iteration renders.

## License

MIT. See [LICENSE](LICENSE).
