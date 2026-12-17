# Athanor 2027: a reflectance upsampling table for spectral film simulation

Paulo Cunha Martins - Alchemy Color. Athanor 2027 (version 1.0, 2026-12-17), the first release out of beta.

*An athanor is the alchemist's furnace, built to hold a steady, even heat over long periods for slow transformations. The name refers to the gradual, controlled conversion of measured spectra into a reflectance table.*

A camera or a grading pipeline gives a colour as three numbers, but film responds to the colour's full spectrum. Turning
the three numbers back into a spectrum has no unique answer: infinitely many spectra share one RGB value (metamers). An
upsampler therefore infers the most plausible spectrum, and that choice decides how the simulated film is exposed.

Athanor makes this inference statistical. Its prior is a set of real reflectance spectra: the author's spectrophotometer
readings of the Superchroma HR-1, ColorChecker SG and other charts, measured skin, natural objects, soils and
pigments, and the ACES and CIE training spectra. The table is one smooth surface fitted to all of them at once: for each
chromaticity it holds a smooth weighted fit (in log reflectance) to the measured spectra around it, moved onto exactly that colour. Tests are kept apart
from fitting: spectral sets used for fitting are scored held out, and the author's charts photographed on film (Kodak
Gold 200, Portra 400, UltraMax 400, CineStill 50D / 400D / 800T, Ektachrome E100) enter no fit at all; they set the conditions of a second test, in which each table's spectra and the
measured spectra are sent through the same film simulation and compared.

**New to spectral upsampling?** Start with the explainer: [What is a spectral upsampler? (PDF, 16 pages)](docs/what-is-a-spectral-upsampler.pdf), from the idea with no colour science to the formulas, and how this project came about.

**Use it now.** Athanor is available in [Negs](https://getnegs.com), a film-development app built on spektrafilm:
in the browser at [getnegs.com/try](https://getnegs.com/try/) (nothing to install) and as a desktop app for macOS,
Windows and Linux ([releases](https://github.com/noahhaasis/negs/releases)). In spektrafilm itself, copy the table
files into its spectral-upsampling folder ([section 8](#8-reproduction)).

> ### ▶ Interactive comparison: Hanatos 2026 | Arctic 2026 | Athanor 2027
> [![Three-way comparator](figures/samples/various_greens_sky.jpg)](https://alchemy-color.github.io/athanor/compare.html)
>
> **[Open the comparator](https://alchemy-color.github.io/athanor/compare.html)**: drag two boundaries across the
> three renders of each sample, and zoom and pan into detail (landscapes, foliage, reds, skin, eight portraits and a
> synthetic chart, all on the author's Kodak UltraMax 400 build). The page is also in the repository as
> [docs/compare.html](docs/compare.html) and works offline when opened from a downloaded copy.
> Static side-by-side images are in [section 5.3](#53-image-samples).

## Abstract

Athanor 2027 is a lookup table that assigns a reflectance spectrum (380–780 nm, 5 nm steps) to every chromaticity, for
the spectral film simulation [spektrafilm](https://github.com/andreavolpato/spektrafilm) by Andrea Volpato. We compare it
with Hanatos 2026 and Arctic 2026 (beta 04) in three ways: how closely the inferred spectra expose five film stocks the
way measured spectra do (in stops, under seven lights); how far each table's spectra move a simulated negative away
from the one simulated from the measured spectra (in density, in the conditions of 18 real chart frames); and a set of
character checks (sky, foliage, green–yellow separation, crimson, skin).

**Main results.** On six held-out sets under seven lights, Athanor 2027 is never significantly worse than Arctic 2026 or
Hanatos 2026 (paired bootstrap, 95 %). It has the lowest error on skin (0.023 stops, against 0.063 for Arctic and 0.080
for Hanatos), on ColorChecker SG colours and on Morimoto's natural objects, and is not significantly worse than Arctic
on the University of Eastern Finland (UEF) Munsell and natural-object sets, where the 2026 betas were behind (UEF
natural objects under D65: 0.237 against 0.223, difference +0.014 stops, 95 % interval −0.002 to +0.031). Near neutral it
is as smooth as Hanatos 2026 from cell to cell (roughness 2.9 against 3.1 milli-stops; beta 2.1: 6.1); Hanatos has
less fine ripple there, and Athanor 2027 the least over the sRGB, P3 and BT.2020 regions (section 5.1). On the film
frames it is lowest or tied on all 18, although all three tables lie within the film model's own error there.

**Correction, 2026-12-17.** Until this date the Hanatos 2026 table was read here as an emission table with a D55 white,
like spektrafilm's Hanatos 2025 table. The table this project built from vkdt's 2026 tool is in fact a reflectance table
for D65 (section 1), and the wrong reading made Hanatos 2026 look worse than it is (skin 0.146 instead of 0.080 stops).
Every Hanatos 2026 number, atlas sheet and render here was recomputed; details in [CHANGELOG.md](CHANGELOG.md).

**Versions.** The 2026 betas solved each chromaticity cell on its own and smoothed afterwards. Athanor 2027 fits the
whole table in one regularised solve that keeps every cell on its exact colour, adds a term for film-layer exposures,
and trains on more pigment and soil spectra. Beta 2.1's rim (the outer 10 % toward the spectral locus) is kept. The
beta tables stay in `tables/`. Details: [CHANGELOG.md](CHANGELOG.md).

### Athanor 2027 at a glance

Lowest value of each row in bold.

| | Hanatos 2026 | Arctic 2026 | Athanor 2026 beta 2.1 | Athanor 2027 |
|---|---|---|---|---|
| Skin, held-out subjects (stops, D65) | 0.080 | 0.063 | **0.021** | 0.023 |
| Munsell, UEF (stops, D65) | 0.201 | **0.100** | 0.112 | 0.102 |
| Natural objects, Morimoto, held out (stops, D65) | 0.291 | 0.193 | 0.190 | **0.176** |
| Roughness near neutral (milli-stops) | 3.1 | 10.2 | 6.1 | **2.9** |
| Film frames: mean rms density against the measured-spectra path, 17 negatives | 0.046 | 0.039 | **0.037** | **0.037** |

<details><summary>Show the wavelength-sweep animation of the rim (beta 2 vs beta 2.1; Athanor 2027 keeps this rim)</summary>

![Wavelength sweep: Athanor 2026 beta 2 (left) and beta 2.1 (right)](figures/wavelength_sweep_b2_vs_b21.gif)

*The table one wavelength at a time, 380–780 nm (reflectance per cell over the table's chromaticity square, log scale).
Left: beta 2, with a ragged rim and dark specks near the spectral locus. Right: beta 2.1, smooth up to the locus; outside
it each cell carries the wavelength its ray from white reaches (the bright beam). Idea and first capture: Hanatos.
Video: [figures/wavelength_sweep_b2_vs_b21.mp4](figures/wavelength_sweep_b2_vs_b21.mp4).*

</details>

## Contents

- [1. Background](#1-background)
- [2. Data](#2-data)
- [3. Method](#3-method)
  - [3.1 Chromaticities outside the spectral locus](#31-chromaticities-outside-the-spectral-locus)
- [4. Evaluation](#4-evaluation)
- [5. Results](#5-results)
  - [5.1 Atlas](#51-atlas)
  - [5.2 What was tried and not kept](#52-what-was-tried-and-not-kept)
  - [5.3 Image samples](#53-image-samples)
- [6. Limitations](#6-limitations)
- [7. Future work](#7-future-work)
- [8. Reproduction](#8-reproduction)
- [9. References](#9-references)
- [Credits and licence](#credits-and-licence)

## 1. Background

A film's three layers have spectral sensitivities that are not linear combinations of the CIE colour-matching functions,
so the spectrum chosen for a colour changes the simulated exposure. spektrafilm ships the Hanatos method and, on its experimental branch, the Arctic 2026 reflectance table (192 × 192
chromaticity cells × 81 bands, scene illuminant D65). Athanor uses Arctic's file format. In earlier work on this project,
media built from manufacturer datasheets rendered with a magenta cast under Hanatos 2025 without per-film adaptation.
Arctic's table holds spectra only inside the spectral locus (cells outside it, 34 % of its grid, are empty by design,
since no real surface has those chromaticities); it is meant to be used after spektrafilm's input gamut compression,
which moves every input colour inside the locus before upsampling. All image and film-frame comparisons here use that
compression. The spectral metric and the table diagnostics (sweep, roughness, smoothness, character checks) read the
tables directly; the sweep at s ≥ 0.95 therefore probes a region Arctic is not designed to be read in.

Terms used below:
- **Hanatos 2026** is not an official release. It is a table built by this project with the 2026 version of Johannes
  Hanika's spectral upsampling tool in vkdt (`mkspectra`, vkdt commit a60d1c9), turned into a 192 × 192 × 81 spectra table
  with spektrafilm's own `compute_lut_spectra`, as for Hanatos 2025. Built this way the table is a reflectance table for
  D65: each cell's spectrum times D65 has the cell's chromaticity (within 0.001 in xy near white, 0.005 on average inside
  the locus), and it is read as such here, exactly like Arctic and Athanor. spektrafilm's shipped Hanatos 2025 table is
  an emission table read with a D55 white; reading the 2026 table that way reproduces X, Y, Z at only 0.92, 0.88 and 0.80
  of their true values (see the correction above). Descriptor: `src/hanatos2026vkdt_reflectance_xy_tc.toml`.
- **Datasheet build** means a film profile built by this project from the manufacturer's published datasheet (curves
  extracted from the PDF), as opposed to the profiles bundled with spektrafilm.

## 2. Data

All charts were measured by the author with an X-Rite i1Pro 3 in M0 mode, which reads 380–730 nm. How the missing
735–780 nm is filled is described in section 3.
The instrument reports 10 nm steps; readings are resampled to the 5 nm grid by linear interpolation. Against cubic or
PCHIP interpolation this changes film-layer exposures by 0.004–0.009 stops rms (max 0.03–0.10 stops on the HR-1),
well below the upsampler errors on the chart and natural sets reported in section 5 (`src/interp10.py`).

![Charts](figures/charts.png)

| Set | Spectra | Role in Athanor 2027 | Licence |
|---|---|---|---|
| Superchroma HR-1 (author's measurement) | 1,131 (867 after removing near-neutrals with C\*ab < 4), pooled into 533 | training | CC BY-SA 4.0 |
| X-Rite ColorChecker SG (author's measurement) | 140 measured; 87 used (81 colours with C\*ab ≥ 4 + the 6 Classic greys), kept as measured | training; the 6 greys are the grey reference | CC BY-SA 4.0 |
| CMP DT2, a custom chart, ColorChecker Passport and Video (author's measurements) | 246, 150, 30, 17 (`data/charts/athanor2027_own_charts.tsv`) | training (new in 2027; they lowered accuracy with the betas' per-cell solver, and help the whole-table solve on Munsell) | CC BY-SA 4.0 |
| IT8.7 (author's measurement) | 201 | not used: photographic dyes; raised the cross-validated SG error (0.122 → 0.142) | — |
| Munsell soil colour chart (Fadillah, Zenodo 8346858) | 210 | training (new in 2027) | CC BY 4.0 |
| Mogao Grottoes mural pigments (Liu, Zenodo 7013793) | 102 | training (new in 2027) | CC BY 4.0 |
| RAW to ACES training spectra | 190 | training | A.M.P.A.S. (via colour-science) |
| CIE 224:2017 colour fidelity samples | 99 | training | via colour-science (BSD-3) |
| Morimoto et al., natural objects, v1.2 | 359 (25 end at 730 nm; completed, section 3) | training | CC BY 4.0 |
| NIST human skin reflectance | 100 | training | NIST data |
| International Skin Spectra Archive (ISSA) | 2,000 of 12,215 records from 80 % of subjects | training; the other 20 % of subjects are a test set | CC BY 4.0 |
| UEF Munsell matt; UEF natural colours | 1,269; 219 | test only (UEF grants no licence for commercial use) | UEF terms |

Film data: Kodak Portra 400, Gold 200, UltraMax 400, CineStill 50D / 400D / 800T (Vision3 50D / 250D / 500T) and
Ektachrome E100 were shot against the charts in exposure brackets (the in-camera EV is in each raw file's name), and
digitised as camera raw with a Sony A7 IV (spectral sensitivities from Wētā Digital's PhysLight). One Gold 200 roll was
shot in direct sun, modelled as D55. Patch values extracted from the scans
are in `data/film_patches/` (no images); spectrophotometer and iPad-backlight readings of negatives in `data/film_spectra/`. The author's UltraMax 400 datasheet build, used for the image samples, is in
`data/media/`.

**Light sources.** Both lamps were measured by the author, the tungsten bulb on 2024-02-26 and the LED on 2024-02-27 (spectra in `data/illuminants/`; reports from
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

Steps 1–3 prepare the data as in beta 2; steps 4–6 are new in Athanor 2027; steps 7–8 are beta 2.1's rim and colour fix.

1. **Training spectra** are the sets marked "training" above, each normalised to X+Y+Z = 1 under D65.
2. **Tails beyond the i1Pro range (from beta 2).** The i1Pro stops at 730 nm and ISSA records stop at 700 or 740 nm.
   Beta 1 repeated the last value up to 780 nm, which left a step at 730 nm in 9.7 % of the table's cells. Beta 2
   predicts each missing tail from the shape of the last 150 nm, by ridge regression trained on full-range spectra
   (Morimoto, NIST, ACES and CIE sets; for ISSA skin, on NIST skin only). On held-out library spectra the predicted tail
   is closer to the truth than the flat extension (rms reflectance 0.042 vs 0.048 for charts cut at 730 nm;
   0.0035 vs 0.0108 for skin cut at 700 nm). A data fault was found on the way: 25 of the 359 Morimoto records (camellias,
   petunia, leaves) end at 730 nm and are stored as zero beyond it; they are completed the same way. Cells with a 730 nm
   step: 9.7 % → 0.1 %. Code: [src/tails.py](src/tails.py).
3. **HR-1 pooling (from beta 2).** Dense charts give a cell's neighbourhood near-identical colours with different
   spectra; the solution then flips between them from cell to cell, which shows as fine ripples (kinks). The HR-1 is
   pooled into one mean spectrum per group of colours within ΔE00 4 (average-linkage clustering); groups that the SG
   already covers within that distance are dropped, and the SG is kept as measured. The mean spectrum has exactly the
   mean colour, so pooling costs no colour accuracy. 867 HR-1 colours → 533. Switch: `A8_POOL=4`.
4. **One solve for the whole table (new in 2027).** For each of the 81 bands, the log reflectance over the table's
   192 × 192 chromaticity grid is a thin-plate smoothing spline (a discrete thin-plate penalty in the table's own
   coordinates) fitted to all training spectra at once: it minimises the
   weighted squared distance to each spectrum at that spectrum's chromaticity (bilinear interpolation between cells)
   plus β times the bending energy of the surface (squared second differences across cells). All bands share one
   sparse factorisation. Smoothness is therefore part of the solution, not a later pass, and there are no per-cell
   neighbourhoods to flip between. β = 550 sets the roughness near neutral (section 5.1); a larger β (1,500) is smoother still (1.7 milli-stops) but
   begins to yellow real grass.
5. **Exact colour inside the solve (new in 2027).** A spline of log spectra does not by itself give each cell its own
   chromaticity. The solve alternates two steps ten times: every cell's spectrum is moved onto its exact colour by the
   smallest change that is smooth in wavelength (Gauss-Newton), and the surface is refitted with a pull toward those
   exact-colour spectra. A final projection leaves every cell inside 97 % saturation on its colour (in-locus mean
   |Δxy| 8·10⁻⁶ in the stored half-precision table).
6. **Weights and the film term (new in 2027).** Sets do not count equally: the natural sets (ACES, CIE, Morimoto) weigh
   6, skin (ISSA, NIST) 3, charts and pigments 1; the hundred real leaves among the natural spectra (chlorophyll red
   edge, green chromaticity) weigh 1.5 times more, so that greens follow foliage rather than green pigments. The film
   term asks more directly for what the benchmark measures. The spectrum that minimises the log-exposure error of a
   film layer at a chromaticity is the one that gives the mean log exposure of the real spectra of that colour. That
   mean is fitted as a smooth field over the grid, with the same spline, for 144 exposure functionals: the three layers
   of 24 representative colour films (k-means over the sensitivities of 239 colour film profiles) under D65 and illuminant A
   (`data/athanor2027/film_functionals.npz`). In the last three iterations each cell is also pulled toward those
   exposures, in proportion to how much data is near it (capped). The gain is small (Munsell 0.099 → 0.096, Morimoto held out
   0.198 → 0.194 stops in the test builds): most of the improvement over the betas comes from the data and the
   whole-table fit. Code: [src/athanor2027/](src/athanor2027/) (`sp.py` grid and spline, `a27.py` solver, `build.py`).
7. **Rim (from beta 2.1).** From 90 % of the way from white to the spectral locus outward, each cell lies on a ray
   from the D65 white. Its spectrum is a mix of two spectra on that ray: the table's own spectrum at 90 % (inside the
   smooth, measured region) and the 5 nm locus spectrum the ray reaches (two adjacent 5 nm bands weighted by where the ray
   crosses the locus edge, or 700 / 380 nm on the purple line). The mix weight is set so the result lands exactly on the
   cell's chromaticity, and the mix fades in over 90–98 % so the interior is untouched. Cells outside the locus take
   their ray's locus spectrum, the limit of the mix, because spektrafilm's cubic lookup reads a 4 × 4 block of cells and
   so reads outside cells for colours from about 96 % saturation on. The construction is deterministic, smooth in hue and
   saturation, and needs no fitting. The small remaining colour error is corrected multiplicatively, R → R·exp(c·A)
   with three numbers c solved by Newton's method (A: the D65-weighted colour-matching functions), which cannot empty a
   band; a cell this cannot fix gets the additive projection with a floor (no band below 30 % of its value). Single
   faint cells left within the rim (d < 0.97) are raised to their 3 × 3 neighbourhood median and corrected the same way.
   Code: [src/rim3.py](src/rim3.py), [src/expfix.py](src/expfix.py).
   *Why it changed:* beta 2 fitted a sigmoid-polynomial spectrum (Jakob & Hanika 2019) to each rim cell. Stepping
   through the table one wavelength at a time, Hanatos found the result ragged: many fits had failed, and neighbouring
   cells landed on different spectra. The construction above needs no fitting, so it cannot fail that way.
8. **Colour fix.** Any cell whose colour is off by more than 10⁻⁴ in xy is corrected with the same multiplicative step,
   which never clips a band to zero. In-locus mean |Δxy|: beta 1 2.7·10⁻³, beta 2 6.2·10⁻⁴, Athanor 2027 8·10⁻⁶.
9. **Settings** were chosen on held-out scores and real foliage, not on the film negatives, which enter no fit: set
   weights, leaf weight and β as above; pull ρ = 3; film-term weight μ = 10; rim from 90 % saturation with an 8 % fade.
   The variants tried are in section 5.2.

<details><summary>Show how the 2026 betas solved the table (per-cell solver, replaced by steps 4–6)</summary>

- **Per-cell solution.** For each chromaticity cell, a local prior is formed in log-reflectance space from the 80
   training spectra nearest in chromaticity (12 principal components; local covariance shrunk 25 % toward the global
   one). The spectrum is the prior's most probable member that reproduces the cell's chromaticity exactly (sequential
   quadratic programming). Where the solver does not converge, mostly outside the spectral locus, an earlier table
   built by the same approach from the author's charts fills in.
- **Constrained smoothing.** Every cell is relaxed toward the mean of its four neighbours with a pull λ = 0.3 toward its
   own solution, and projected back onto its exact XYZ and non-negativity (300 iterations).
- **Saturated purples.** In the non-spectral hue wedge (seen from the D65 white, between the 380 nm and 700 nm ends of
   the locus) and beyond 60 % of the distance to the purple line, cells are blended toward a table trained on the charts
   and the ACES / CIE sets only, which is smoother there. Both tables give each cell the same XYZ.
- Settings (12 components, 80 neighbours, 25 % shrinkage) were held at their initial values: a grid over 8–16, 40–160
   and 10–50 % changed cross-validated error by less than 0.008 stops.


</details>

Beta 1 corresponds to internal build alpha 11; it is kept in `tables/` for reference.

### 3.1 Chromaticities outside the spectral locus

Athanor 2027, like beta 2.1, is defined over the whole table, including chromaticities outside the spectral locus. Each of these maps to the
locus spectrum on its ray from the D65 white, so input with no gamut compression extends to the spectral boundary
instead of falling into empty cells.

**Definition.** A chromaticity outside the 380–700 nm locus polygon is assigned the 5 nm locus spectrum where its ray from
the D65 white crosses the locus (step 7). The table is therefore defined and continuous everywhere: at the locus the
rim's mix reaches the same spectrum from inside. The mapping works like absolute-colorimetric clipping onto the spectral
boundary along lines of constant dominant wavelength. Colour is **constant along each ray** beyond the locus. Out-of-locus values
are not given new, more saturated colours; they render as the most saturated colour of their dominant wavelength that has a physical
spectrum. They stay distinct across hue (the locus wavelength changes with the ray's angle), not along saturation.

**Comparison.** Arctic 2026 leaves the cells outside the locus empty (34 % of its grid; section 1). An empty spectrum
exposes no film layer, so out-of-locus pixels print as black or dark blotches unless the input is gamut-compressed
first.

**Where it is useful.** With spektrafilm's input gamut compression set to 0, when flat, fully saturated colour is
wanted rather than a compressed roll-off:
- narrow-band emitters, such as LEDs, neon, stage and club lighting, lasers, and saturated screens or signage;
- camera-matrix output: a 3 × 3 camera-to-XYZ matrix puts saturated, real colours outside the locus and gives
  negative RGB components. In a saturated Canon CR3 test frame (IMG_9675, decoded with the camera's own matrix), 4.8 % of
  pixels fall outside the locus and 16.8 % lie at or above 90 % saturation;
- technical renders, where a saturated input should reach the film's most saturated response for its hue, not be
  pulled toward white.

Input gamut compression remains the creative option: it trades saturation for tonal separation inside the locus,
and it is what to use when gradations within saturated light (for example the falloff of an LED on a wall) should
stay visible.

**Limits.** Along a ray beyond the locus, all values render the same, so gradations of saturation in that region are
lost (as with any clipping). Near the locus, the rim's spectra change quickly: a median of about 6 stops of film-layer change
between 90 % saturation and the locus (Portra 400, over hues; more where a layer barely responds to the locus
wavelength), inherent in reaching exact locus spectra. A 3D LUT baked from the table at
49³ samples that change too coarsely and can show ripples there (seen in IMG_9675 with compression at 0); a finer
bake (97³ in the same test) removes most of them.

## 4. Evaluation

**Spectral metric.** Each measured spectrum is converted to linear BT.2020 RGB under D65 and passed through each
upsampler's table, read as a reflectance table under D65 (all three; for Hanatos 2026 see section 1), with the cubic
lookup spektrafilm uses. The reconstructed and the measured spectrum then expose the three layers of five
films (Kodak Portra 400 and Gold 200 [datasheet builds], Vision3 500T and 250D, Fujifilm Velvia 50) under D65 and under the
measured tungsten bulb (its spectrum, measured to 730 nm, is held flat from there to 780 nm). The error is the root mean square, over spectra, films and layers, of
log2(exposure_reconstructed / exposure_measured), in stops. 95 % intervals are from 1,000 bootstrap resamples of the
spectra, which are treated as independent; ISSA holds several records per subject, so its intervals are optimistic. For sets in Athanor's training, held-out estimates are reported instead. For Athanor 2027 the whole table is
rebuilt without the set (NIST skin, Morimoto), or in ten folds without a tenth of the SG colours, and the left-out spectra
are scored on that table ([src/athanor2027/hold.py](src/athanor2027/hold.py)); for the betas the set was removed and its
chromaticities solved directly (point solves, no smoothing).

**Release criterion (fixed before any 2027 variant was built).** On every held-out set and under every light, Athanor
must be lower than, or within noise of, both Arctic 2026 and Hanatos 2026. "Within noise" is a paired bootstrap over the
spectra of rms(Athanor) − rms(other): a case fails if the 95 % interval (400 resamples) lies entirely above zero. Lights: D65, the
measured tungsten bulb, CIE A, LED-B4, LED-V2, FL11 and LED-RGB1 (6 sets × 7 lights × 2 references = 84 comparisons).

**Film-frame metric.** A simulation chain (chart spectra × light → camera → upsampler → film → scan) predicts each patch's
density in the scanned negative, once with the measured spectra and once with each upsampler's spectra. Exposure is
fitted on the chart's greys (the six ColorChecker Classic greys on the SG). Reported: the rms density difference between
the two paths, which isolates the upsampler from the film model, and the film model's own error against the real scan.

**Reading the negatives: a camera, not a densitometer.** A simulated negative has a full transmittance spectrum, so any
instrument with a known spectral response can read it; Status M is only one such reading. The negatives were digitised
as camera raw with a Sony A7 IV, backlit by a Yujiled D50 LED, both with known spectra (PhysLight's sensitivities; the
author's measurement of the LED). The chain reads each simulated negative exactly as the scan did (transmittance × LED ×
A7 IV sensitivities, as density over the film base) and compares it with the real camera-raw density, patch by patch;
no conversion to Status M is needed. A Bayer sensor is itself a three-band instrument, like a densitometer, and here:

- **Nothing is interpolated.** Each raw file is read linearly at half resolution: one value per colour from each 2 × 2
  Bayer block, no demosaicing and no white balance. A patch value is the median of thousands of such pixels.
- **One frame measures a whole chart** (140 patches on the SG, more on the HR-1), across seven film stocks, which a spot
  densitometer could not do at this scale. The camera's bands are wider than Status M's, so the test is stricter on dye
  shape away from the peaks, where upsamplers differ.
- **It agrees with a spectrophotometer (basic readings).** The light through one Gold 200 negative (SG frame at its
  metered exposure, 24 ColorChecker Classic patches) was read with the i1Pro 3 in emission mode, hand-held on the
  projected image. Weighted by the A7 IV sensitivities, the spectra predict the camera-raw densities to
  0.016 / 0.015 / 0.013 D rms (R / G / B, after one offset per channel of +0.01 / −0.01 / −0.03 D), with unit slope:
  comparable to the repeatability of a good densitometer.
- **The ranking did not change with a different backlight.** One Gold 200 negative (SG, +1 EV) was also scanned with
  an iPad screen as backlight. Against the measured-spectra path the upsamplers read 0.031 / 0.020 / 0.019 / 0.019 D
  (Hanatos 2026 / Arctic 2026 / beta 2.1 / Athanor 2027) with the iPad white as the modelled backlight, and
  0.026 / 0.016 / 0.015 / 0.015 D on the LED scan of the +1 EV SG frame of the same roll: the same order (rerun 2026-12-17).
- **Narrower bands check the film model.** One Portra 400 negative was read with the iPad showing one primary at a time
  (red, green, blue, each measured with the i1Pro): narrower bands, nearer to a densitometer's. No upsampler is involved
  in that reading; its result is in section 5.

Limits: three bands per light, not a spectrum; flare on very dense negatives has not been tested; the spectrophotometer
check covers one frame of one film. The readings are in `data/film_spectra/`.

![i1Pro spectra and A7 IV check](figures/a7iv_vs_i1pro_gold200.png)

![iPad primaries and backlight check](figures/backlight_check.png)

**Wavelength sweep (from beta 2.1).** Spectral colours from 400 to 700 nm in 0.25 nm steps, at a fixed fraction s
of the way from white to the locus, are looked up as spektrafilm does (cubic, 4 × 4 cells) and turned into Portra 400
layer exposures under D65. Reported: the largest second difference along the sweep, in stops; a jump in the table shows
as a spike ([src/sweep.py](src/sweep.py)).

| Worst step along the sweep (stops) | s = 0.90 | s = 0.95 | s = 0.98 |
|---|---|---|---|
| Athanor 2026 beta 1 | 0.005 | 1.47 | 3.26 |
| Athanor 2026 beta 2 | 0.006 | 0.26 | 2.11 |
| Athanor 2026 beta 2.1 | 0.006 | 0.009 | 0.012 |
| **Athanor 2027** | 0.001 | 0.008 | 0.021 |
| Arctic 2026 beta 04 | 0.013 | 0.034 | 0.066 |

At s = 0.995 every table spikes. Beta 2.1 and Athanor 2027 do so only in deep red (645–660 nm; 36 and 35 stops), where
successive 5 nm locus points lie less than two cells apart and the green and blue layers have essentially no response;
Arctic spikes near 510 nm (6 stops), and betas 1 and 2 in the green (80 and 85 stops). The size of these spikes is the
logarithm of a near-zero exposure and has no physical meaning; only their presence and place do.

![Table slices at six wavelengths: Athanor 2027, beta 2.1, beta 2, Arctic](figures/rim_slices.png)

The rim itself, as an animation of the same slices, beta 2 beside beta 2.1: see [Athanor 2027 at a glance](#athanor-2027-at-a-glance).

*Table slices (reflectance at one wavelength over the table's chromaticity square, log scale). From the top:
Athanor 2027, beta 2.1, beta 2, Arctic 2026, each drawn up to 90 % of the way from white to the spectral locus; the
rest is black. The grey scale runs from 10⁻³ (black) to 10⁰·⁵ (white); Arctic's empty cells are black inside its
outline. Inside that limit beta 2 and beta 2.1 are the same table, and Athanor 2027 is smoother: the streaks
of the betas' interior are much fainter. The rim beyond 90 % is left out because beta 2.1 and Athanor 2027 mix in each ray's
pure locus spectrum there (section 3, step 7), which at that ray's wavelength shows as a bright spot inside the locus and a
beam outside it; beta 2's ragged rim at 500 and 530 nm is in the animation.
Script: [src/rim_slices.py](src/rim_slices.py) (`--rim` draws up to the locus, `--outside` everything).*

**Roughness.** The second difference of the Portra 400 layer exposures across neighbouring cells, p95 within 0.06 xy of
the D65 white, in milli-stops: a proxy for banding in smooth gradients.

**Character checks (from beta 2).** A smoother candidate is rejected if it loses what the earlier tables render well
([src/gate.py](src/gate.py), plus measurements on the rendered samples). On Portra 400 under D65, through each table:
sky chroma of five sRGB sky blues; the film-hue span from sRGB yellow to green; the film hue of crimson and rose reds
(sRGB hue 340–350°, which Hanatos renders more magenta); held-out ISSA skin; and the film hue of the green pixels of five
real frames (orchard grass, goat, phacelia, quince, raspberries), on UltraMax 400 and Portra 400
([src/athanor2027/fol.py](src/athanor2027/fol.py)). The foliage check was added after a pooled
variant passed the synthetic checks but yellowed real grass by 5°.

| Check (Portra 400, D65) | Hanatos 2026 | Arctic 2026 | Athanor beta 1 | Athanor beta 2 | Athanor 2027 |
|---|---|---|---|---|---|
| Sky chroma (stops) | 1.65 | 1.09 | 1.26 | 1.24 | 1.24 |
| Yellow → green film-hue span | 43.3° | 43.0° | 42.9° | 41.2° | 37.3° |
| Crimson film hue (lower = more magenta) | 9.7° | 17.0° | 15.8° | 17.1° | 18.1° |
| Orchard grass film hue, UltraMax 400 ᵈ / Portra 400 | 122.6° / 114.0° | 117.2° / 112.9° | 125.8° / 120.5° | 126.0° / 120.8° | 125.9° / 120.7° |

ᵈ The author's datasheet build, as in the samples of 5.3. Beta 2.1 equals beta 2 here (126.0° / 120.8°). On the goat,
phacelia, quince and raspberry frames Athanor 2027 is within 0.5° of beta 2.1 on both films. The yellow → green span is
narrower than in the betas; it is a synthetic check on sRGB primaries, and the real greens did not move.

## 5. Results

![Benchmark](figures/benchmark.png)

Error in stops, D65 / tungsten, [95 % interval at D65]:

| Spectra | n | Hanatos 2026 | Arctic 2026 | Athanor 2026 beta 2.1 | Athanor 2027 |
|---|---|---|---|---|---|
| ISSA skin, held-out subjects | 1,000 | 0.080 [0.078–0.081] / 0.049 | 0.063 [0.061–0.065] / 0.064 | 0.021 [0.020–0.022] / 0.018 | 0.023 [0.021–0.024] / 0.020 |
| NIST skin | 100 | 0.080 [0.077–0.084] / 0.053 | 0.044 [0.039–0.049] / 0.047 | 0.020 / 0.020 ᵃ | 0.026 [0.024–0.029] / 0.029 ᵃ |
| Munsell (UEF) | 1,269 | 0.201 [0.192–0.210] / 0.220 | 0.100 [0.095–0.104] / 0.107 | 0.112 [0.108–0.116] / 0.111 | 0.102 [0.099–0.105] / 0.101 |
| Natural objects (UEF) | 219 | 0.283 [0.255–0.308] / 0.180 | 0.223 [0.201–0.242] / 0.160 | 0.243 [0.219–0.267] / 0.155 | 0.237 [0.214–0.261] / 0.148 |
| Natural objects (Morimoto) | 359 | 0.291 [0.267–0.315] / 0.217 | 0.193 [0.179–0.208] / 0.179 | 0.190 / 0.187 ᵃ | 0.176 [0.164–0.188] / 0.171 ᵃ |
| ColorChecker SG colours | 81 | 0.329 [0.278–0.379] / 0.358 | 0.183 [0.156–0.211] / 0.166 | 0.113 / 0.123 ᵇ | 0.122 [0.101–0.145] / 0.134 ᵇ |

ᵃ held out of training (2027: the whole table rebuilt without the set; betas: point solves). ᵇ 10-fold cross-validation
over the chart patches.

Athanor 2027 passes the release criterion of section 4: none of the 84 comparisons is significantly worse than Arctic
2026 or Hanatos 2026. Beta 2.1 failed it on Munsell under five lights and on the UEF natural objects under D65.
Against beta 2.1, Munsell and both natural sets improve; skin and the SG colours are slightly
higher (skin 0.021 → 0.023 stops), the price of a smoother table that also has to fit more pigments.

**Under narrow-band light** (added after external review). The spectral metric was repeated under four CIE illuminants with structured spectra:
LED-B4 (phosphor-converted white LED), LED-V2 (violet-pumped LED), FL11 (tri-band fluorescent, narrow emission lines)
and LED-RGB1 (three narrow-band emitters). Upsamplers are unchanged (tables are still indexed under D65); only the
light that exposes the film differs, which isolates metameric failure of the reconstructed spectra.
Error in stops, LED-B4 / LED-V2 / FL11 / LED-RGB1:

| Spectra | Hanatos 2026 | Arctic 2026 | Athanor 2026 beta 2.1 | Athanor 2027 |
|---|---|---|---|---|
| ISSA skin, held-out subjects | 0.042 / 0.098 / 0.090 / 0.042 | 0.045 / 0.071 / 0.036 / 0.052 | 0.015 / 0.025 / 0.023 / 0.015 | 0.016 / 0.027 / 0.025 / 0.017 |
| NIST skin | 0.050 / 0.097 / 0.105 / 0.054 | 0.035 / 0.048 / 0.034 / 0.040 | 0.015 / 0.018 / 0.023 / 0.017 ⁱ | 0.023 / 0.028 / 0.030 / 0.026 ʰ |
| Munsell (UEF) | 0.138 / 0.211 / 0.122 / 0.179 | 0.081 / 0.110 / 0.086 / 0.088 | 0.085 / 0.126 / 0.087 / 0.103 | 0.077 / 0.112 / 0.081 / 0.089 |
| Natural objects (UEF) | 0.096 / 0.279 / 0.183 / 0.096 | 0.106 / 0.209 / 0.132 / 0.100 | 0.080 / 0.218 / 0.138 / 0.078 | 0.074 / 0.211 / 0.132 / 0.072 |
| Natural objects (Morimoto) | 0.140 / 0.310 / 0.211 / 0.133 | 0.158 / 0.218 / 0.172 / 0.166 | 0.115 / 0.165 / 0.116 / 0.125 ⁱ | 0.131 / 0.188 / 0.133 / 0.132 ʰ |
| ColorChecker SG colours | 0.229 / 0.344 / 0.223 / 0.300 | 0.187 / 0.223 / 0.197 / 0.155 | 0.100 / 0.122 / 0.106 / 0.122 ⁱ | 0.108 / 0.129 / 0.112 / 0.125 ʰ |

ⁱ beta 2.1: in Athanor's training (in-sample here). ʰ Athanor 2027: held out (set removed and the table rebuilt; SG
10-fold cross-validated), so these two columns are not comparable on the marked rows.
Athanor 2027 is lowest or within noise in every cell. The order of the other two depends on the light: under LED-B4 and
LED-RGB1 Hanatos 2026 is ahead of Arctic on skin (ISSA) and on both natural sets, and on Morimoto under LED-RGB1 it
equals Athanor 2027 (0.133 against 0.132); under D65, LED-V2 and FL11 it is last on every set. Between Arctic and
Athanor the order on Munsell and UEF natural objects also depends on the light. Errors do not grow systematically with
spectral structure: narrow-band light weights a few wavelengths, where reconstruction errors may be smaller or larger
than their broadband average. LED-V2 (strong violet emission) is the hardest of the four for all three tables on every
set except NIST skin, where FL11 is harder for Hanatos and Athanor.

Under CIE A (the seventh light) the errors are close to those under the tungsten bulb: ISSA skin, NIST skin, Munsell,
UEF natural, Morimoto, SG: Athanor 2027 0.021 / 0.028 / 0.101 / 0.172 / 0.172 / 0.132; Hanatos 2026
0.055 / 0.058 / 0.217 / 0.205 / 0.235 / 0.355.

**Film frames.** One frame per film, light and chart, all at +1 EV (the in-camera exposure is known for every frame), so
that every film is compared at the same exposure and away from the toe of its curve. Rms density, upsampler vs
measured-spectra path; the last column is the film model's own error (measured-spectra path vs the scan):

| Film, light, chart (frame) | Hanatos 2026 | Arctic 2026 | Athanor 2027 | film model |
|---|---|---|---|---|
| Portra 400, GE tungsten, SG (11) | 0.062 | 0.062 | **0.060** | 0.126 |
| Portra 400, LED, HR-1 (14) | 0.033 | **0.029** | **0.029** | 0.073 |
| Gold 200, LED, SG (1_08) | 0.026 | 0.016 | **0.015** | 0.044 |
| Gold 200, LED, HR-1 (1_17) | 0.042 | 0.036 | **0.034** | 0.066 |
| Gold 200, daylight, SG (306 / 322) | 0.027 / 0.026 | **0.017** / 0.017 | **0.017** / **0.016** | 0.060 / 0.082 |
| UltraMax 400, LED, SG (1_06) | 0.031 | **0.022** | **0.022** | 0.044 |
| CineStill 400D, LED, SG (04) | 0.038 | **0.028** | **0.028** | 0.040 |
| CineStill 400D, LED, HR-1 (09) ᵍ | 0.052 | **0.047** | **0.047** | 0.061 |
| CineStill 400D, LED, CMP (14) | 0.053 | 0.036 | **0.033** | 0.049 |
| CineStill 50D, LED, SG (16) | 0.044 | 0.047 | **0.038** | 0.181 |
| CineStill 50D, LED, HR-1 (20) | 0.040 | 0.034 | **0.033** | 0.063 |
| CineStill 50D, LED, CMP (12) | 0.038 | 0.026 | **0.023** | 0.052 |
| CineStill 800T, GE tungsten, SG (07) | 0.070 | 0.064 | **0.062** | 0.069 |
| CineStill 800T, GE tungsten, HR-1 (16) | 0.094 | 0.097 | **0.087** | 0.074 |
| CineStill 800T, GE tungsten, CMP (12) | 0.075 | 0.065 | **0.064** | 0.076 |
| CineStill 800T, LED, CMP (26) | 0.036 | 0.025 | **0.024** | 0.068 |
| Ektachrome E100 (slide), LED, SG (255) ᵉ | 0.080 | 0.072 | **0.070** | 0.187 |
| **Mean, 17 negative frames** | 0.046 | 0.039 | **0.037** | 0.072 |

Every upsampler goes through the same scan model, so the comparison between tables is fair; the film-model column
(mean 0.072 D over the 17 negatives, 0.04–0.18 D; 0.19 D for the slide) holds the scan model and the film model
together. Athanor 2027 is lowest or tied on all 18 frames (beta 2.1: 17, with the same mean of 0.037 D). The differences
between tables (0.002–0.009 D on average) are far below the film model's own error (0.072 D): this test agrees with the
spectral ranking under D65, but cannot rank the tables on its own.
The negatives entered no fit and no choice of setting. All three charts (SG, HR-1 and, from 2027, CMP DT2) are in
Athanor's training, so the upsampler columns are in-sample for Athanor; the held-out comparison is the spectral metric.
ᵍ In the 2027 rerun this frame's registration to the scan failed (correlation 0.62), which affects only the film-model
column; that column keeps its earlier value. The upsampler columns compare simulations and do not use the scan.
ᵉ A dark roll; 255 is the correctly exposed end of its bracket. Its greys follow the E100 datasheet curve within 0.05 D;
through the camera's wider bands the model's tone scale comes out steeper, hence the larger film-model error.
Script: `src/chain/chain.py`.

**Where the film model's error comes from (basic readings, one frame).** The i1Pro readings of the Gold 200 negative
(section 4) also test the film model directly, with no camera involved. The datasheet model, at the exposure that fits
the greys, matches the measured spectral density within 0.077 D rms over 420–700 nm (0.067 D in shape alone). The
greys agree closely. On saturated colours the model is more saturated than the film: its dye peaks are higher and its
minima fall to zero where the real film keeps 0.1–0.2 D. That is the film model's error in the table above; it affects
all three upsamplers alike. The readings were hand-held, and a misaligned reading loses light or mixes in neighbouring
patches. Readings that were clearly off (one row, two greys) were repeated, and the set as a whole agrees with the
camera scan, which samples each patch's centre, to 0.015 D. Mixed-in neighbours would show up there as lost saturation,
so the saturation gap belongs to the film model, not to the readings.

![Gold 200: measured vs datasheet model](figures/gold200_measured_vs_datasheet.png)

Read with the iPad primaries, a Portra 400 negative (SG, 0 EV) checks the film model again without the camera's own bands:
the datasheet model matches the red and green records within 0.042 D and the blue record within 0.096 D (96 inner
patches). The blue, yellow-dye record is the weakest part of the model, as on Gold 200.

![Portra 400 read with iPad primaries vs the datasheet model](figures/portra_ipad_rgb_vs_datasheet.png)

*Each point is one SG patch: density measured through the negative under one iPad primary (x) against the datasheet
model read the same way (y), in D.*

**Robustness of the frame test** (added after external review).

*Cross-validated camera matrix.* In the frame test the simulated footage uses a 3 × 3 camera matrix. It was fitted on
the spectra of the chart being evaluated; it is now also fitted on the other chart (SG ↔ HR-1, same camera, light and
white balance) and applied out of sample. Mean rms density vs the measured-spectra path, well-registered frames:

| Frames (+1 EV, as in the table above) | Matrix | Hanatos 2026 | Arctic 2026 | Athanor 2026 beta 2.1 | Athanor 2027 |
|---|---|---|---|---|---|
| HR-1: Portra 400, Gold 200, CineStill 50D (LED), CineStill 800T (tungsten), 4 frames | in-sample | 0.052 | 0.049 | 0.044 | 0.046 |
| | other chart | 0.055 | 0.056 | 0.047 | 0.049 |
| SG: Portra 400, Gold 200 (LED, 2 daylight), CineStill 400D, 50D, 800T, UltraMax 400, 8 frames | in-sample | 0.041 | 0.034 | 0.033 | 0.032 |
| | other chart | 0.043 | 0.036 | 0.035 | 0.035 |

Rerun on 2026-12-17 with the corrected reading of Hanatos 2026 and with Athanor 2027, on the SG and HR-1 negatives of
the frame table (the CineStill 400D HR-1 frame, whose registration failed, is left out; results in
`data/results/crossval_2026-12-17.txt`). The first run (2026-11-30, a different choice of frames, beta 2.1) led to the same conclusion.

An out-of-sample matrix raises the errors by 0.003 D on average and by up to 0.016 D on one frame. The order of the
tables is kept, but the two Athanor tables stay within 0.002 D of each other and the gap to Arctic on the SG frames is
0.001–0.002 D. The frame test therefore does not separate the tables reliably; the spectral metric, which involves no
camera, matrix or chromatic adaptation, is the primary comparison.

*Scope of the frame test.* The chromatic adaptation (CAT16) in the frame test models a white-balanced camera workflow,
not physical relighting of the scene; the spectral metric relights physically. Camera RGB density is a three-channel
reading and does not characterise the dye spectra completely; the A7 IV sensitivities have so far been checked on one
negative only (section 4).

### 5.1 Atlas

**Roughness** near neutral: Athanor 2027 2.9, Hanatos 2026 3.1, Athanor 2026 beta 2.1 6.1 (beta 1 6.3), Arctic 2026
10.2 milli-stops. The whole-table solve removes the fine ripples the betas' per-cell solutions left.

![Roughness](figures/roughness.png)

**Smoothness beyond neutral** ([src/smoothness.py](src/smoothness.py)). The roughness above looks at one film near
white, on the table's own cells. This measure covers the whole usable gamut and does not depend on a table's grid:
colours on a uniform xy lattice (step 0.005) go through the cubic lookup spektrafilm uses and expose five films under
D65. *Ripple* is what remains of the log exposure after its local smooth trend (a quadratic fit over 0.04 × 0.04 xy) is
removed: the fine wiggles that band or mottle a gradient. *Curvature* is the largest second difference in four
directions (kinks). *Spectral jaggedness* is the mean absolute second difference of the natural-log spectra along
wavelength, 420–700 nm.

| Ripple p95 (milli-stops) / curvature p95 (milli-stops per (0.01 xy)²) | Hanatos 2026 | Arctic 2026 | Athanor 2026 beta 2.1 | Athanor 2027 |
|---|---|---|---|---|
| Near neutral (within 0.06 xy of white) | **0.9** / 24 | 13.4 / 65 | 7.6 / 39 | 3.2 / **20** |
| sRGB triangle | 6.1 / 113 | 5.9 / 64 | 5.4 / **60** | **4.1** / 62 |
| P3 triangle | 6.6 / 130 | 7.4 / 116 | 5.8 / 98 | **4.1** / **68** |
| BT.2020, to 90 % saturation | 6.3 / 130 | 7.4 / 179 | 6.0 / 119 | **3.8** / **67** |
| Spectral jaggedness, sRGB / BT.2020 to 90 % (× 1000) | **6** / **10** | 26 / 155 | 15 / 21 | 13 / 22 |

![Smoothness](figures/smoothness.png)

Athanor 2027 has the least ripple over the sRGB, P3 and BT.2020 regions and stays even out to 90 % saturation, where
Arctic and beta 2.1 roughen. Very close to white Hanatos 2026 is the smoothest by this measure (0.9 against 3.2
milli-stops), although Athanor 2027 bends least there; Hanatos' spectra are also the smoothest along wavelength. In the maps, Arctic and beta 2.1 show a crease beside the white
point, Hanatos a rough red corner, and Athanor 2027 a streak along the red–yellow edge of sRGB: the kinks the atlas
reports below.

Diagnostic sheets in the layout of the sheets Arctic's author posted in the pixls.us thread "spektrafilm tech
discussions", for Kodak Portra 400 under a D55 relight, as in that reference. Our own implementation:
[src/atlas.py](src/atlas.py). Click a sheet to open it.

| Athanor 2027 | Arctic 2026 beta 04 | Hanatos 2026 |
|---|---|---|
| [![film_portra400_D55__athanor2027.jpg](docs/atlas/2027/thumbs/film_portra400_D55__athanor2027.jpg)](docs/atlas/2027/film_portra400_D55__athanor2027.jpg) | [![film_portra400_D55__arctic2026beta04.jpg](docs/atlas/2027/thumbs/film_portra400_D55__arctic2026beta04.jpg)](docs/atlas/2027/film_portra400_D55__arctic2026beta04.jpg) | [![film_portra400_D55__hanatos2026.jpg](docs/atlas/2027/thumbs/film_portra400_D55__hanatos2026.jpg)](docs/atlas/2027/film_portra400_D55__hanatos2026.jpg) |

<details><summary>Show the atlas metrics, how to read the sheets, and all sheets</summary>

| Metric (lower = smoother) | Athanor 2027 | Athanor 2026 beta 2.1 | Athanor 2026 beta 2 | Athanor 2026 beta 1 | Arctic 2026 beta 04 | Hanatos 2026 |
|---|---|---|---|---|---|---|
| Film stretch, inner p99 (stops per 0.01 xy) | 0.53 | 0.55 | 0.55 | 0.55 | 0.46 | 0.76 |
| LUT stretch, inner p99 (stops per 0.01 xy) | 0.22 | 0.20 | 0.20 | 0.20 | 0.19 | 0.41 |
| Kinks, inner p99 (stops per (0.01 xy)²) | 0.054 | 0.042 | 0.042 | 0.048 | 0.083 | 0.241 |
| Spectral twin, inner p99 (relative change per 0.01 xy) | 0.23 | 0.23 | 0.23 | 0.21 | 0.32 | 0.45 |
| Path LUT peak, skin → vegetation (stops per 0.01 xy) | 0.094 | 0.125 | 0.125 | 0.122 | 0.129 | 0.098 |
| Cells with a zero band (R = 0) | 1.2 % | 9 % | 8 % | 10 % | 50 % | 2.3 % |

**How to read the sheets.** Each map is drawn over the table's own chromaticity square. A film layer's exposure is split
into a *colour part* (what any spectrum of that colour gives) and a *LUT part* (what this table's choice of spectrum adds).
*Stretch* is how fast log₂ exposure changes across colours; *kinks* are sudden changes of that rate; *R = 0* marks
wavelengths where a spectrum is zero (below 10⁻⁶ of the cell's peak). "Inner" values are taken inside the sRGB triangle.

Arctic is smoother in film stretch; Athanor has fewer kinks than Arctic or Hanatos and, in 2027, the fewest zero
bands. Arctic's 50 % counts its cells outside the region it is designed for (34 % of its cells are empty). Athanor 2027's kink value (0.054) is above beta 2.1's (0.042) although its sheets show no ripples: what is
left sits in the saturated corners of the sRGB triangle and does not change with more smoothing (0.053 at β = 1,500).
The path from skin to vegetation is the smoothest of the tables (0.094; Hanatos 0.098). The rim is beta 2.1's: steep along a ray to the
locus (ray max 2.23, Portra 400 D55) but smooth across hues.

All sheets, one folder per version (six film and light combinations and a characterisation sheet per table; the
Hanatos and Arctic sheets are the same in every folder): [docs/atlas/2027/](docs/atlas/2027/) · [docs/atlas/beta2_1/](docs/atlas/beta2_1/) · [docs/atlas/beta2/](docs/atlas/beta2/) · [docs/atlas/beta1/](docs/atlas/beta1/).

</details>

### 5.2 What was tried and not kept

<details><summary>Show the rejected variants</summary>

Each candidate was built in full and scored on everything above; the numbers are in [CHANGELOG.md](CHANGELOG.md).

**For Athanor 2027:**

- **Film weighting alone.** Fitting film-layer exposures directly with the betas' data and solver gained nothing: the
  gap to Arctic on Munsell and natural objects was a matter of data and of the fit, not of the objective.
- **Equal weights for all sets.** Passed the synthetic checks but yellowed real foliage by about 5°: the dense chart and
  pigment sets outvote the leaves. Hence the natural-set and leaf weights.
- **Morimoto weighted 10.** Held foliage, but failed Munsell under two lights; weighting only the real leaves does both.
- **Print and photographic charts** (FOGRA51 characterisation data, the author's IT8.7): not used. IT8.7 raised the
  cross-validated SG error (0.122 → 0.142); builds without FOGRA scored the same as with it.
- **More smoothing** (β = 1,500): roughness 1.7 milli-stops, but orchard grass 1.7° yellower.
- **Smoothing that adapts to data density:** smoother near neutral (down to 1.1 milli-stops in a test build), at a small
  cost on Munsell and natural objects (0.104 → 0.107, 0.241 → 0.246 stops). Not needed to reach Hanatos' roughness.
- **Enforcing colour with a dual variable** (consensus ADMM): diverged in the saturated cells; a plain pull is stable.

**For beta 2:**

- **Pooling the dense natural sets too (Morimoto, ISSA).** Smoothest near neutral (4.3–4.6 milli-stops), but pooling Morimoto
  averages individual leaf spectra away and yellowed real foliage by about 5° on both films; pooling ISSA worsened
  held-out skin (0.021 → 0.024–0.031 stops).
- **A wider neighbour weight** (twice the kernel width): rougher, not smoother.
- **A ColorChecker Classic pass** (the author's idea: the Classic inside the SG is the most trusted reference, so pin the
  finished table to its 24 patches by a smooth radial-basis correction of the log spectra). An exact pass imprinted the
  Classic's pigments: skin worsened up to 0.042 stops, because the Classic "skin" patches are pigments, not skin. Without
  the two skin patches and as a soft fit it passed the synthetic checks and widened green–yellow separation, but it
  yellowed real foliage by about 10° (the Classic "foliage" patch is a pigment that does not behave like a leaf on film).
  Code kept as [src/anchor.py](src/anchor.py).

</details>

### 5.3 Image samples

<details><summary>Show the image samples (24, three upsamplers side by side)</summary>

Left to right: Hanatos 2026, Arctic 2026, Athanor 2027. Against beta 2.1, foliage keeps its hue (within 0.7°, CIELAB, in
the renders), skin is 0.1–1.5° warmer and skies and blues are 1–2° closer to Arctic's.

<details><summary>Show the render settings</summary>

All renders use Kodak UltraMax 400 (the author's datasheet
build, `data/media/kodak_ultra_max_400_datasheet.json`; on one chart frame it matched the author's UltraMax negative
slightly more closely than the UltraMax profile bundled with spektrafilm, 0.074 against 0.079 D, and renders greens more evenly than Portra 400) printed on Kodak Portra
Endura, spektrafilm via the project's helper (49³ table), input gamut compression on at strength 3 unless noted,
identical settings for the three upsamplers, and sRGB output (JPEG quality 92, full chroma resolution, sRGB profile
embedded). Video frames are S-Log3 / S-Gamut3.Cine (auto-exposed to
18 % grey, then a per-frame offset) or DaVinci Wide Gamut / Intermediate as noted (−1.5 EV, as are the raw stills), with no
white balance. Every frame and its settings: `src/render_samples_all.sh`. Frames © Paulo Cunha Martins - Alchemy Color, CC BY-SA 4.0, except the portraits below.

</details>

An interactive three-way slider with zoom: [the comparator](https://alchemy-color.github.io/athanor/compare.html).

**Greens and sky.** A test of green separation.
![Greens and sky](figures/samples/various_greens_sky.jpg)

<details><summary>Show 23 more samples (orchard, quince, sky, reds, fruit, eight portraits, synthetic chart)</summary>

**Orchard, overcast.** Median grass hue (CIELAB, same pixels in each render): Hanatos 2026 125°, Arctic 2026 119°,
Athanor 2027 127° ([src/sample_stats.py](src/sample_stats.py)).
![Orchard](figures/samples/orchard.jpg)

**Quince leaves.** Glossy leaves with turquoise highlights.
![Quince](figures/samples/quince.jpg)

**Goat, grass and hand.**
![Goat, grass and hand](figures/samples/goat_green_hand.jpg)

**Sky, greens, dark neutral.**
![Sky, greens, dark neutral](figures/samples/sky_greens_dark_neutral.jpg)

**Bicycle, sky, green.**
![Bicycle](figures/samples/bicycle_sky_green.jpg)

**Deep blue sky, pastel yellow** (DaVinci Wide Gamut / Intermediate).
![Deep blue sky](figures/samples/deep_blue_sky_pastel_yellow.jpg)

**Red jacket** (DaVinci Wide Gamut / Intermediate). Median coat hue (CIELAB, same pixels in each render): Hanatos 2026 21°
(toward magenta), Arctic 2026 30°, Athanor 2027 30°.
![Red jacket](figures/samples/red_jacket.jpg)

**Fruits and vegetables** (DaVinci Wide Gamut / Intermediate).
![Fruits and vegetables](figures/samples/fruits_vegetables.jpg)

**Phacelia flowers; poppy and brick wall; raspberries; goat and foliage; hand on blue cloth; sky.**
![Phacelia](figures/samples/phacelia.jpg)
![Poppy](figures/samples/poppy.jpg)
![Raspberries](figures/samples/raspberries.jpg)
![Goat](figures/samples/goat.jpg)
![Hand on blue cloth](figures/samples/hand_blue_cloth.jpg)
![Sky](figures/samples/sky.jpg)

**Portraits** (2:3 crops of raw stills, DaVinci Wide Gamut / Intermediate). These eight photographs are from the
[Signature Edits free RAW library](https://www.signatureedits.com/free-raw-photos/), by its contributing photographers;
they are not the author's work and are not covered by this repository's licence. Credit: Signature Edits and the
photographers.

| | |
|---|---|
| ![Portrait 1](figures/samples/portrait_1.jpg) | ![Portrait 2](figures/samples/portrait_2.jpg) |
| ![Portrait 3](figures/samples/portrait_3.jpg) | ![Portrait 4](figures/samples/portrait_4.jpg) |
| ![Portrait 5](figures/samples/portrait_5.jpg) | ![Portrait 6](figures/samples/portrait_6.jpg) |
| ![Portrait 7](figures/samples/portrait_7.jpg) | ![Portrait 8](figures/samples/portrait_8.jpg) |

**Synthetic chart** (DaVinci Wide Gamut / Intermediate; hue × saturation × lightness), with spektrafilm's default input
gamut compression (strength 1), the setting Arctic is designed for. In the most saturated green band Athanor 2027 is
yellower than the other two.
![Synthetic](figures/samples/synthetic.jpg)

</details>

These samples illustrate the measured differences; they are not a perceptual study.

</details>

## 6. Limitations

- **Hanatos 2026 is this project's build, not a release.** It was made with vkdt's 2026 tool and spektrafilm's table
  code and is read as a D65 reflectance table, which is how its spectra reproduce their colours (section 1); its author
  may apply the method differently. spektrafilm applies its Hanatos 2025 table with a D55 white and a per-film
  adaptation, which the spectral metric does not use. Until 2026-12-17 the 2026 table was misread here (see the
  correction at the top).
- **Arctic's training data is not documented here.** Its scores may include sets it was trained on.
- **Some of Athanor's numbers are in-sample.** The SG, HR-1 and CMP film frames use charts in Athanor's training data,
  and near-duplicates of a few SG colours (two CMP DT2 patches, four Passport patches) stay in training during the SG
  cross-validation.
  Held-out figures are given where they could be computed.
- **The test sets are small.** The film-frame test has one frame per film, light and chart (18). The UEF natural set has
  219 spectra, so its interval is wide (±0.02 stops).
- **The film model limits the film-frame test.** With measured spectra the chain still misses real negatives by about
  0.07 D, more than the differences between upsamplers. That is a film-profile matter, not an upsampler one.
- **The chart readings added in 2027 end flat beyond 730 nm** (CMP DT2, custom chart, Passport, Video; the Mogao set
  from about 715 nm): their tails were not completed as in step 2. No step at 730 nm returns in the table (0.0 % of cells
  inside 90 % saturation by a stricter test than step 2's, as in beta 2.1; beta 1: 22 % by that test), but the tail there is a little flatter.
- **Beyond 730 nm the tails are predicted, not measured.** Their error on held-out spectra is about 0.04 in reflectance
  for charts; infrared-sensitive films would need measurements to 900 nm or more.
- **Skin and SG colours are slightly less exact than in beta 2.1** (held-out skin 0.023 against 0.021 stops; SG
  cross-validated 0.122 against 0.113), the price of the smoother table.
- **Kinks remain in the saturated corners** of the sRGB triangle (0.054), and the synthetic yellow → green span is
  narrower than the betas' (37° against 41°), although real foliage did not move (section 4).
- **One of the film term's 24 representative films is a profile of Velvia 50,** a film the benchmark also uses (another
  profile of it). A build whose film term excludes the benchmark profiles present in the bank by name (three of the five; the two
  Vision3 profiles remain as their identical CineStill entries) scores the same within 0.001 stops on every
  set and light, and also passes the release criterion (`hold.py … xb=1`).
- **The eye check was the author's alone:** the candidate was approved on real frames (foliage and skin) by one viewer.
- **The UEF sets are excluded for licence reasons** and serve as tests only. The UEF natural set covers 400–700 nm (the
  rest is extended flat here) and its 400–410 nm readings look faulty; with the exposures integrated over 420–700 nm only,
  Athanor 2027 scores 0.081 against Arctic's 0.108 and Hanatos's 0.113 (beta 2.1: 0.089), where the full-range figures
  read 0.237 against 0.223 and 0.283, so that row should be read with care.
- **The layer balance of the datasheet Portra 400 profile is uncertain.** The film-model error against the scans depends
  on the light the three layers are assumed to be balanced for (figure below, from the beta 1 evaluation): the tungsten
  frames fit best near 4,000–4,500 K and the LED frames near 5,500 K, and the two curves cross at about 5,400 K. This is
  part of the film model's error, and all upsamplers share it.

![Portra 400: film-model error against the scans, by assumed layer balance](figures/portra_balance.png)

*Rms density error of the simulated Portra 400 negative against the scan (measured-spectra path), for the tungsten and
the LED chart frames, as a function of the colour temperature the film's layers are assumed to be balanced for.*

## 7. Future work

- More natural-object spectra under licences compatible with share-alike use, or a licence for the UEF sets.
- Natural-object and foliage spectra measured beyond 730 nm.
- A film model close enough to real negatives that film frames can choose between tables, checked with dependable
  spectral readings of negatives (spectrophotometer on a fixed rig, or narrow-band backlights read by the camera).
- Spectra of saturated flowers (purple, blue, magenta) and more foliage, where the table still extrapolates.
- A self-contained configuration for the scripts.

## 8. Reproduction

<details><summary>Show how to rebuild and evaluate</summary>

- `src/build_athanor2027.sh`: **Athanor 2027**. Prepares the training sets as beta 2.1 did (`src/athanor2027/data27.py`),
  then `src/athanor2027/build.py athanor2027 ../../tables mu=10 beta=550 w_aces=6 w_cie=6 w_morimoto=6 w_issa_train=3
  w_nist=3 leafw=1.5` (whole-table solve, rim, colour fix). On the author's machine it reproduces the published table bit for bit (this depends on the numpy, SciPy and BLAS
  versions).
  `src/athanor2027/hold.py <tag> <same keys>`: the held-out scores and the release criterion; `ev.py <table>`: scores of
  any table; `fol.py <table>`: the foliage check. Extra training spectra: `data/charts/athanor2027_own_charts.tsv`,
  `data/public/athanor2027_public_extra.tsv`; film functionals: `data/athanor2027/film_functionals.npz`
  (rebuilt from installed profiles by `bank.py`).
- `src/build_beta2_1.sh`: beta 2.1 = the beta 2 build below, then the rim (`src/rim3.py`, from 0.9, fade 0.08) and the
  colour fix (`src/expfix.py`). `src/sweep.py <table>`: the wavelength-sweep check. `src/expfix.py`: the non-clipping colour fix.
- `src/build_beta2.sh`: the whole beta 2 build (environment `PY`, `SPEKTRA_LUTS`, `SPEKTRA_WORK`, `SPEKTRA_PROJECT`):
  per-cell solution (`src/build_alchemy2026_a8.py --public --clean --issa 2000 --tails`, HR-1 pooled with `A8_POOL=4`),
  smoothing (`src/smooth_all_a7.py`), the purple step (`src/blend_purple.py`), the rim (`src/rim.py`) and the colour fix
  (`src/fixcolour.py`). `src/build_var.sh <tag>` builds test variants (`A8_POOL`, `A8_POOL_NAT`, `A8_POOL_ISSA`, `A8_BW`).
- `src/bench_final.py`, `src/heldout_clean.py` (beta 2: `A8_POOL=4 HELDOUT_EXTRA=--tails`): the spectral evaluation.
  `src/chain/`: the film-frame evaluation. `src/roughness.py`, `src/purple_lin.py`, `src/gate.py`: roughness and
  character checks. `src/atlas_all.sh <table> <folder>`: the atlas.
- `src/render_samples_all.sh` (calls `src/render_photos.py`, UltraMax 400 datasheet build on Portra Endura): the image samples and comparator frames.
- `src/README.md`: what every script is for (build, evaluate, figures, data readers, history).
- `src/fetch_public_data.py`: fetches ISSA and Morimoto. NIST and UEF are fetched by hand (links in CREDITS.md).

The tables are `tables/athanor2027_reflectance_xy_tc.{npy,toml}` (current, identifier `athanor2027`), and
`tables/athanor2026beta2_1_reflectance_xy_tc.{npy,toml}`, `tables/athanor2026beta2_reflectance_xy_tc.{npy,toml}` and `tables/athanor2026beta1_reflectance_xy_tc.{npy,toml}` (previous). Copy both files of a table into spektrafilm's
`data/luts/spectral_upsampling/`.

</details>

## 9. References

<details><summary>Show the references</summary>

- A. Volpato, spektrafilm. https://github.com/andreavolpato/spektrafilm
- J. Hanika, vkdt (Hanatos spectral upsampling). https://github.com/hanatos/vkdt
- W. Jakob, J. Hanika, A Low-Dimensional Function Space for Efficient Spectral Upsampling, Computer Graphics Forum 38(2), 2019 (the sigmoid-polynomial model of beta 2's rim)
- Y. Lu, S. Wuerger et al., The International Skin Spectra Archive (ISSA), Scientific Data 12 (2025), doi:10.1038/s41597-025-04857-5
- T. Morimoto, C. Zhang, K. Fukuda, K. Uchikawa, Optics Express, doi:10.1364/OE.441063; dataset "Spectral dataset of daylights and surface properties of natural objects measured in Japan", v1.2, doi:10.5281/zenodo.5217752
- R. Z. Fadillah, Munsell soil color chart: a spectral reflectance dataset, 2023, doi:10.5281/zenodo.8346858 (CC BY 4.0)
- Z. Liu, dataset of "An Integrate method for Color Correction based on Color Constancy for Early Mural Images in Mogao Grottoes", 2022, doi:10.5281/zenodo.7013793 (CC BY 4.0)
- NIST, Reference Data Set of Human Skin Reflectance. https://catalog.data.gov/dataset/reference-data-set-of-human-skin-reflectance
- Computational Spectral Imaging Research Group, University of Eastern Finland, spectral databases. https://sites.uef.fi/spectral/databases-software/
- CIE 224:2017, CIE 2017 Colour Fidelity Index for accurate scientific use.
- Academy of Motion Picture Arts and Sciences, RAW to ACES. https://github.com/AcademySoftwareFoundation/rawtoaces
- Wētā Digital, PhysLight. https://github.com/wetadigital/physlight
- Signature Edits, Free RAW Photos library. https://www.signatureedits.com/free-raw-photos/ (portrait samples only)
- Y. Cai et al., MST++: Multi-stage Spectral-wise Transformer for Efficient Spectral Reconstruction, CVPRW 2022 (reviewed, not used).
- A. Karge, Open Film Tools: Camera Characterization for Cinematographers, HdM Stuttgart (reviewed, not used).

</details>

## Credits and licence

Sources, authors and licences: [CREDITS.md](CREDITS.md). Third-party notices: [NOTICE.md](NOTICE.md).

The licence follows spektrafilm's: code under the GNU GPL v3 or later ([LICENSE](LICENSE)); the table, the author's
measurements and the figures under CC BY-SA 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)), except the portrait samples
(Signature Edits free RAW library, its own terms). Use is free, credit is required, and adaptations stay open. Credit:
**Paulo Cunha Martins - Alchemy Color**, with spektrafilm by Andrea Volpato.

To cite Athanor 2027, use [CITATION.cff](CITATION.cff) (GitHub: **Cite this repository**).

If Athanor is useful to you, you can support the work:

<a href="https://www.buymeacoffee.com/alchemycolor"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=&slug=alchemycolor&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a coffee" height="40"></a>

<details><summary>Show the licence notice and trademarks</summary>

Copyright (C) 2024–2026 Paulo Cunha Martins - Alchemy Color. This program is free software: you can redistribute it and/or
modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version
3 of the License, or (at your option) any later version. It is distributed WITHOUT ANY WARRANTY; see [LICENSE](LICENSE).

Athanor is an independent project. It is not affiliated with or endorsed by spektrafilm or Andrea Volpato, nor by any
manufacturer named here. Kodak, Portra, UltraMax, Vision3, Fujifilm, Velvia, CineStill, X-Rite, ColorChecker, Sony and
other product names are trademarks of their respective owners and are used only to identify the products measured or
simulated.

</details>
