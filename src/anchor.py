"""Classic anchor (Athanor 2026 beta 2 test, user idea 2026-11-30): after the table is built, pin it to the 24 ColorChecker
Classic patches measured inside the SG (ids c*10 + r, c 4-9, r 2-5; tails completed as in training).
For each anchor: residual in log reflectance between its measured spectrum and the table's spectrum at its chromaticity
(both normalised to X+Y+Z = 1); the 6 greys are pooled into one anchor (same chromaticity). The residuals are spread over
the table by Gaussian RBF interpolation in xy (width SIGMA, ridge LAM), so the field is smooth and fades with distance;
it is switched off toward the locus (smoothstep of d between 0.8 and 0.95). Then every changed cell whose colour moved is
projected back onto its exact chromaticity (min-norm, R >= 0), as fixcolour.py does.
usage: anchor.py <in.npy> <out.npy> <sigma xy> [lam]   env ANCHOR_DROP=42,52 leaves patches out"""
import sys, os, numpy as np, colour
from matplotlib.path import Path
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.gamut_compression import _ray_polygon_distance, spectral_locus_xy
sys.argv, _a = ["x", "--tails"], sys.argv
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_alchemy2026_a8.py")).read().split("CH, CHN, NEU = [], [], []")[0])
sys.argv = _a
sh = colour.SpectralShape(380, 780, 5); CMF = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; A = ((D65[:, None] * CMF) / (D65 @ CMF)[1]).T
W = np.array([0.31271, 0.32902])

def anchors():
    R, ids = chart("SG", SETS["SG"]); ids = [int(i) for i in ids]
    cls = [c * 10 + r for c in range(4, 10) for r in range(2, 6)]
    # ANCHOR_DROP e.g. 42,52: the Classic skins are pigments, real skin comes from ISSA / NIST
    drop = [int(k) for k in os.environ.get('ANCHOR_DROP', '').split(',') if k]; cls = [k for k in cls if k not in drop]; S = np.array([R[ids.index(k)] for k in cls])
    S = S / (S @ A.T).sum(1, keepdims=True); grey = np.array([k % 10 == 5 for k in cls])
    S = np.vstack([S[~grey], S[grey].mean(0, keepdims=True)]); X = S @ A.T; return S, X[:, :2] / X.sum(1, keepdims=True)

def main(src, dst, sigma, lam=1e-3):
    T = np.load(src).astype(float); n = T.shape[0]; g = np.linspace(0, 1, n)
    xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2)
    LOC = spectral_locus_xy(); ins = Path(LOC).contains_points(xy.reshape(-1, 2)).reshape(n, n)
    v = xy.reshape(-1, 2) - W; r = np.linalg.norm(v, axis=1)
    with np.errstate(all="ignore"): b = _ray_polygon_distance(W, v / np.fmax(r, 1e-12)[:, None], LOC)
    d = (r / np.fmax(b, 1e-12)).reshape(n, n)
    S, c = anchors(); tc = su._tri2quad(c) * (n - 1); i0 = np.clip(np.floor(tc).astype(int), 0, n - 2); f = tc - i0
    Tn = T / np.fmax((T @ A.T).sum(-1, keepdims=True), 1e-12)
    t = sum(((f[:, 0] if di else 1 - f[:, 0]) * (f[:, 1] if dj else 1 - f[:, 1]))[:, None] * Tn[i0[:, 0] + di, i0[:, 1] + dj] for di in (0, 1) for dj in (0, 1))
    res = np.log(np.maximum(S, 1e-4)) - np.log(np.maximum(t, 1e-4))
    K = lambda P, Q: np.exp(-0.5 * ((P[:, None, :] - Q[None, :, :]) ** 2).sum(-1) / sigma ** 2)
    a = np.linalg.solve(K(c, c) + lam * np.eye(len(c)), res)
    fade = np.clip((d - 0.8) / 0.15, 0, 1); fade = 1 - fade * fade * (3 - 2 * fade)
    m = ins & (fade > 0); F = K(xy[m], c) @ a * fade[m][:, None]
    out = T.copy(); R = Tn[m] * np.exp(F); c0 = np.concatenate([xy[m], 1 - xy[m].sum(-1, keepdims=True)], -1)
    R = R / np.fmax((R @ A.T).sum(1, keepdims=True), 1e-12); AAi = np.linalg.inv(A @ A.T)
    for _ in range(50): R = np.maximum(R - (R @ A.T - c0) @ AAi @ A, 0)
    out[m] = R
    # check: table at the anchors vs measured (film-free, spectral rms relative)
    On = out / np.fmax((out @ A.T).sum(-1, keepdims=True), 1e-12)
    t2 = sum(((f[:, 0] if di else 1 - f[:, 0]) * (f[:, 1] if dj else 1 - f[:, 1]))[:, None] * On[i0[:, 0] + di, i0[:, 1] + dj] for di in (0, 1) for dj in (0, 1))
    e0 = np.sqrt(((t - S) ** 2).mean(1)) / S.mean(1); e1 = np.sqrt(((t2 - S) ** 2).mean(1)) / S.mean(1)
    X = out[ins] @ A.T; e = np.linalg.norm(X[:, :2] / X.sum(1, keepdims=True) - xy[ins], axis=1)
    print(f"sigma {sigma}: {int(m.sum())} cells changed, max |log change| {np.abs(F).max():.2f}; anchor spectral rms {e0.mean():.3f} -> {e1.mean():.3f}; in-locus |dxy| mean {e.mean():.1e}")
    np.save(dst, out.astype(np.float16))

if __name__ == "__main__":
    a = sys.argv[1:]; main(a[0], a[1], float(a[2]), *(float(x) for x in a[3:4]))
