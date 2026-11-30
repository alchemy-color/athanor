# Athanor 2026: a reflectance upsampling table for spectral film simulation

Paulo Cunha Martins - Alchemy Color. Working draft, 2026 beta 1.

*An athanor is the alchemist's furnace, built to hold a steady, even heat over long periods for slow transformations. The name refers to the gradual, controlled conversion of measured spectra into a reflectance table.*

> ### ▶ Interactive comparison: Hanatos 2026 | Arctic 2026 | Athanor 2026 beta 1
> [![Three-way comparator](figures/samples/orchard.jpg)](https://alchemy-color.github.io/athanor/compare.html)
>
> **[Open the comparator](https://alchemy-color.github.io/athanor/compare.html)**: drag two boundaries across the
> three renders of each sample, and zoom and pan into detail (nine photographs and the synthetic chart). The page is also in the repository as [docs/compare.html](docs/compare.html) and works offline when opened
> from a downloaded copy.
> Static side-by-side images are in [section 5.2](#52-image-samples).

## Abstract

Athanor 2026 beta 1 is a lookup table that assigns a reflectance spectrum (380–780 nm, 5 nm) to each chromaticity, for use
with the spectral film simulation [spektrafilm](https://github.com/andreavolpato/spektrafilm) by Andrea Volpato. It is
built from spectrophotometer measurements of colour charts, public natural-object and skin reflectance sets, and
standard training spectra. We evaluate it by how closely the reconstructed spectra reproduce the film-layer exposures
of the measured spectra, for five film stocks under daylight and tungsten light, and against chart negatives shot on
film. Compared with Hanatos 2026 and Arctic 2026 (beta 04), beta 1 has lower error on skin and on ColorChecker SG
colours, and higher error on the University of Eastern Finland (UEF) Munsell and natural-object sets and on the Morimoto
natural-object set when held out. Its near-neutral roughness lies between the two.

## 1. Background

A trichromatic colour corresponds to infinitely many spectra (metamers). A film's three layers have spectral
sensitivities that differ from the CIE observer, so the spectrum chosen for a colour changes the simulated exposure.
spektrafilm ships the Hanatos method and, on its experimental branch, the Arctic 2026 reflectance table (192 × 192
chromaticity cells × 81 bands, scene illuminant D65). Athanor uses Arctic's file format. In earlier work on this project,
media built from manufacturer datasheets rendered with a magenta cast under Hanatos 2025 without per-film adaptation.
Arctic's table holds spectra only inside the spectral locus (cells outside it, 34 % of its grid, are empty by design,
since no real surface has those chromaticities); it is meant to be used after spektrafilm's input gamut compression,
which moves every input colour inside the locus before upsampling. All comparisons here use that compression.

Terms used below:
- **Hanatos 2026** is not an official release. It is a table built by this project with the 2026 version of Johannes
  Hanika's spectral upsampling tool in vkdt, using the same method as spektrafilm's Hanatos 2025.
- **Datasheet build** means a film profile built by this project from the manufacturer's published datasheet (curves
  extracted from the PDF), as opposed to the profiles bundled with spektrafilm.

## 2. Data

All charts were measured by the author with an X-Rite i1Pro 3 in M0 mode (380–730 nm, 10 nm; flat extension to 780 nm).

![Charts](figures/charts.png)

| Set | Spectra | Role in beta 1 | Licence |
|---|---|---|---|
| Superchroma HR-1 (author's measurement) | 1,131 (867 used; near-neutrals with C\*ab < 4 removed) | training | CC BY-SA 4.0 |
| X-Rite ColorChecker SG (author's measurement) | 140 (81 colours + the 6 Classic greys) | training; the 6 greys are the grey reference | CC BY-SA 4.0 |
| CMP DT2, ColorChecker Video and Passport, IT8.7 (author's measurements) | 522, 70, 50, 288 | not used: lowered cross-validated accuracy (DT2, Passport), near-duplicates (Video), photographic dyes (IT8.7) | — |
| RAW to ACES training spectra | 190 | training | A.M.P.A.S. (via colour-science) |
| CIE 224:2017 colour fidelity samples | 99 | training | via colour-science (BSD-3) |
| Morimoto et al., natural objects, v1.2 | 359 | training | CC BY 4.0 |
| NIST human skin reflectance | 100 | training | NIST data |
| International Skin Spectra Archive (ISSA) | 2,000 of 12,215 records from 80 % of subjects | training; the other 20 % of subjects are a test set | CC BY 4.0 |
| UEF Munsell matt; UEF natural colours | 1,269; 219 | test only (UEF grants no licence for commercial use) | UEF terms |

Film data: Kodak Portra 400, Gold 200, UltraMax 400 and CineStill 50D / 400D / 800T (Vision3 50D / 250D / 500T) were shot
against the charts and the negatives digitised as camera raw with a Sony A7 IV (spectral sensitivities from Wētā
Digital's PhysLight). One Gold 200 roll was shot in direct sun, modelled as D55. Patch values extracted from the scans
are in `data/film_patches/` (no images).

**Light sources.** Both lamps were measured by the author on 2024-02-27 (spectra in `data/illuminants/`; reports from
BabelColor CT&A 6.0.7, IES TM-30-20 and CIE 13.3-1995):

| Lamp | Used for | CCT | Duv | TM-30 Rf / Rg | Lowest hue-bin Rf | CIE Ra / R9 | TM-30 performance |
|---|---|---|---|---|---|---|---|
| Yujiled D50 LED | lighting the charts (most rolls) and backlighting the negative scans | 4,890 K | +0.0038 | 96 / 99 | 93 | 98 / 99 | P1 \| V- \| F1 |
| GE tungsten filament bulb | lighting the charts (Portra 400 SG frames, CineStill 800T) | 2,580 K | +0.0004 | 99 / 100 | 99 | 100 / 99 | P1 \| V3 \| F1 |

Both lamps render colour closely to their references (Rf ≥ 96, gamut index Rg ≈ 100, chroma shifts within ±3.3 %).
The bulb is close to a Planckian radiator. The LED departs from its reference in two spectral regions: it emits
almost nothing below about 415 nm, and its output falls below the reference above about 660 nm. Where those
regions matter, the measured spectra are used in the simulations rather than CIE illuminants.

![Light-source reports](figures/light_sources_tm30.png)

![Training coverage](figures/gamut_coverage.png)

## 3. Method

1. **Training spectra** are the sets marked "training" above, each normalised to X+Y+Z = 1 under D65.
2. **Per-cell solution.** For each chromaticity cell, a local prior is formed in log-reflectance space from the 80
   training spectra nearest in chromaticity (12 principal components; local covariance shrunk 25 % toward the global
   one). The spectrum is the prior's most probable member that reproduces the cell's chromaticity exactly (sequential
   quadratic programming). Where the solver does not converge, mostly outside the spectral locus, an earlier table
   built by the same approach from the author's charts fills in.
3. **Constrained smoothing.** Every cell is relaxed toward the mean of its four neighbours with a pull λ = 0.3 toward its
   own solution, and projected back onto its exact XYZ and non-negativity (300 iterations). Cell-by-cell solutions
   otherwise differ enough between neighbours to band in a 3D LUT.
4. **Saturated purples.** In the non-spectral hue wedge (seen from the D65 white, between the 380 nm and 700 nm ends of
   the locus) and beyond 60 % of the distance to the purple line, cells are blended toward a table trained on the charts
   and the ACES / CIE sets only, which is smoother there. Both tables give each cell the same XYZ, so colours are kept.
5. Settings (12 components, 80 neighbours, 25 % shrinkage) were held at their initial values: a grid over 8–16, 40–160
   and 10–50 % changed cross-validated error by less than 0.008 stops.

Beta 1 corresponds to internal build alpha 11, the licence-clean variant of alpha 10 (alpha 10 also used the UEF sets).

## 4. Evaluation

**Spectral metric.** Each measured spectrum is converted to linear BT.2020 RGB under D65 and passed through each
upsampler as spektrafilm uses it: Hanatos 2026 as an emission table read with a D55 white and divided by D55; Arctic and
Athanor as reflectance tables under D65. The reconstructed and the measured spectrum then expose the three layers of five
films (Kodak Portra 400 and Gold 200 [datasheet builds], Vision3 500T and 250D, Fujifilm Velvia 50) under D65 and under the
measured tungsten bulb. The error is the root mean square, over spectra, films and layers, of
log2(exposure_reconstructed / exposure_measured), in stops. 95 % intervals are from 1,000 bootstrap resamples of the
spectra. For sets in Athanor's training, held-out estimates are reported instead: the set is removed from training and
solved at the same chromaticities (point solves, no smoothing).

**Film-frame metric.** A simulation chain (chart spectra × light → camera → upsampler → film → scan) predicts each patch's
density in the scanned negative. Exposure is fitted on the six ColorChecker Classic greys (SG frames) or the chart's
greys (HR-1 frames). Reported: the rms density difference between the upsampler path and the measured-spectra path
("vs true"), which isolates the upsampler from film-model error.

**Roughness.** The second difference of the Portra 400 layer exposures across neighbouring cells, p95 within 0.06 xy of
the D65 white, in milli-stops: a proxy for banding in smooth gradients.

## 5. Results

![Benchmark](figures/benchmark.png)

Error in stops, D65 / tungsten, [95 % interval at D65]:

| Spectra | n | Hanatos 2026 | Arctic 2026 | Athanor 2026 beta 1 |
|---|---|---|---|---|
| ISSA skin, held-out subjects | 1,000 | 0.146 [0.146–0.147] / 0.175 | 0.063 [0.061–0.065] / 0.064 | 0.021 [0.020–0.022] / 0.019 |
| NIST skin | 100 | 0.143 [0.142–0.144] / 0.174 | 0.044 [0.039–0.049] / 0.047 | 0.020 / 0.021 ᵃ |
| Munsell (UEF) | 1,269 | 0.276 [0.268–0.283] / 0.285 | 0.100 [0.095–0.104] / 0.107 | 0.112 [0.108–0.117] / 0.112 |
| Natural objects (UEF) | 219 | 0.418 [0.385–0.450] / 0.322 | 0.223 [0.202–0.245] / 0.160 | 0.247 [0.222–0.270] / 0.160 |
| Natural objects (Morimoto) | 359 | 0.398 [0.375–0.424] / 0.314 | 0.193 [0.177–0.208] / 0.179 | 0.205 / 0.203 ᵃ |
| ColorChecker SG colours | 81 | 0.395 [0.351–0.437] / 0.389 | 0.183 [0.157–0.208] / 0.166 | 0.126 / 0.134 ᵇ |

ᵃ held out of training. ᵇ 10-fold cross-validation over the chart patches.

**Film frames** (rms density, upsampler vs measured-spectra path):

| Film, light, chart | Frames | Arctic 2026 | Athanor 2026 beta 1 |
|---|---|---|---|
| Portra 400, GE tungsten, SG | 3 | 0.024 / 0.033 / 0.043 | 0.028 / 0.036 / 0.046 |
| Gold 200, daylight, SG | 2 | 0.012 / 0.015 | 0.012 / 0.013 |
| Portra 400, LED, HR-1 ᶜ | 2 | 0.025 / 0.031 | 0.021 / 0.027 |
| CineStill 800T, GE tungsten, HR-1 ᶜ | 2 | 0.080 / 0.092 | 0.072 / 0.083 |

ᶜ the HR-1 is in Athanor's training data. Hanatos 2026 was not run through the film chain.

**Roughness** near neutral: Hanatos 2026 3.2, Athanor 2026 beta 1 6.3, Arctic 2026 10.2 mstop.

![Roughness](figures/roughness.png)

### 5.1 Atlas

Diagnostic sheets for each table, in the layout of the sheets Arctic's author posted in the pixls.us thread
"spektrafilm tech discussions" (our own implementation: [src/atlas.py](src/atlas.py), all sheets: [src/atlas_all.sh](src/atlas_all.sh)).
Click a thumbnail for the full-size sheet.

**How to read the sheets.** The *film atlas* maps, over the table's own chromaticity coordinates, how one film's three
layers respond to the table's spectra relit by the scene light. Each layer exposure E is split into a *colour part*
(what any spectrum of that colour would give, M·XYZ) and a *LUT part* (what this table's spectral shape adds). Low
*stretch* (change of log₂E per 0.01 xy) and few *kinks* mean smooth, predictable gradients; the *LUT share* shows how
much the film's response depends on the table's choice of metamer; *R = 0 bands* mark wavelengths where the spectrum is
zero. The bottom row follows a path from skin to vegetation to green and rings of constant saturation. The
*characterization* sheet compares recovered and measured spectra (leaves, skin), shows colour accuracy over the diagram,
the spectra at the gamut boundary and near white, and per-spectrum errors by data source. Dotted outlines: Rec.2020 and
sRGB; "inner" metrics are taken inside the sRGB triangle. All three tables are read with spektrafilm's conventions
(Hanatos with its D55 white); the tables span 380-780 nm, so the NIR panel covers 700-780 nm only.

| Film and light | Athanor 2026 beta 1 | Arctic 2026 beta 04 | Hanatos 2026 |
|---|---|---|---|
| Kodak Portra 400 (datasheet build), D55 relight | [![film_portra400_D55__athanor2026beta1.jpg](docs/atlas/thumbs/film_portra400_D55__athanor2026beta1.jpg)](docs/atlas/film_portra400_D55__athanor2026beta1.jpg) | [![film_portra400_D55__arctic2026beta04.jpg](docs/atlas/thumbs/film_portra400_D55__arctic2026beta04.jpg)](docs/atlas/film_portra400_D55__arctic2026beta04.jpg) | [![film_portra400_D55__hanatos2026.jpg](docs/atlas/thumbs/film_portra400_D55__hanatos2026.jpg)](docs/atlas/film_portra400_D55__hanatos2026.jpg) |
| Kodak Portra 400 (datasheet build), Std. A relight | [![film_portra400_A__athanor2026beta1.jpg](docs/atlas/thumbs/film_portra400_A__athanor2026beta1.jpg)](docs/atlas/film_portra400_A__athanor2026beta1.jpg) | [![film_portra400_A__arctic2026beta04.jpg](docs/atlas/thumbs/film_portra400_A__arctic2026beta04.jpg)](docs/atlas/film_portra400_A__arctic2026beta04.jpg) | [![film_portra400_A__hanatos2026.jpg](docs/atlas/thumbs/film_portra400_A__hanatos2026.jpg)](docs/atlas/film_portra400_A__hanatos2026.jpg) |
| Kodak Gold 200 (datasheet build), D55 relight | [![film_gold200_D55__athanor2026beta1.jpg](docs/atlas/thumbs/film_gold200_D55__athanor2026beta1.jpg)](docs/atlas/film_gold200_D55__athanor2026beta1.jpg) | [![film_gold200_D55__arctic2026beta04.jpg](docs/atlas/thumbs/film_gold200_D55__arctic2026beta04.jpg)](docs/atlas/film_gold200_D55__arctic2026beta04.jpg) | [![film_gold200_D55__hanatos2026.jpg](docs/atlas/thumbs/film_gold200_D55__hanatos2026.jpg)](docs/atlas/film_gold200_D55__hanatos2026.jpg) |
| Kodak Vision3 250D (CineStill 400D), D55 relight | [![film_vision3_250d_D55__athanor2026beta1.jpg](docs/atlas/thumbs/film_vision3_250d_D55__athanor2026beta1.jpg)](docs/atlas/film_vision3_250d_D55__athanor2026beta1.jpg) | [![film_vision3_250d_D55__arctic2026beta04.jpg](docs/atlas/thumbs/film_vision3_250d_D55__arctic2026beta04.jpg)](docs/atlas/film_vision3_250d_D55__arctic2026beta04.jpg) | [![film_vision3_250d_D55__hanatos2026.jpg](docs/atlas/thumbs/film_vision3_250d_D55__hanatos2026.jpg)](docs/atlas/film_vision3_250d_D55__hanatos2026.jpg) |
| Kodak Vision3 500T (CineStill 800T), Std. A relight | [![film_vision3_500t_A__athanor2026beta1.jpg](docs/atlas/thumbs/film_vision3_500t_A__athanor2026beta1.jpg)](docs/atlas/film_vision3_500t_A__athanor2026beta1.jpg) | [![film_vision3_500t_A__arctic2026beta04.jpg](docs/atlas/thumbs/film_vision3_500t_A__arctic2026beta04.jpg)](docs/atlas/film_vision3_500t_A__arctic2026beta04.jpg) | [![film_vision3_500t_A__hanatos2026.jpg](docs/atlas/thumbs/film_vision3_500t_A__hanatos2026.jpg)](docs/atlas/film_vision3_500t_A__hanatos2026.jpg) |
| Characterization (D65 scene) | [![char__athanor2026beta1.jpg](docs/atlas/thumbs/char__athanor2026beta1.jpg)](docs/atlas/char__athanor2026beta1.jpg) | [![char__arctic2026beta04.jpg](docs/atlas/thumbs/char__arctic2026beta04.jpg)](docs/atlas/char__arctic2026beta04.jpg) | [![char__hanatos2026.jpg](docs/atlas/thumbs/char__hanatos2026.jpg)](docs/atlas/char__hanatos2026.jpg) |

Header metrics (film atlas, inner = sRGB triangle; lower stretch and kinks = smoother):

| Film and light | Table | film stretch inner p99 | LUT stretch inner p99 | path LUT peak | kink inner p99 | spectral twin inner p99 | cells with R = 0 |
|---|---|---|---|---|---|---|---|
| Kodak Portra 400 (datasheet build), D55 | Athanor 2026 beta 1 | 0.55 | 0.20 | 0.122 | 0.048 | 0.21 | 10 % |
| Kodak Portra 400 (datasheet build), D55 | Arctic 2026 beta 04 | 0.46 | 0.19 | 0.129 | 0.083 | 0.32 | 50 % |
| Kodak Portra 400 (datasheet build), D55 | Hanatos 2026 | 0.78 | 0.47 | 0.118 | 0.273 | 0.42 | 1 % |
| Kodak Portra 400 (datasheet build), Std. A | Athanor 2026 beta 1 | 0.55 | 0.23 | 0.103 | 0.082 | 0.21 | 10 % |
| Kodak Portra 400 (datasheet build), Std. A | Arctic 2026 beta 04 | 0.47 | 0.18 | 0.108 | 0.078 | 0.32 | 50 % |
| Kodak Portra 400 (datasheet build), Std. A | Hanatos 2026 | 0.80 | 0.44 | 0.097 | 0.229 | 0.42 | 1 % |
| Kodak Gold 200 (datasheet build), D55 | Athanor 2026 beta 1 | 0.53 | 0.31 | 0.143 | 0.090 | 0.21 | 10 % |
| Kodak Gold 200 (datasheet build), D55 | Arctic 2026 beta 04 | 0.49 | 0.23 | 0.149 | 0.076 | 0.32 | 50 % |
| Kodak Gold 200 (datasheet build), D55 | Hanatos 2026 | 0.69 | 0.48 | 0.120 | 0.206 | 0.42 | 1 % |
| Kodak Vision3 250D (CineStill 400D), D55 | Athanor 2026 beta 1 | 0.57 | 0.27 | 0.150 | 0.072 | 0.21 | 10 % |
| Kodak Vision3 250D (CineStill 400D), D55 | Arctic 2026 beta 04 | 0.48 | 0.23 | 0.158 | 0.086 | 0.32 | 50 % |
| Kodak Vision3 250D (CineStill 400D), D55 | Hanatos 2026 | 0.90 | 0.59 | 0.128 | 0.313 | 0.42 | 1 % |
| Kodak Vision3 500T (CineStill 800T), Std. A | Athanor 2026 beta 1 | 0.56 | 0.27 | 0.101 | 0.105 | 0.21 | 10 % |
| Kodak Vision3 500T (CineStill 800T), Std. A | Arctic 2026 beta 04 | 0.48 | 0.23 | 0.100 | 0.081 | 0.32 | 50 % |
| Kodak Vision3 500T (CineStill 800T), Std. A | Hanatos 2026 | 0.92 | 0.59 | 0.121 | 0.326 | 0.42 | 1 % |

Notes: Arctic leaves cells outside the spectral locus empty by design; inside it, its table is smoother than Athanor's
(film stretch p99 0.46-0.49 vs 0.53-0.57) with similar LUT stretch, and its spectra reach zero over larger areas
(50 % of cells vs 10 %). Athanor shows a thin rim along the locus where its colour is not reproduced exactly (mean
|Δxy| 2.9e-3 vs Arctic 2.3e-4), and a step at 730 nm in its spectra, where the i1Pro measurements end and are extended
flat. Hanatos 2026 has the fewest zero bands but the largest stretch and kinks. Its characterization sheet reads its
emission table as a reflectance under its own D55 white; the colour-error panels then show an offset of about 0.02 xy even
at white, which comes from that convention, not from its colour accuracy in spektrafilm, where it is adapted per film.

### 5.2 Image samples

Left to right: Hanatos 2026, Arctic 2026, Athanor 2026 beta 1. All renders use Kodak Portra 400 (datasheet build) printed on
Kodak Portra Endura, spektrafilm via the project's helper (49³ table), input gamut compression on at strength 3 unless
noted, identical settings for the three upsamplers, and sRGB output. The camera frames are S-Log3 / S-Gamut3.Cine, with
exposure scaled to an 18 % log-average and then −0.5 EV unless noted, and no white balance. Frames © Paulo Cunha Martins -
Alchemy Color, CC BY-SA 4.0.

An interactive three-way slider with zoom: [the comparator](https://alchemy-color.github.io/athanor/compare.html).

**Orchard, overcast (+0.2 EV).** Hanatos 2026 renders the grass more yellow. Arctic 2026 and Athanor 2026 beta 1 keep it
greener and close to each other.
![Orchard](figures/samples/orchard.jpg)

**Phacelia flowers.** Hanatos 2026 renders the flowers bluer; Arctic 2026 and Athanor 2026 beta 1 render them more violet.
![Phacelia](figures/samples/phacelia.jpg)

**Poppy and brick wall.** Small differences in the red's hue and petal gradation.
![Poppy](figures/samples/poppy.jpg)

**Raspberries and leaves.** Red berry hue and background greens.
![Raspberries](figures/samples/raspberries.jpg)

**Goat and foliage.** Greens and a near-white subject.
![Goat](figures/samples/goat.jpg)

**Portrait, overcast daylight.** Skin hue against a grey background.
![Portrait, daylight](figures/samples/portrait_daylight.jpg)

**Portrait, tungsten interior** (no white balance). Light rich in red weights the long-wavelength end of the
reconstructed spectra.
![Portrait, tungsten](figures/samples/portrait_tungsten.jpg)

**Hand on blue cloth.** A saturated blue next to skin.
![Hand on blue cloth](figures/samples/hand_blue_cloth.jpg)

**Sky (+0.8 EV).** Blue between clouds.
![Sky](figures/samples/sky.jpg)

**Synthetic chart** (DaVinci Wide Gamut / Intermediate; hue × saturation × lightness), with spektrafilm's default input
gamut compression (strength 1), the setting Arctic is designed for. The three renders are smooth; in the saturated
reds the pixel-to-pixel roughness is similar (Arctic 2026 30.9, Athanor 2026 beta 1 30.0, Hanatos 2026 35.1; mean
absolute Laplacian ×1000 over red pixels), and none shows banding.
![Synthetic](figures/samples/synthetic.jpg)

These samples illustrate the measured differences; they are not a perceptual study. At normal saturation, the three
renders differ little in most frames.

## 6. Limitations

- **Hanatos is disadvantaged by this metric.** It is designed to be used with per-film adaptation in spektrafilm, which
  the spectral metric doesn't apply.
- **Arctic's training data is not documented here.** Its scores may include sets it was trained on.
- **Some of Athanor's numbers are in-sample.** The SG and HR-1 film frames use charts in Athanor's training data.
  Held-out figures are given where they could be computed.
- **The test sets are small.** The film-frame comparison covers few frames (2–3 per condition). The UEF natural set has
  219 spectra, so its interval is wide (±0.02 stops).
- **Upsamplers don't separate on the SG under tungsten.** Under the GE bulb, Portra 400 SG frames show a residual film-model
  error (about 0.04 D with measured spectra) larger than the differences between upsamplers. The chain fits best when
  Portra's layers are assumed balanced near 5,000 K rather than the D55 in its profiles (below). That is a film-profile
  matter, not an upsampler one.
- **The spectral range ends at 730 nm.** The i1Pro measures 380–730 nm, and values beyond are extended flat.
- **Beta 1 excludes the UEF sets for licence reasons.** An internal build that included them (alpha 10) scored 0.082 on
  Munsell and 0.231 on UEF natural objects, indicating that these sets carry information beta 1 lacks.

![Portra balance](figures/portra_balance.png)

## 7. Future work

- More natural-object spectra under licences compatible with share-alike use, or a licence for the UEF sets.
- An objective that weights film sensitivities directly, not only colour reproduction.
- Smoothing that varies with the density of training data.
- Measurements beyond 730 nm for infrared-sensitive films.
- A self-contained configuration for the scripts.

## 8. Reproduction

- `src/build_alchemy2026_a8.py --public --clean --issa 2000`: per-cell solution (`--cv K` for cross-validation).
- `src/smooth_all_a7.py <raw> 0.3 300 <out>`: smoothing; `src/blend_purple.py 0.6 0.2 <out>`: the purple step.
- `src/bench_final.py`, `src/heldout_clean.py`: the spectral evaluation. `src/chain/`: the film-frame evaluation.
  `src/roughness.py`, `src/purple_lin.py`: roughness checks.
- `src/fetch_public_data.py`: fetches ISSA and Morimoto. NIST and UEF are fetched by hand (links in CREDITS.md).
- `src/render_charts.py`, `src/make_figures.py`: figures.
- Paths come from environment variables: `SPEKTRA_WORK`, `SPEKTRA_PROJECT` and `SPEKTRA_LUTS` (spektrafilm's
  `spectral_upsampling` folder).

The table is `tables/athanor2026beta1_reflectance_xy_tc.{npy,toml}`. Copy both files into spektrafilm's
`data/luts/spectral_upsampling/`.

## 9. References

- A. Volpato, spektrafilm. https://github.com/andreavolpato/spektrafilm
- J. Hanika, vkdt (Hanatos spectral upsampling). https://github.com/hanatos/vkdt
- Y. Lu, S. Wuerger et al., The International Skin Spectra Archive (ISSA), Scientific Data 12 (2025), doi:10.1038/s41597-025-04857-5
- T. Morimoto, C. Zhang, K. Fukuda, K. Uchikawa, Optics Express, doi:10.1364/OE.441063; dataset "Spectral dataset of daylights and surface properties of natural objects measured in Japan", v1.2, doi:10.5281/zenodo.5217752
- NIST, Reference Data Set of Human Skin Reflectance. https://catalog.data.gov/dataset/reference-data-set-of-human-skin-reflectance
- Computational Spectral Imaging Research Group, University of Eastern Finland, spectral databases. https://sites.uef.fi/spectral/databases-software/
- CIE 224:2017, CIE 2017 Colour Fidelity Index for accurate scientific use.
- Academy of Motion Picture Arts and Sciences, RAW to ACES. https://github.com/AcademySoftwareFoundation/rawtoaces
- Wētā Digital, PhysLight. https://github.com/wetadigital/physlight
- Y. Cai et al., MST++: Multi-stage Spectral-wise Transformer for Efficient Spectral Reconstruction, CVPRW 2022 (reviewed, not used).
- A. Karge, Open Film Tools: Camera Characterization for Cinematographers, HdM Stuttgart (reviewed, not used).

## Credits and licence

Sources, authors and licences: [CREDITS.md](CREDITS.md). Third-party notices: [NOTICE.md](NOTICE.md).

The licence follows spektrafilm's: code under the GNU GPL v3 or later ([LICENSE](LICENSE)); the table, the author's
measurements and the figures under CC BY-SA 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)). Use is free, credit is required,
and adaptations stay open. Credit: **Paulo Cunha Martins - Alchemy Color**, with spektrafilm by Andrea Volpato.

Copyright (C) 2026 Paulo Cunha Martins - Alchemy Color. This program is free software: you can redistribute it and/or
modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version
3 of the License, or (at your option) any later version. It is distributed WITHOUT ANY WARRANTY; see [LICENSE](LICENSE).

To cite Athanor 2026 beta 1, use [CITATION.cff](CITATION.cff) (GitHub: **Cite this repository**).

Athanor is an independent project. It is not affiliated with or endorsed by spektrafilm or Andrea Volpato, nor by any
manufacturer named here. Kodak, Portra, Vision3, Fujifilm, Velvia, CineStill, X-Rite, ColorChecker, Sony and other
product names are trademarks of their respective owners and are used only to identify the products measured or simulated.
