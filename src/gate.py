"""Character gates for smoothness variants (user 2026-11-30): what beta 1 does well must survive.
Inputs are sRGB colours (display-encoded, linearised) -> each table as spektrafilm uses it -> Portra 400 (datasheet) layer
exposures under D65, white-normalised, log2. Film colour plane: a = r - g, b = (r + g)/2 - b (stops); hue = atan2(b, a).
  sky   : mean film chroma of 5 sky blues (beta 1 sits between Arctic and Hanatos; keep it there)
  gy    : film hue span (deg) from sRGB yellow (60) to green (120), S 0.85 V 0.8; min step between 10-deg inputs
  red   : mean film hue of crimson / rose reds (hues 340-350, S 0.8-1); lower = toward magenta (Hanatos: -7 deg at 340)
usage: gate.py <table id> [...]   (ids as in SPEKTRA_LUTS; hanatos2026vkdt_irradiance read with D55 like bench_final)"""
import os, sys, colorsys, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.profiles.io import load_profile
from spektrafilm.model.illuminants import standard_illuminant
LU = os.environ.get("SPEKTRA_LUTS", "luts"); sh = colour.SpectralShape(380, 780, 5)
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; D55 = np.asarray(standard_illuminant("D55")[:], float)
SF = 10 ** np.nan_to_num(np.asarray(load_profile("kodak_portra_400_datasheet").data.log_sensitivity, float), nan=-10)
lin = lambda c: colour.cctf_decoding(np.asarray(c, float), "sRGB")
def to2020(rgb): return colour.RGB_to_RGB(rgb, colour.RGB_COLOURSPACES["sRGB"], colour.RGB_COLOURSPACES["ITU-R BT.2020"])
def film(tid, srgb):
    T = np.load(f"{LU}/{tid}_reflectance_xy_tc.npy" if os.path.exists(f"{LU}/{tid}_reflectance_xy_tc.npy") else f"{LU}/{tid}_xy_tc.npy").astype(float)
    rgb = to2020(np.vstack([lin(srgb), [[1, 1, 1]]]))
    if tid.startswith("hanatos"): tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D55"); R = apply_lut_cubic_2d(T, tc)[0] * b[0][:, None] / D55
    else: tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65"); R = apply_lut_cubic_2d(T, tc)[0] * b[0][:, None]
    E = np.log2(np.maximum((R * D65) @ SF, 1e-12)); E = E[:-1] - E[-1]
    a, bb = E[:, 0] - E[:, 1], (E[:, 0] + E[:, 1]) / 2 - E[:, 2]; return np.hypot(a, bb), np.degrees(np.arctan2(bb, a))
SKY = [(0.53, 0.70, 0.92), (0.40, 0.60, 0.90), (0.62, 0.76, 0.93), (0.30, 0.52, 0.85), (0.47, 0.66, 0.86)]
GY = [colorsys.hsv_to_rgb(h / 360, 0.85, 0.8) for h in range(60, 121, 10)]
RED = [colorsys.hsv_to_rgb(h / 360, s, 0.8) for h in (340, 350) for s in (0.8, 0.9, 1.0)]
for tid in sys.argv[1:]:
    sc, _ = film(tid, SKY); _, gh = film(tid, GY); gh = np.unwrap(np.radians(gh)); gh = np.degrees(gh); _, rh = film(tid, RED)
    st = np.abs(np.diff(gh))
    print(f"{tid:28s} sky chroma {sc.mean():.3f} | yellow->green film hue span {abs(gh[-1] - gh[0]):5.1f} deg, min step {st.min():4.1f} | red hue {rh.mean():6.1f} deg")
