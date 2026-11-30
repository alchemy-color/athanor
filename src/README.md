# src: what each script is for

Environment for all scripts: `PY` (the spektrafilm Python), `SPEKTRA_LUTS` (spektrafilm's `data/luts/spectral_upsampling`),
`SPEKTRA_WORK`, `SPEKTRA_PROJECT` (see each docstring). Every script starts with a docstring giving its usage.

## Build the current table (beta 2.1)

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
| `sweep.py` | Wavelength sweep: spectral colours at saturation s, worst step along the sweep (beta 2.1). |
| `roughness.py`, `purple_lin.py` | Roughness near neutral and in the purples. |
| `atlas.py`, `atlas_all.sh` | Atlas sheets and their metrics (`docs/atlas/<version>/`). |
| `chain/` | Film-frame test: simulated chart → camera → upsampler → film → scan, against the author's scanned negatives (`chain.py`, `eval_all.py`, `chart_extract.py`, `negative_chart_density.py`, `arctic_upsampling.py`). |

## Figures and samples

| Script | Role |
|---|---|
| `make_figures.py` | The README's PNG figures (benchmark, roughness, gamut coverage, Portra balance). |
| `render_photos.py` | The image samples and comparator frames (S-Log3 or DaVinci Intermediate input, any film / paper). |
| `render_charts.py` | Chart images from their i1Pro spectra (`figures/charts/`, `figures/charts.png`). |

## Data readers

| Script | Role |
|---|---|
| `fetch_public_data.py` | Downloads ISSA and Morimoto (not redistributed here). |
| `issa/issa_read.py`, `issa/issa_parse.py` | Read the ISSA archive into spectra at 380–780 nm. |

## History (not needed to rebuild beta 2.1)

Kept so the steps described in the README and CHANGELOG can be repeated.

| Script | Role |
|---|---|
| `build_alchemy2026_a4.py` | Internal alpha 4 builder (the method `build_alchemy2026_a8.py` extends). |
| `smooth_masked.py` | Smoothing with a per-cell pull (internal alphas 9–10). |
| `anchor.py` | ColorChecker Classic pass, tried for beta 2 and not kept (README 5.2). |
| `bench_public.py`, `eval_tables_sg.py` | Earlier benchmarks (alphas 7–8). |
| `loso.py`, `loso_skin.py`, `issa_test.py` | Leave-one-set-out and skin tests used to choose the training sets. |
| `render_samples.py` | Earlier sample renderer (Portra 400), replaced by `render_photos.py`. |
