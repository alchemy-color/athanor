# src: what each script is for

Environment for all scripts: `PY` (the spektrafilm Python), `SPEKTRA_LUTS` (spektrafilm's `data/luts/spectral_upsampling`),
`SPEKTRA_WORK`, `SPEKTRA_PROJECT`, and for some scripts `REPO`, `A27` (cache folder), `GE_SPECTRUM`, `SG_FILE` (see each
docstring). Every script starts with a docstring giving its usage.

## Build the current table (Athanor 2027)

| Script | Role |
|---|---|
| `build_athanor2027.sh` | **Athanor 2027**: training sets (`athanor2027/data27.py`), whole-table solve, rim (`rim3.py`), colour fix (`expfix.py`). Reproduces `tables/athanor2027_*` bit for bit. |
| `athanor2027/sp.py` | Grid, thin-plate penalty, interpolation matrix, training sets and extra spectra. |
| `athanor2027/a27.py` | The solver: spline fit alternated with the per-cell exact-colour projection, film term, leaf weight. |
| `athanor2027/sp2.py`, `bank.py` | Film exposure functionals (stored in `data/athanor2027/`), and the film bank they come from. |
| `athanor2027/build.py` | Builds a table from `key=value` settings (weights, beta, mu, extras). |
| `athanor2027/hold.py`, `ev.py` | Held-out scores and the release criterion (paired bootstrap vs Arctic and Hanatos, 7 lights); scores of any table. |
| `athanor2027/fol.py` | Foliage check on the green pixels of real frames. |
| `athanor2027/_env.py` | Paths (defaults from the repository; caches in `$SPEKTRA_WORK/athanor2027` or `$A27`). |

## Build beta 2.1 and beta 2

| Script | Role |
|---|---|
| `build_beta2_1.sh` | **Beta 2.1**: runs `build_beta2.sh` if needed, then `rim3.py` and `expfix.py`. |
| `build_beta2.sh` | Beta 2: per-cell solution, smoothing, purple step, rim (`rim.py`), colour fix (`fixcolour.py`). |
| `build_alchemy2026_a8.py` | Per-cell solver: local log-reflectance PCA prior, exact chromaticity (HR-1 pooling via `A8_POOL`). |
| `tails.py` | Completes spectra measured only to 730 nm (i1Pro) or 700 / 740 nm (ISSA) from real full-range spectra. |
| `smooth_all_a7.py` | Constrained smoothing of the whole table (each cell held to its exact colour). |
| `blend_purple.py` | Purple step: saturated non-spectral purples blended toward a smoother chart-only table. |
| `rim3.py` | Beta 2.1 rim: ray mix of the table at 90 % saturation and the 5 nm locus spectrum; outside cells filled. |
| `expfix.py` | Exact colour without clipping: R → R·exp(c·A) (Newton), floored projection as fallback. |
| `rim.py`, `fixcolour.py` | Beta 2's rim (sigmoid-polynomial fits) and colour fix (clipped projection); kept to rebuild beta 2. |
| `build_var.sh` | Test variants of beta 2 (env knobs `A8_POOL`, `A8_POOL_NAT`, `A8_POOL_ISSA`, `A8_BW`). |

## Evaluate

| Script | Role |
|---|---|
| `bench_final.py` | Spectral benchmark on measured sets (5 films, D65 and tungsten), with bootstrap intervals. |
| `heldout_clean.py` | Held-out estimates for the sets Athanor trains on (point solves, sets left out). |
| `gate.py` | Character checks: sky chroma, yellow → green separation, crimson hue. |
| `rim_slices.py` | Table slices at six wavelengths, one row per table (`figures/rim_slices.png`). |
| `sweep.py` | Wavelength sweep: spectral colours at saturation s, worst step along the sweep. |
| `roughness.py`, `purple_lin.py` | Roughness near neutral and in the purples. |
| `sample_stats.py` | Colour statistics of the image samples on the same pixels of each render (hue, chroma, spread); writes the comparator's "what to look for" lines and `docs/sample_stats.json`. |
| `interp10.py` | Effect of bringing the i1Pro's 10 nm readings to 5 nm (linear against cubic / PCHIP) on film exposures. |
| `smoothness.py` | Smoothness on a uniform xy lattice through the cubic lookup, five films: ripple, curvature, spectral jaggedness by region (`figures/smoothness.png`, `.json`). |
| `backlight_figure.py` | Draws `figures/backlight_check.png` from the iPad primaries and `data/results/crossval_2026-12-17.txt`. |
| `atlas.py`, `atlas_all.sh` | Atlas sheets and their metrics (`docs/atlas/<version>/`). |
| `chain/` | Film-frame test: simulated chart → camera → upsampler → film → scan, against the author's scanned negatives (`chain.py`, `eval_all.py`, `chart_extract.py`, `negative_chart_density.py`, `arctic_upsampling.py`). |

## Figures and samples

| Script | Role |
|---|---|
| `make_figures.py` | The README's PNG figures (benchmark, roughness, gamut coverage, Portra balance). |
| `render_samples_all.sh`, `render_photos.py` | The image samples and comparator frames (every frame with its settings; S-Log3 or DaVinci Intermediate input, any film / paper). |
| `render_charts.py` | Chart images from their i1Pro spectra (`figures/charts/`, `figures/charts.png`). |

## Data readers

| Script | Role |
|---|---|
| `fetch_public_data.py` | Downloads ISSA and Morimoto (not redistributed here). |
| `issa/issa_read.py`, `issa/issa_parse.py` | Read the ISSA archive into spectra at 380–780 nm. |

## History (not needed to rebuild the tables above)

Kept so the steps described in the README and CHANGELOG can be repeated.

| Script | Role |
|---|---|
| `build_alchemy2026_a4.py` | Internal alpha 4 builder (the method `build_alchemy2026_a8.py` extends). |
| `smooth_masked.py` | Smoothing with a per-cell pull (internal alphas 9–10). |
| `anchor.py` | ColorChecker Classic pass, tried for beta 2 and not kept (README 5.2). |
| `bench_public.py`, `eval_tables_sg.py` | Earlier benchmarks (alphas 7–8). |
| `loso.py`, `loso_skin.py`, `issa_test.py` | Leave-one-set-out and skin tests used to choose the training sets. |
| `render_samples.py` | Earlier sample renderer (Portra 400), replaced by `render_photos.py`. |
