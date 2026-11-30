# Data

## The author's own measurements (included)
- `charts/HR-1_i1Pro3_M0.cgats.txt`: Barbieri HR-1, 1,131 patches, X-Rite i1Pro 3, M0, BabelColor PatchTool, 2024-02-26.
- `charts/ColorChecker_SG_i1Pro3_M0.cgats.txt`: X-Rite ColorChecker SG, 140 patches, i1Pro 3, M0, 2024-02-27.
- `illuminants/Yujiled_D50_LED.cgats.txt`: the LED that lit most chart shoots (~4,870 K).
- `illuminants/GE_tungsten_2580K.cgats.txt`: the GE filament bulb (2,580 K, Ra 99.6, BabelColor CT&A, 2024-02-26).
- `film_patches/*.npz`: per-patch camera-raw densities from the scanned negatives, registered to the charts (no images).

## Film profile used for the image samples (included)
- `media/kodak_ultra_max_400_datasheet.json`: Kodak UltraMax 400, a spektrafilm profile built by the author from Kodak's
  published datasheet curves (characteristic curves, spectral sensitivities, dye densities), CC BY-SA 4.0 (spektrafilm
  profile template by Andrea Volpato). The image samples and the comparator use it, printed on Kodak Portra Endura.
  Copy it into spektrafilm's `data/profiles/` to reproduce them. Against the author's own UltraMax 400 negatives of the
  ColorChecker SG it is closer than the UltraMax profile bundled with spektrafilm (rms density 0.074 vs 0.079, frame 4).

## Third-party, included
- `camera/Sony_ILCE-7M4_380_780_5.json`: Sony A7 IV spectral sensitivities, Wētā Digital (PhysLight, "lightsaber" rig), Apache-2.0, unmodified.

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
