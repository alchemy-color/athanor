"""Fast foliage proxy: green pixels of real frames (S-Log3 tifs) -> each table -> UltraMax 400 (datasheet) and Portra 400 layer exposures (D65),
film hue as gate.py (a = r - g, b = (r + g)/2 - b, white-normalised); prints the median film hue per frame. usage: fol.py <table .npy or id> ..."""
import _env
import os, sys, numpy as np, colour, tifffile, ev
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.profiles.io import load_profile
C = os.environ["A27"] + "/fol_px.npz"
FR = {"orchard": "hanatos and arctic greens turn to yellow.tif", "goat": "Goat.tif", "phacelia": "greens and flowers.tif", "quince": "Quince.tif", "raspb": "Deep red and green.tif"}
if not os.path.exists(C):
    out = {}
    for k, f in FR.items():
        a = tifffile.imread(os.environ["SPEKTRA_PROJECT"] + "/samples/" + f)[..., :3]; img = a.astype(float) / np.iinfo(a.dtype).max; img = img[::8, ::8].reshape(-1, 3)
        lin = np.clip(colour.RGB_to_RGB(colour.models.log_decoding_SLog3(img), "S-Gamut3.Cine", "ITU-R BT.2020"), 1e-6, None)
        X = colour.RGB_to_XYZ(lin, "ITU-R BT.2020"); L = colour.XYZ_to_Lab(X / np.percentile(X[:, 1], 99)); h = np.degrees(np.arctan2(L[:, 2], L[:, 1])) % 360; c = np.hypot(L[:, 1], L[:, 2])
        m = (h > 95) & (h < 170) & (c > 10); out[k] = lin[m][:: max(1, m.sum() // 20000)]
    np.savez(C, **out)
PX = np.load(C); SFs = {n: 10 ** np.nan_to_num(np.asarray(load_profile(p).data.log_sensitivity, float), nan=-10) for n, p in (("um", "kodak_ultra_max_400_datasheet"), ("p4", "kodak_portra_400_datasheet"))}
def hue(T, rgb, Sf):
    rgb = np.vstack([rgb, [[1, 1, 1]]]); tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65"); R = apply_lut_cubic_2d(T, tc)[0] * b[0][:, None]
    E = np.log2(np.maximum((R * ev.D65) @ Sf, 1e-12)); E = E[:-1] - E[-1]; a, bb = E[:, 0] - E[:, 1], (E[:, 0] + E[:, 1]) / 2 - E[:, 2]; return np.degrees(np.arctan2(bb, a)), np.hypot(a, bb)
def report(T, name):
    s = f"{name:22s}"
    for k in PX.files:
        h, c = hue(T, PX[k], SFs["um"]); h2, _ = hue(T, PX[k], SFs["p4"]); s += f" {k} {np.median(h):6.2f}/{np.median(h2):6.2f} c {np.median(c):.3f} |"
    print(s, flush=True)
if __name__ == "__main__":
    for t in sys.argv[1:]: report(ev.load(t), os.path.basename(t)[:22])
