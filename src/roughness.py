"""Table roughness: Portra 400 (datasheet) layer exposure of every cell (D65, log2), second difference along both tc axes,
in milli-stops; p95 over cells within 0.06 xy of the D65 white and over the whole table. usage: roughness.py <id> [...]"""
import sys, os, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.profiles.io import load_profile
pp = load_profile("kodak_portra_400_datasheet"); Sf = 10 ** np.nan_to_num(np.asarray(pp.data.log_sensitivity, float), nan=-10)
E = colour.SDS_ILLUMINANTS["D65"].copy().align(colour.SpectralShape(380, 780, 5)).values
V = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
for tid in sys.argv[1:]:
    p = V + f"{tid}_reflectance_xy_tc.npy"; p = p if os.path.exists(p) else V + f"{tid}_xy_tc.npy"; p = p if os.path.exists(p) else (os.environ.get("SPEKTRA_WORK", ".") + f"/upsampler/{tid}_reflectance_xy_tc.npy")
    T = np.load(p).astype(float); n = T.shape[0]; g = np.linspace(0, 1, n)
    tc = np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2); xy = su._quad2tri(tc).reshape(n, n, 2)
    ok = (xy[..., 0] + xy[..., 1] <= 1) & (T.max(-1) > 0)
    e = np.log2(np.maximum(np.einsum("ijl,lk->ijk", T * E, Sf), 1e-12))
    d = [np.abs(e[2:] - 2 * e[1:-1] + e[:-2])[:, 1:-1], np.abs(e[:, 2:] - 2 * e[:, 1:-1] + e[:, :-2])[1:-1]]
    m = ok[2:, 1:-1] & ok[:-2, 1:-1] & ok[1:-1, 1:-1] & ok[1:-1, 2:] & ok[1:-1, :-2]
    near = m & (np.hypot(xy[1:-1, 1:-1, 0] - 0.3127, xy[1:-1, 1:-1, 1] - 0.3290) < 0.06)
    D = np.maximum(d[0], d[1]).max(-1) * 1000
    print(f"{tid:26s} near neutral p95 {np.percentile(D[near], 95):6.1f} mstop   whole table p95 {np.percentile(D[m], 95):6.1f}   cells {near.sum()}/{m.sum()}")
