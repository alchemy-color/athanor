"""Rim treatment for Athanor 2026 beta 2: near the spectral locus, blend the measured-data table smoothly into a bounded
smooth spectrum, then project every in-locus cell back onto its exact colour.
Smooth spectrum: the sigmoid-polynomial model of Jakob & Hanika 2019 (R(l) = S(c0 + c1 t + c2 t^2), S(x) = 1/2 + x / (2 sqrt(1 + x^2)),
bounded 0-1), written here from the paper; coefficients fitted per cell to the cell's chromaticity (D65) with a slope-roughness
penalty (mean squared dR/dl), by batched Levenberg-Marquardt with continuation outward from white. Blend weight: smoothstep of
the saturation d (fraction of the way from white to the locus) between D0 and D1. No values from other tables are used.
usage: rim.py <in table .npy> <out table .npy> [D0 D1]"""
import sys, numpy as np, colour
from matplotlib.path import Path
from scipy.spatial import cKDTree
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.gamut_compression import _ray_polygon_distance, spectral_locus_xy
WL = np.arange(380, 781, 5.0); t = (WL - 580) / 200
sh = colour.SpectralShape(380, 780, 5); CMF = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; A = ((D65[:, None] * CMF) / (D65 @ CMF)[1]).T   # 3 x 81
W = np.array([0.31271, 0.32902]); RHO = 2e-4

def S(x): return 0.5 + x / (2 * np.sqrt(1 + x * x))
def spec(c): return S(c[:, 0:1] + c[:, 1:2] * t + c[:, 2:3] * t * t)
def resid(c, xy, rho):
    R = spec(c); X = R @ A.T; s = X.sum(1, keepdims=True); e = X[:, :2] / s - xy
    rough = np.sqrt(rho)[:, None] * np.sqrt((np.diff(R, axis=1) ** 2).mean(1, keepdims=True)) * 10
    return np.hstack([e * 100, rough])
def lm(c, xy, rho, it=150):
    mu = np.full(len(c), 1e-2)
    for _ in range(it):
        r0 = resid(c, xy, rho); J = np.stack([(resid(c + np.eye(3)[k] * 1e-4, xy, rho) - r0) / 1e-4 for k in range(3)], -1)   # n x 3res x 3par
        JtJ = np.einsum("nri,nrj->nij", J, J); g = np.einsum("nri,nr->ni", J, r0)
        step = -np.linalg.solve(JtJ + mu[:, None, None] * np.eye(3), g[..., None])[..., 0]
        cn = c + step; better = (resid(cn, xy, rho) ** 2).sum(1) < (r0 ** 2).sum(1)
        c = np.where(better[:, None], cn, c); mu = np.where(better, mu * 0.3, mu * 10)
    R = spec(c); X = R @ A.T; err = np.linalg.norm(X[:, :2] / X.sum(1, keepdims=True) - xy, axis=1)
    return c, err

def main(src, dst, D0=0.7, D1=0.95):
    T = np.load(src).astype(float); n = T.shape[0]; g = np.linspace(0, 1, n)
    xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2)
    LOC = spectral_locus_xy(); ins = Path(LOC).contains_points(xy.reshape(-1, 2)).reshape(n, n)
    v = xy.reshape(-1, 2) - W; r = np.linalg.norm(v, axis=1)
    with np.errstate(all="ignore"): b = _ray_polygon_distance(W, v / np.fmax(r, 1e-12)[:, None], LOC)
    d = (r / np.fmax(b, 1e-12)).reshape(n, n)
    cells = np.argwhere(ins & (d >= 0.3)); dd = d[ins & (d >= 0.3)]; order = np.argsort(dd); cells, dd = cells[order], dd[order]
    coef = np.zeros((len(cells), 3)); err = np.full(len(cells), np.inf); done = np.zeros(len(cells), bool)
    edges = np.arange(0.3, 1.0001, 0.02)
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = np.where((dd >= lo) & (dd < hi))[0]
        if not len(sel): continue
        P = xy[cells[sel, 0], cells[sel, 1]]
        if done.any():
            good = done & (err < 2e-4); tr = cKDTree(xy[cells[good, 0], cells[good, 1]]); init = coef[good][tr.query(P)[1]]
        else: init = np.zeros((len(sel), 3))
        rho = RHO * (1 - dd[sel]) ** 2   # slope-roughness penalty relaxed toward the locus, where steep spectra are needed
        c, e = lm(init, P, rho)
        for _ in range(3):   # retry failures from converged neighbours in the same ring
            bad = e > 2e-4
            if not bad.any() or (~bad).sum() == 0: break
            tr2 = cKDTree(P[~bad]); c2, e2 = lm(c[~bad][tr2.query(P[bad])[1]], P[bad], rho[bad])
            imp = e2 < e[bad]; idx = np.where(bad)[0][imp]; c[idx], e[idx] = c2[imp], e2[imp]
        coef[sel], err[sel], done[sel] = c, e, True
        print(f"d {lo:.2f}-{hi:.2f}: {len(sel)} cells, median |dxy| {np.median(e):.1e}, p95 {np.percentile(e, 95):.1e}", flush=True)
    ok = err < 2e-4; Rs = spec(coef); Rs = Rs / (Rs @ A.T).sum(1, keepdims=True)
    w = np.clip((dd - D0) / (D1 - D0), 0, 1); w = w * w * (3 - 2 * w); w[~ok] = 0
    P = xy[cells[:, 0], cells[:, 1]]; hue = np.degrees(np.arctan2(P[:, 1] - W[1], P[:, 0] - W[0]))   # leave the non-spectral purple wedge to the purple step
    a380, a700 = np.degrees(np.arctan2(0.00496 - W[1], 0.17411 - W[0])), np.degrees(np.arctan2(0.26531 - W[1], 0.73469 - W[0]))
    w[(hue > a380 - 3) & (hue < a700 + 3)] = 0
    out = T.copy(); i, j = cells[:, 0], cells[:, 1]
    Tn = out[i, j] / np.fmax((out[i, j] @ A.T).sum(1, keepdims=True), 1e-12)
    out[i, j] = (1 - w[:, None]) * Tn + w[:, None] * Rs
    # exact colour for every in-locus cell: project onto X,Y,Z = (x, y, 1 - x - y) with R >= 0
    AAi = np.linalg.inv(A @ A.T); m = np.zeros_like(ins); m[i[w > 0], j[w > 0]] = True   # only the blended rim cells
    c0 = np.concatenate([xy, 1 - xy.sum(-1, keepdims=True)], -1)[m]; R = out[m]
    R = R / np.fmax((R @ A.T).sum(1, keepdims=True), 1e-12)
    for _ in range(50): R = np.maximum(R - (R @ A.T - c0) @ AAi @ A, 0)
    out[m] = R
    X = out[ins] @ A.T; e = np.linalg.norm(X[:, :2] / X.sum(1, keepdims=True) - xy[ins], axis=1)
    print(f"rim cells blended (w > 0): {int((w > 0).sum())}; fit failures in the blend zone: {int(((dd >= D0) & ~ok).sum())}; final in-locus |dxy| mean {e.mean():.1e}, p99 {np.percentile(e, 99):.1e}, max {e.max():.1e}")
    np.save(dst, out.astype(np.float16))

if __name__ == "__main__":
    a = sys.argv[1:]; main(a[0], a[1], *(float(x) for x in a[2:4]))
