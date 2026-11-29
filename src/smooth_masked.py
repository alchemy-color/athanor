"""Constrained smoothing with a per-cell pull (2026-11-29, the purple-region patchwork in a9 / a10): cells where the solver
failed (= alpha 3's fallback spectrum, inside the spectral locus) get lam 0, so they are rebuilt from their neighbours
(each keeps its exact colour); every other cell keeps its pull lam. Otherwise as smooth_all_a7.py.
usage: smooth_masked.py <raw table path (no suffix)> <lam> <iterations> <out id>"""
import numpy as np, colour, sys, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from opt_einsum import contract
from matplotlib.path import Path
U = os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/"; V = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
src, lam, its, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
T0 = np.load(src + "_reflectance_xy_tc.npy").astype(float); T = T0.copy(); N = T.shape[0]; A3 = np.load(U + "alchemy2026a3_reflectance_xy_tc.npy").astype(float)
sh = colour.SpectralShape(380, 780, 5); cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; A = ((D65[:, None] * cm) / (D65 @ cm)[1]).T
g = np.linspace(0, 1, N); xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(N, N, 2)
inside = Path(cm[:, :2] / cm.sum(1, keepdims=True)).contains_points(xy.reshape(-1, 2)).reshape(N, N)
failed = inside & np.all(np.abs(T0 - A3) < 1e-3, -1); L = np.where(failed, 0.0, lam); print("failed cells inside the locus rebuilt from neighbours:", int(failed.sum()))
import os
if os.environ.get("DENSITY_XY"):   # data-density pull: lam where training spectra are dense (10th neighbour within H0 in xy), down to LAM_MIN where sparse
    from scipy.spatial import cKDTree
    H0, LMIN = float(os.environ.get("H0", "0.01")), float(os.environ.get("LAM_MIN", "0.02"))
    d10 = cKDTree(np.load(os.environ["DENSITY_XY"])).query(xy.reshape(-1, 2), k=10)[0][:, -1].reshape(N, N)
    L = np.minimum(L, np.maximum(LMIN, lam * np.clip((H0 / np.maximum(d10, 1e-6)) ** 2, 0, 1))); print("lam: dense cells", int((L >= lam * 0.99).sum()), "sparse (<= 2 LAM_MIN)", int((L <= 2 * LMIN).sum()))
if os.environ.get("PURPLE_LAM"):   # purple / magenta region (inside the locus, y < 0.25, 0.18 < x < 0.55, soft 0.03 border): stronger smoothing
    pl = float(os.environ["PURPLE_LAM"]); wy = np.clip((0.28 - xy[..., 1]) / 0.03, 0, 1) * np.clip((xy[..., 0] - 0.15) / 0.03, 0, 1) * np.clip((0.58 - xy[..., 0]) / 0.03, 0, 1)
    L = L * (1 - wy) + np.minimum(L, pl) * wy; print("purple region cells (weight > 0.5):", int((wy > 0.5).sum()))
L = L[..., None]
AAi = np.linalg.inv(A @ A.T); C0 = contract("ijl,kl->ijk", T0, A)
for it in range(its):
    P = np.pad(T, ((1, 1), (1, 1), (0, 0)), mode="edge")
    s0 = ((P[2:, 1:-1] + P[:-2, 1:-1] + P[1:-1, 2:] + P[1:-1, :-2]) / 4 + L * T0) / (1 + L)
    for _ in range(3): s0 = np.maximum(s0 - contract("ijk,kl->ijl", contract("ijl,kl->ijk", s0, A) - C0, AAi @ A), 0)
    T = s0
err = np.abs(contract("ijl,kl->ijk", T, A) - C0).max(-1) / np.maximum(C0.sum(-1), 1e-9); print(out, "relative colour error p99 / max", f"{np.percentile(err, 99):.1e} / {err.max():.1e}")
np.save(U + f"{out}_reflectance_xy_tc.npy", T.astype(np.float16)); np.save(V + f"{out}_reflectance_xy_tc.npy", T.astype(np.float16))
open(V + f"{out}_reflectance_xy_tc.toml", "w").write(open(V + "alchemy2026a4_reflectance_xy_tc.toml").read().replace("alchemy2026a4", out).replace("(alpha 4)", f"(masked smoothing lam {lam}, failed cells rebuilt)"))
print("installed", out)
