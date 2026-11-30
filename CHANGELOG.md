# Changelog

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
