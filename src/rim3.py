"""Rim treatment v3 (Athanor 2026 beta 2.1, after Hanatos' wavelength-sweep report 2026-11-30). Per-cell sigmoid fits
(rim.py / rim2.py) left cell-to-cell noise near the locus (fit failures, and a 1-D family of solutions with nearly no
penalty). v3 is deterministic: for a cell at saturation d on its ray from white,
  R0 = the table sampled (bilinear, all four cells inside) on the same ray at d = D0, normalised to X+Y+Z = 1,
  R1 = the 5 nm locus point the ray reaches: two adjacent bands (or 700 / 380 nm on the purple line) weighted by where the
       ray crosses the polygon edge, normalised to X+Y+Z = 1 (its chromaticity is exactly that crossing),
  mix = (1 - a) R0 + a R1 with a = (d - d0') / (1 - d0'), d0' = R0's own saturation on the ray, so the mix lands on the
  cell's chromaticity (exact up to R0's own small error, then a smooth multiplicative fix R exp(c . A), never clipping).
Cells between D0 and D0 + FADE are blended from the table into the mix (smoothstep), so the table interior is untouched.
Cells outside the polygon get their ray's R1. Smooth in hue and saturation by construction; covers the purple line the same way. No fitted values from other tables.
usage: rim3.py <in.npy> <out.npy> [D0 FADE]"""
import sys, os, numpy as np, colour
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import expfix
from matplotlib.path import Path
from scipy.ndimage import median_filter
from spektrafilm.utils import spectral_upsampling as su
sh = colour.SpectralShape(380, 780, 5); CMF = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; A = ((D65[:, None] * CMF) / (D65 @ CMF)[1]).T
W = np.array([0.31271, 0.32902]); NB = A.shape[1]
KMAX = 64                                                                   # 380-700 nm: beyond 700 the bands add no colour, only noise
PX = A.T[:KMAX + 1] / A.T[:KMAX + 1].sum(1, keepdims=True); POLY = PX[:, :2]   # 5 nm locus points (spike chromaticities); purple line 700 -> 380
def cross(dirs):
    """ray from W along dirs: distance to the 5 nm polygon, edge index k (k -> k+1, last edge = purple line) and parameter u"""
    a = POLY; b = np.roll(POLY, -1, 0); e = b - a                            # edges
    # solve W + s dir = a + u e  for every ray x edge
    den = dirs[:, None, 0] * e[None, :, 1] - dirs[:, None, 1] * e[None, :, 0]
    w = a[None] - W
    with np.errstate(all="ignore"):
        s = (w[..., 0] * e[None, :, 1] - w[..., 1] * e[None, :, 0]) / den
        u = (w[..., 0] * dirs[:, None, 1] - w[..., 1] * dirs[:, None, 0]) / den
    ok = (s > 1e-9) & (u >= -1e-9) & (u <= 1 + 1e-9); s = np.where(ok, s, np.inf); k = s.argmin(1)
    return s[np.arange(len(dirs)), k], k, np.clip(u[np.arange(len(dirs)), k], 0, 1)
def main(src, dst, D0=0.9, FADE=0.08):
    T = np.load(src).astype(float); n = T.shape[0]; g = np.linspace(0, 1, n)
    xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2)
    ins = Path(POLY).contains_points(xy.reshape(-1, 2)).reshape(n, n)
    v = xy - W; r = np.linalg.norm(v, axis=-1); dirs = v / np.fmax(r, 1e-12)[..., None]
    b, k, u = cross(dirs.reshape(-1, 2)); d = (r.reshape(-1) / b).reshape(n, n)
    m = ins & (d >= D0); P = xy[m]; dm = d[m]; bm, km, um = b.reshape(n, n)[m], k.reshape(n, n)[m], u.reshape(n, n)[m]; dr = dirs[m]
    # R0: bilinear sample on the ray at D0
    q = W + dr * (D0 * bm)[:, None]; tc = su._tri2quad(q) * (n - 1); i0 = np.clip(np.floor(tc).astype(int), 0, n - 2); f = tc - i0
    # sampled from a 3x3 median of the table (in log, per band) so a single faulty base cell cannot run out along its ray
    Tm = np.exp(median_filter(np.log(np.maximum(T, 1e-6)), size=(3, 3, 1)))
    R0 = sum(((f[:, 0] if a_ else 1 - f[:, 0]) * (f[:, 1] if c_ else 1 - f[:, 1]))[:, None] * Tm[i0[:, 0] + a_, i0[:, 1] + c_] for a_ in (0, 1) for c_ in (0, 1))
    R0 = R0 / (R0 @ A.T).sum(1, keepdims=True); X0 = R0 @ A.T; c0 = X0[:, :2] / X0.sum(1, keepdims=True)
    d0 = np.einsum("ij,ij->i", c0 - W, dr) / bm                                # R0's own saturation along the ray
    # R1: spike pair on the crossed edge, weights chosen so its chromaticity is the crossing point
    k1 = (km + 1) % (KMAX + 1); R1 = np.zeros((len(P), NB)); xa, xb = PX[km], PX[k1]
    # point on the edge in chromaticity = (1-u) pa + u pb; spikes normalised to sum 1 each, so weights are (1-u), u
    sa = 1 / A.T[km].sum(1); sb = 1 / A.T[k1].sum(1)
    R1[np.arange(len(P)), km] += (1 - um) * sa; R1[np.arange(len(P)), k1] += um * sb
    a = np.clip((dm - d0) / np.fmax(1 - d0, 1e-6), 0, 1)
    mix = (1 - a)[:, None] * R0 + a[:, None] * R1
    # blend from the table into the mix over [D0, D0 + FADE]
    Tn = T[m] / np.fmax((T[m] @ A.T).sum(1, keepdims=True), 1e-12); w = np.clip((dm - D0) / FADE, 0, 1); w = w * w * (3 - 2 * w)
    R = (1 - w)[:, None] * Tn + w[:, None] * mix; R = R / (R @ A.T).sum(1, keepdims=True)
    cc = np.concatenate([P, 1 - P.sum(1, keepdims=True)], 1); AAi = np.linalg.inv(A @ A.T)
    # exact colour by a smooth multiplicative correction (expfix.py): never clips a band to zero (the 2026-11-30 black hole)
    R, _ok = expfix.fix(R, cc)
    out = T.copy(); out[m] = R
    # despeckle the rim: a band below 30 % of its 3x3 log-median (rim cells with d < 0.97; nearer the locus spectra are narrow by nature) is raised to that median, then the cell's
    # exact colour is restored with the non-clipping correction (expfix); single-cell specks came from cells that needed a
    # large colour correction (2026-11-30, the 545 nm speck the user found)
    for _ in range(2):
        Lm = np.exp(median_filter(np.log(np.maximum(out, 1e-6)), size=(3, 3, 1)))
        low = (m & (d < 0.97))[..., None] & (out < 0.3 * Lm) & (np.arange(NB) <= KMAX)[None, None]
        cl = low.any(-1)
        if not cl.any(): break
        Rd = np.where(low, Lm, out)[cl]; ccl = np.concatenate([xy[cl], 1 - xy[cl].sum(-1, keepdims=True)], -1)
        Rd, _ = expfix.fix(Rd, ccl, fallback=False); out[cl] = Rd   # no floored fallback here: a raised cell that cannot be made exact smoothly stays slightly off-colour
        print(f"despeckle: {int(cl.sum())} cells, {int(low.sum())} bands raised")
    # outside the 380-700 nm polygon: the ray's locus spectrum R1 (the limit of the mix at d = 1), so the table is
    # continuous across the locus for spektrafilm's 4x4 cubic lookup
    o = ~ins; ko, uo = k.reshape(n, n)[o], u.reshape(n, n)[o]; ok_ = np.isfinite(b.reshape(n, n)[o]); ko = np.where(ok_, ko, 0); k1o = (ko + 1) % (KMAX + 1)
    Ro = np.zeros((o.sum(), NB)); ii = np.arange(o.sum())
    Ro[ii, ko] += (1 - uo) / A.T[ko].sum(1); Ro[ii, k1o] += uo / A.T[k1o].sum(1); out[o] = Ro
    X = out[ins] @ A.T; e = np.linalg.norm(X[:, :2] / X.sum(1, keepdims=True) - xy[ins], axis=1)
    print(f"rim cells: {int(m.sum())}; R0 saturation on ray: median {np.median(d0):.3f}; in-locus |dxy| mean {e.mean():.1e}, p99 {np.percentile(e, 99):.1e}, max {e.max():.1e}")
    np.save(dst, out.astype(np.float16))
if __name__ == "__main__":
    a = sys.argv[1:]; main(a[0], a[1], *(float(x) for x in a[2:4]))
