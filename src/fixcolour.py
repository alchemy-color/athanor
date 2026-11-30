"""Project only the in-locus cells whose colour is off (|dxy| > TOL) back onto their exact chromaticity, R >= 0 (min-norm
correction, so exact cells are untouched). usage: fixcolour.py <in.npy> <out.npy> [TOL]"""
import sys, numpy as np, colour
from matplotlib.path import Path
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.gamut_compression import spectral_locus_xy
sh = colour.SpectralShape(380, 780, 5); CMF = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values; D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values
A = ((D65[:, None] * CMF) / (D65 @ CMF)[1]).T; AAi = np.linalg.inv(A @ A.T)
T = np.load(sys.argv[1]).astype(float); tol = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-4; n = T.shape[0]; g = np.linspace(0, 1, n)
xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2); ins = Path(spectral_locus_xy()).contains_points(xy.reshape(-1, 2)).reshape(n, n)
X = T @ A.T; s = X.sum(-1); e = np.linalg.norm(X[..., :2] / np.fmax(s, 1e-12)[..., None] - xy, axis=-1); m = ins & (e > tol) & (s > 0)
R = T[m] / s[m][:, None]; c0 = np.concatenate([xy[m], 1 - xy[m].sum(-1, keepdims=True)], -1)
for _ in range(200): R = np.maximum(R - (R @ A.T - c0) @ AAi @ A, 0)
T[m] = R; X = T @ A.T; e2 = np.linalg.norm(X[..., :2] / np.fmax(X.sum(-1), 1e-12)[..., None] - xy, axis=-1)
print(f"projected {int(m.sum())} cells; in-locus |dxy| mean {e[ins].mean():.1e} -> {e2[ins].mean():.1e}, still > 1e-3: {(e2[ins] > 1e-3).mean() * 100:.1f} %")
np.save(sys.argv[2], T.astype(np.float16))
