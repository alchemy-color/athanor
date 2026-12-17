# Changelog

## Correction and audit (2026-12-17)
- **Hanatos 2026 was misread; every Hanatos 2026 result is recomputed.** The table this project built from vkdt's 2026
  tool (`mkspectra`, vkdt commit a60d1c9, then spektrafilm's `compute_lut_spectra`) was read as an emission table with
  a D55 white and divided by D55, like spektrafilm's Hanatos 2025 table. It is a reflectance table for D65: spectrum ×
  D65 has the cell's chromaticity (|Δxy| 0.001 near white, 0.005 on average inside the locus), while the old reading
  reproduced X, Y, Z of the ColorChecker SG at 0.92 / 0.88 / 0.80 and missed chromaticity by 0.02. All scripts now read
  it as reflectance under D65 (`bench_final.py`, `athanor2027/ev.py`, `gate.py`, `atlas.py`, `smoothness.py`,
  `make_figures.py`, `roughness.py`, `chain/chain.py`); renders use the descriptor
  `src/hanatos2026vkdt_reflectance_xy_tc.toml`.
- **Hanatos 2026, before → after** (stops, D65): ISSA skin 0.146 → 0.080; NIST skin 0.143 → 0.080; Munsell 0.276 →
  0.201; UEF natural 0.418 → 0.283; Morimoto 0.398 → 0.291; SG 0.395 → 0.329. Under tungsten, LED-B4 and LED-RGB1 it is
  now ahead of Arctic on ISSA skin, and under LED-B4 and LED-RGB1 on both natural sets. Film frames: mean 0.044 → 0.046 D.
  Character: sky chroma 1.68 → 1.65, yellow → green span 40.0° → 43.3°, crimson 5.0° → 9.7°. Roughness 3.2 → 3.1
  milli-stops; ripple p95 in sRGB 8.0 → 6.1; atlas kinks 0.273 → 0.241, cells with a zero band 0.5 % → 2.3 %.
- **Athanor 2027 is unchanged and still passes the release criterion:** none of the 84 comparisons is significantly
  worse (closest: Morimoto under LED-RGB1, 0.132 against Hanatos' 0.133). On the film frames it is lowest or tied on
  all 18 (was 17; beta 2.1: 17, was 16).
- **Samples, comparator and atlas re-rendered** (Hanatos panels corrected; tiles now JPEG quality 92, full chroma
  resolution, sRGB profile embedded). Hanatos reds are less magenta than in the earlier renders (red jacket coat hue
  13° → 21°; Arctic and Athanor 30°). The comparator's numbers come from `src/sample_stats.py`, in image order.
- **Other corrections:** beta 2.1 sweep at s = 0.95 is 0.009 (0.014 was the first beta 2.1, before the same-day update);
  the deep-red spikes at s = 0.995 are explained correctly; "real negatives" wording (the upsampler columns compare two
  simulations); all three charts of the frame test are in Athanor's training; lamp dates; SG count (87 of 140 used);
  the film-exclusion control removes three of the five benchmark profiles by name; units in the atlas table; figure
  captions and labels (`charts.png`, `roughness.png`, `gamut_coverage.png`, atlas characterisation sheets); explainer
  PDF corrected (Hanatos curve, leaf label, HR-1, frame counts).
- State of the repository before this correction: tag `v1.0` and the commits up to `c9a6f22`.

## Athanor 2027, version 1.0 (2026-12-17)
First release out of beta. New table `tables/athanor2027_reflectance_xy_tc.{npy,toml}` (identifier `athanor2027`); the
beta tables stay in `tables/`.
- **Release criteria, fixed before any variant was built:** on six held-out sets (ISSA skin of unseen subjects, NIST skin,
  UEF Munsell, UEF natural, Morimoto natural, ColorChecker SG) under seven lights (D65, measured tungsten, CIE A, LED-B4,
  LED-V2, FL11, LED-RGB1), film-layer exposure error lower than, or within noise of, both Arctic 2026 and Hanatos 2026
  (paired bootstrap over spectra, 95 %); film frames lowest or tied on at least as many frames as beta 2.1; roughness
  no higher than Hanatos 2026; no sweep spike up to s = 0.98; and the author's approval by eye on real frames. The film negatives entered no fit and no setting.
- **Whole table in one solve** (`src/athanor2027/`): per band, a thin-plate smoothing spline of log reflectance over the
  chromaticity grid, fitted to all training spectra at once, alternated with a per-cell projection onto each cell's exact
  colour. Replaces the per-cell solver, the smoothing pass and the purple step of the betas. Rim (`rim3.py`) and colour
  fix (`expfix.py`) as in beta 2.1.
- **Film term:** fields of mean log exposure for 144 functionals (24 representative films of a 239-film bank × 3 layers ×
  D65 and A) pull each cell in the last iterations. Small gain (Munsell 0.099 → 0.096, Morimoto held out 0.198 → 0.194).
- **Weights:** natural sets (ACES, CIE, Morimoto) 6, skin 3, real leaves × 1.5. Unweighted, the fit yellowed real foliage
  by about 5° (orchard 120.8° against 126.0° for beta 2.1) while passing the synthetic checks.
- **More training spectra:** the author's CMP DT2 (246), custom chart (150), ColorChecker Passport (30) and Video (17),
  now in `data/charts/athanor2027_own_charts.tsv`; the Munsell soil colour chart (210, Zenodo 8346858, CC BY 4.0) and
  Mogao Grottoes mural pigments (102, Zenodo 7013793, CC BY 4.0), in `data/public/athanor2027_public_extra.tsv`.
- **Held-out scores** (stops, D65; beta 2.1 → 2027): ISSA skin 0.021 → 0.023; NIST skin 0.020 → 0.026; Munsell 0.112 →
  0.102; UEF natural 0.243 → 0.237; Morimoto 0.190 → 0.176; SG 0.113 → 0.122. Significant losses to Arctic or Hanatos in
  84 comparisons: beta 2.1 six (Munsell under five lights, UEF natural under D65), Athanor 2027 none.
- **Structure:** roughness near neutral 6.1 → 2.9 milli-stops (Hanatos 2026: 3.1); cells with a zero band 9 % → 1 %; path LUT
  peak 0.125 → 0.094; kinks 0.042 → 0.054 (saturated corners; unchanged by more smoothing); sweep worst step at
  s = 0.90 / 0.95 / 0.98: 0.001 / 0.008 / 0.021 (beta 2.1 0.006 / 0.009 / 0.012; Arctic 0.013 / 0.034 / 0.066).
- **Character:** sky chroma 1.24 (as beta 2); crimson 18.1°; yellow → green span 41.2° → 37.3°; real foliage within 0.5°
  of beta 2.1 on five frames and two films; in renders skin 0.1–1.5° warmer, skies and blues 1–2° toward Arctic's.
- **Film frames:** lowest or tied on 18 of 18 (beta 2.1: 17); mean of 17 negative frames 0.037 D (unchanged).
- **Tried and not kept:** direct film-exposure regression with the betas' solver (no gain); equal set weights (foliage);
  Morimoto × 10 (Munsell failed under two lights); IT8.7 (SG cross-validated 0.122 → 0.142); FOGRA51 (no difference);
  β = 1,500 (roughness 1.7, orchard 1.7° yellower); density-adaptive smoothing (roughness down to 1.1, Munsell 0.104 →
  0.107); a dual variable for the colour constraint (diverged in saturated cells).
- **Smoothness measure added (2026-12-17, after release):** `src/smoothness.py`, ripple / curvature / spectral jaggedness on a
  uniform xy lattice for five films. Ripple p95, sRGB: Hanatos 6.1, Arctic 5.9, beta 2.1 5.4, Athanor 2027 4.1
  milli-stops; near neutral Hanatos 0.9, Athanor 2027 3.2. New rim slices figure with a 2027 row (`src/rim_slices.py`).
- **Repository:** atlas in `docs/atlas/2027/`; comparator and all 24 samples re-rendered with Athanor 2027
  (`src/render_samples_all.sh`); figures (benchmark, roughness, coverage) updated; explainer PDF updated.

## 2026 beta 2.1 (2026-11-30)
- **Rim rebuilt** after a wavelength-sweep report by Hanatos (Johannes Hanika), who stepped through beta 2 one wavelength
  at a time and saw discontinuities along the rim. Causes: 744 of about 3,700 rim cells had failed beta 2's per-cell
  sigmoid fit and kept their raw spectra; the fit had almost no penalty left near the locus, so neighbours landed on
  different spectra; and cells outside the locus held leftovers of the build, which spektrafilm's 4 × 4 cubic lookup
  reads for colours from about 96 % saturation on.
- **New rim** (`src/rim3.py`): from 90 % saturation outward, each cell mixes the table's spectrum at 90 % on its ray from
  white with the 5 nm locus spectrum the ray reaches, weighted to land exactly on the cell's colour (fade 90–98 %);
  cells outside the locus take their ray's locus spectrum. Deterministic, no fitting.
- **Wavelength-sweep check** (`src/sweep.py`), worst step in stops along a 400–700 nm sweep: s = 0.95: 0.26 → 0.009
  (0.014 before the same-day update below); s = 0.98: 2.11 → 0.012 (Arctic 2026: 0.034 / 0.066).
- **Unchanged inside 90 % saturation:** character checks, held-out skin / Munsell / UEF scores and the atlas values inside
  the sRGB triangle are identical to beta 2, and every photographic sample renders identically. The rim itself is
  sharper along rays (LUT ray max, Portra 400 D55, 1.40 → 2.69) and cells with a zero band rise 8 % → 10 % (9 % after the same-day update)
  (locus spectra are narrow by nature). A first version starting at 85 % worsened kinks inside the sRGB triangle
  (0.042 → 0.124) and was not kept.
- **Same-day update: no more black specks.** The author found a dark speck at 545 nm in the sweep animation. About 180
  rim cells had single bands clipped to zero by the colour fix (additive projection, negatives set to 0). The colour is
  now corrected multiplicatively, R·exp(c·A), which cannot empty a band (`src/expfix.py`); cells it cannot fix get the
  additive projection with a floor (no band below 30 % of its value), and single faint rim cells (d < 0.97) are raised
  to their neighbourhood median and corrected again. Specks (a band more than 10× below its 3 × 3 median, d 0.9–0.99):
  beta 2 333, first beta 2.1 179, now 0. Sweep at s = 0.95: 0.014 → 0.009; gates, held-out scores and interior atlas values unchanged; cells with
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
