"""Exact colour without clipping (Athanor 2026 beta 2.1, 2026-11-30): R -> R * exp(c . A), c (3 numbers) solved by Newton so
the cell lands exactly on its X, Y, Z (D65-weighted CMFs A). A smooth multiplicative change can never create a zero band,
unlike the additive min-norm projection clipped at 0 (fixcolour.py), which punched "black holes" into single bands.
A cell is changed only if Newton converges with a modest factor (|c . A| <= MAXLOG); otherwise the additive projection is used with a floor (no band below FLOOR x its own value).
usage (module): fix(R, target_xyz) -> R2, ok      usage (script): expfix.py <in.npy> <out.npy> [TOL]"""
import sys, os, numpy as np, colour
from matplotlib.path import Path
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.gamut_compression import spectral_locus_xy
sh = colour.SpectralShape(380, 780, 5); CMF = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; A = ((D65[:, None] * CMF) / (D65 @ CMF)[1]).T
MAXLOG = float(os.environ.get("EXP_MAXLOG", "3.0")); FLOOR = float(os.environ.get("EXP_FLOOR", "0.3"))
def fix(R, cc, it=40, fallback=True):
    R = R / np.fmax((R @ A.T).sum(1, keepdims=True), 1e-12); c = np.zeros((len(R), 3))
    for _ in range(it):
        Re = R * np.exp(np.clip(c @ A, -30, 30)); F = Re @ A.T - cc
        J = np.einsum("kw,nw,jw->nkj", A, Re, A); step = np.linalg.solve(J + 1e-12 * np.eye(3), F[..., None])[..., 0]
        c = c - np.clip(step, -1, 1)                                   # damped
    g = c @ A; Re = R * np.exp(np.clip(g, -30, 30)); X = Re @ A.T
    err = np.linalg.norm(X[:, :2] / X.sum(1, keepdims=True) - cc[:, :2] / cc.sum(1, keepdims=True), axis=1)
    ok = (err < 1e-6) & (np.abs(g).max(1) <= MAXLOG)
    out = np.where(ok[:, None], Re, R)
    if fallback and (~ok).any():   # fallback: additive projection with a floor (no band below FLOOR x its own value), never to zero
        Rb = R[~ok]; lb = FLOOR * Rb; AAi = np.linalg.inv(A @ A.T); x = Rb.copy()
        for _ in range(300): x = np.maximum(x - (x @ A.T - cc[~ok]) @ AAi @ A, lb)
        out[~ok] = x
    return out, ok
if __name__ == "__main__":
    T = np.load(sys.argv[2 - 1]).astype(float); tol = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-4; n = T.shape[0]; g = np.linspace(0, 1, n)
    xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2); ins = Path(spectral_locus_xy()).contains_points(xy.reshape(-1, 2)).reshape(n, n)
    X = T @ A.T; s = X.sum(-1); e = np.linalg.norm(X[..., :2] / np.fmax(s, 1e-12)[..., None] - xy, axis=-1); m = ins & (e > tol) & (s > 0)
    cc = np.concatenate([xy[m], 1 - xy[m].sum(-1, keepdims=True)], -1); R2, ok = fix(T[m], cc); out = T.copy(); out[m] = R2
    X = out[ins] @ A.T; e2 = np.linalg.norm(X[:, :2] / X.sum(1, keepdims=True) - xy[ins], axis=1)
    print(f"off-colour cells {int(m.sum())}, fixed {int(ok.sum())}, left {int((~ok).sum())}; in-locus |dxy| mean {e[ins].mean():.1e} -> {e2.mean():.1e}, > 1e-3: {(e2 > 1e-3).mean() * 100:.2f} %")
    np.save(sys.argv[2], out.astype(np.float16))
