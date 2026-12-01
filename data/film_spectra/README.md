# Spectral readings of film negatives (author's measurements, CC BY-SA 4.0)

- `gold200_323_i1pro_transmission_{a,b}.cgats.txt`: i1Pro 3 emission readings (10 nm, 380–730 nm) of light through Kodak
  Gold 200 frame Studio Session-323 (ColorChecker SG, daylight, 0 EV), hand-held on the projected image. File b
  (2026-11-30 22h18): No_film, Clear_film_base, A3–A26 = the 24 ColorChecker Classic patches row by row; A25 / A26 are
  misread, neutral 3.5 and black are taken from file a (A24 / A25) shifted onto b's base. Basic readings (README section 4).
- `ipad_pro_12in_primaries_2026-12-01.cgats.txt`: the iPad Pro 12.9" screen shown white, red, green, blue (i1Pro 3).
- `portra400_07_ipad_rgb_densities.npz`: Kodak Portra 400 frame 07 (SG, D50 LED, 0 EV) read with the iPad as backlight:
  per SG patch (`ids`), density = -log10(film / no film) per camera channel under `white`, `red`, `green`, `blue`.
