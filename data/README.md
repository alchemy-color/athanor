# Data

## The author's own measurements (included)
- `charts/HR-1_i1Pro3_M0.cgats.txt`: Superchroma HR-1, 1,131 patches, X-Rite i1Pro 3, M0, BabelColor PatchTool, 2024-02-26.
- `charts/ColorChecker_SG_i1Pro3_M0.cgats.txt`: X-Rite ColorChecker SG, 140 patches, i1Pro 3, M0, 2024-02-27.
- `charts/athanor2027_own_charts.tsv`: the author's readings added to training in Athanor 2027, one spectrum per line
  (set, index, 81 reflectances 380–780 nm at 5 nm): CMP DT2 (246), a custom chart (150), ColorChecker Passport (30) and
  Video (17). Beyond the i1Pro's 730 nm these are extended flat (not completed by `src/tails.py`).
- `athanor2027/film_functionals.npz`: the 144 exposure functionals of Athanor 2027's film term (`W`: light × layer
  sensitivity, normalised; `films`: the 24 representative profiles; `lights`).
- `illuminants/Yujiled_D50_LED.cgats.txt`: the LED that lit most chart shoots (4,890 K, measured 2024-02-27).
- `illuminants/GE_tungsten_2580K.cgats.txt`: the GE filament bulb (2,580 K, Ra 99.6, BabelColor CT&A, 2024-02-26).
- `film_patches/*.npz`: per-patch camera-raw densities from the scanned negatives, registered to the charts (no images).
- `film_spectra/`: i1Pro readings through two negatives (Gold 200, Portra 400) and of the iPad primaries (its own README).
- `results/bench_final.npy`: per-spectrum errors of the spectral benchmark (`src/bench_final.py`).
- `results/crossval_2026-12-17.txt`: frame test with the camera matrix fitted in sample and on the other chart, and the
  iPad backlight check (label, frame, variant, registration, film-model error, then Hanatos 2026, Arctic 2026,
  beta 2.1, Athanor 2027; rms D against the measured-spectra path).

## Film profile used for the image samples (included)
- `media/kodak_ultra_max_400_datasheet.json`: Kodak UltraMax 400, a spektrafilm profile built by the author from Kodak's
  published datasheet curves (characteristic curves, spectral sensitivities, dye densities), CC BY-SA 4.0 (spektrafilm
  profile template by Andrea Volpato). The image samples and the comparator use it, printed on Kodak Portra Endura.
  Copy it into spektrafilm's `data/profiles/` to reproduce them. Against the author's own UltraMax 400 negatives of the
  ColorChecker SG it is slightly closer than the UltraMax profile bundled with spektrafilm on one frame (film-model rms density against
  the scan 0.074 vs 0.079 D, frame 4 at its metered exposure; the README's film table uses frame 1_06 at +1 EV, 0.044 D).

## Third-party, included
- `camera/Sony_ILCE-7M4_380_780_5.json`: Sony A7 IV spectral sensitivities, Wētā Digital (PhysLight, "lightsaber" rig), Apache-2.0, unmodified.

## Third-party, included (CC BY 4.0)
- `public/athanor2027_public_extra.tsv` (same layout as above): `msc_soil`, 210 spectra from "Munsell soil color chart: a
  spectral reflectance dataset" (R. Z. Fadillah, doi:10.5281/zenodo.8346858), and `mogao`, 102 pigment spectra from the
  dataset of "An Integrate method for Color Correction based on Color Constancy for Early Mural Images in Mogao
  Grottoes" (Z. Liu, doi:10.5281/zenodo.7013793). Both CC BY 4.0; brought to 380–780 nm at 5 nm (changed from the originals).

## Public data (fetched, not redistributed)
| Set | Spectra | Source | Terms |
|---|---|---|---|
| ISSA skin | 15,256 (2,000 used for training, 1,000 for testing) | Lu, Wuerger et al., Sci. Data 2025, doi:10.1038/s41597-025-04857-5; figshare doi:10.6084/m9.figshare.28228571.v4 | CC BY 4.0 |
| NIST skin | 100 | NIST Reference Data Set of Human Skin Reflectance | NIST data licence |
| Munsell (UEF), test only | 1,269 | University of Eastern Finland spectral database | no commercial licence |
| Natural (UEF), test only | 219 | University of Eastern Finland | no commercial licence |
| Natural (Morimoto) | 359 | Morimoto et al., Zenodo 5217752 | CC BY 4.0 |
| ACES training | 190 | RAW to ACES (via colour-science) | A.M.P.A.S. |
| CIE 2017 CFI | 99 | CIE 224:2017 (via colour-science) | BSD-3 distribution |
