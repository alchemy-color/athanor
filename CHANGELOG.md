# Changelog

## 2026 beta 2.1 (2026-11-30)
- **Rim rebuilt** after a wavelength-sweep report by Hanatos (Johannes Hanika), who stepped through beta 2 one wavelength
  at a time and saw discontinuities along the rim. Causes: 744 of about 3,700 rim cells had failed beta 2's per-cell
  sigmoid fit and kept their raw spectra; the fit had almost no penalty left near the locus, so neighbours landed on
  different spectra; and cells outside the locus held leftovers of the build, which spektrafilm's 4 × 4 cubic lookup
  reads for colours from about 96 % saturation on.
- **New rim** (`src/rim3.py`): from 90 % saturation outward, each cell mixes the table's spectrum at 90 % on its ray from
  white with the 5 nm locus spectrum the ray reaches, weighted to land exactly on the cell's colour (fade 90–98 %);
  cells outside the locus take their ray's locus spectrum. Deterministic, no fitting.
- **Wavelength-sweep check** (`src/sweep.py`), worst step in stops along a 400–700 nm sweep: s = 0.95: 0.26 → 0.014;
  s = 0.98: 2.11 → 0.012 (Arctic 2026: 0.034 / 0.066).
- **Unchanged inside 90 % saturation:** character checks, held-out skin / Munsell / UEF scores and the atlas values inside
  the sRGB triangle are identical to beta 2, and every photographic sample renders identically. The rim itself is
  sharper along rays (LUT ray max, Portra 400 D55, 1.40 → 2.69) and cells with a zero band rise 8 % → 9 %
  (locus spectra are narrow by nature). A first version starting at 85 % worsened kinks inside the sRGB triangle
  (0.042 → 0.124) and was not kept.
- **Same-day update: no more black specks.** The author found a dark speck at 545 nm in the sweep animation. About 180
  rim cells had single bands clipped to zero by the colour fix (additive projection, negatives set to 0). The colour is
  now corrected multiplicatively, R·exp(c·A), which cannot empty a band (`src/expfix.py`); cells it cannot fix get the
  additive projection with a floor (no band below 30 % of its value), and single faint rim cells (d < 0.97) are raised
  to their neighbourhood median and corrected again. Specks (a band more than 10× below its 3 × 3 median, d 0.9–0.99):
  beta 2 333, first beta 2.1 179, now 0. Sweep, gates, held-out scores and interior atlas values unchanged; cells with
  a zero band 10 % → 9 %. Animation: `figures/wavelength_sweep_b2_vs_b21.mp4`.
- New table `tables/athanor2026beta2_1_reflectance_xy_tc.{npy,toml}` (identifier `athanor2026beta2_1`); beta 2 and
  beta 1 stay in `tables/`. Comparator and samples now show beta 2.1; atlas in `docs/atlas/beta2_1/`.

## 2026 beta 2 (2026-11-30)
- **New table** `tables/athanor2026beta2_reflectance_xy_tc.{npy,toml}` (identifier `athanor2026beta2`). Beta 1 stays in
  `tables/` for reference.
- **730 nm step fixed.** The i1Pro reads to 730 nm and beta 1 extended the last value flat. Missing tails are now
  predicted from real full-range spectra by ridge regression (charts cut at 730 nm: held-out tail rms 0.042 vs 0.048
  flat; ISSA skin cut at 700 / 740 nm, from NIST skin: 0.0035 / 0.0018 vs 0.0108 / 0.0077). 25 Morimoto records that end
  at 730 nm and were stored as zeros beyond it (camellias, petunia, leaves) are completed the same way; they had pulled
  the white cell's tail down (ratio to 700 nm at 735 nm: 1.01 in beta 1, 1.12 now). Cells with a step: 9.7 % → 0.1 %.
- **Rim.** Near the spectral locus, cells are blended into smooth bounded sigmoid-polynomial spectra (after Jakob &
  Hanika 2019, own implementation, slope-roughness penalty), then off-colour cells are projected onto their exact
  chromaticity. In-locus mean |Δxy| 2.7·10⁻³ → 6.2·10⁻⁴; LUT ray max (Portra 400, D55) 1.96 → 1.40; cells with a zero band
  10 % → 8 %; purple roughness 5.1 → 3.5.
- **HR-1 pooled** (the author's idea): one mean spectrum per group of HR-1 colours within ΔE00 4, groups covered by the
  SG dropped, SG kept as measured (867 → 533 HR-1 colours). Kinks 0.048 → 0.042, near-neutral roughness 6.3 → 6.1;
  SG cross-validated error 0.126 → 0.113, Morimoto held out 0.205 → 0.190 stops; skin, Munsell, UEF unchanged.
- **Character checks** added (`src/gate.py` and foliage hue on rendered frames): sky chroma, green–yellow separation,
  crimson reds, skin, real foliage. Beta 2 keeps beta 1 on all of them.
- **Tried and not kept** (full builds, same scoring):
  - Morimoto pooled (ΔE00 3): near-neutral 4.3 mstop, but orchard grass hue 122.2° → 117.7° (Portra 400).
  - ISSA pooled (ΔE00 3 / 1.5): held-out skin 0.021 → 0.031 / 0.024 stops.
  - Neighbour weight ×2: near-neutral roughness 7.1–7.2 (rougher).
  - ColorChecker Classic pass (radial-basis correction to the 24 Classic patches of the SG): exact pass worsened skin up
    to 0.042 stops; without the skin patches, soft fit: green–yellow span 43.8° but orchard grass 112.5° (yellower than
    Hanatos 2026).
- **Samples and comparator** re-rendered on the author's Kodak UltraMax 400 datasheet build (`data/media/`), with new
  frames (greens and sky, quince, goat and hand, dark neutral, bicycle, deep blue sky, red jacket, market stall) and eight
  portraits from the Signature Edits free RAW library (credited; not under this repository's licence). The two video
  portraits were removed.
- **Atlas** in one folder per version: `docs/atlas/beta2/` (with UltraMax 400) and `docs/atlas/beta1/`.
- **Film frames** rerun for all four tables, with UltraMax 400 SG frames added.

## 2026-11-30
- Arctic comparisons corrected to use its intended input compression (thanks to Aedan). Arctic's table is empty outside
  the spectral locus by design and relies on spektrafilm's input gamut compression. The synthetic chart is re-rendered
  with that compression for all three tables; the uncompressed chart, the red crop and the claim of banding in Arctic's
  reds are withdrawn (with compression on, no banding shows).

## 2026 beta 1 (2026-11-29)
- Renamed **Athanor beta 1** to **Athanor 2026 beta 1**, following the year convention of Hanatos 2025 and Arctic 2026.
  The table file is now `tables/athanor2026beta1_reflectance_xy_tc.{npy,toml}` (identifier `athanor2026beta1`). The data
  is unchanged; the earlier identifier `athanor_beta1` names the same table.
- First public release: licence-clean table (charts, ACES, CIE 2017, Morimoto, NIST, 2,000 ISSA skin spectra), technical
  report, image samples and interactive comparator.
