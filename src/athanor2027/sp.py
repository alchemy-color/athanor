"""Athanor 2027, part 1 (grid, penalty, data): the whole table in one regularised solve. For every band, log-reflectance over the table's
chromaticity grid is a thin-plate smoothing spline fitted to all training spectra at once (data term through bilinear
interpolation at each spectrum's chromaticity; penalty = squared second differences over the grid). One sparse
factorisation serves all bands."""
import _env
import os, sys, numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl, warnings; warnings.filterwarnings("ignore")
import ev
sys.path.insert(0, os.environ["REPO"] + "/src"); import expfix
from spektrafilm.utils import spectral_upsampling as su
from matplotlib.path import Path
N = 192; A = ((ev.D65[:, None] * ev.cm) / (ev.D65 @ ev.cm)[1]).T
g = np.linspace(0, 1, N); XY = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(N, N, 2)
_PX = A.T[:65] / A.T[:65].sum(1, keepdims=True); INS = Path(_PX[:, :2]).contains_points(XY.reshape(-1, 2)).reshape(N, N)
nrm = lambda S: S / (S @ A.T).sum(1, keepdims=True)
def xy_of(S): X = S @ A.T; return X[:, :2] / X.sum(1, keepdims=True)
def interp_matrix(xy):
    q = su._tri2quad(xy) * (N - 1); i0 = np.clip(np.floor(q).astype(int), 0, N - 2); f = q - i0; n = len(xy); r, c, v = [], [], []
    for a in (0, 1):
        for b in (0, 1):
            r.append(np.arange(n)); c.append((i0[:, 0] + a) * N + i0[:, 1] + b); v.append((f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]))
    return sps.csr_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(n, N * N))
def penalty():
    d2 = sps.diags([1, -2, 1], [0, 1, 2], shape=(N - 2, N)); d1 = sps.diags([-1, 1], [0, 1], shape=(N - 1, N)); I = sps.identity(N)
    Dxx, Dyy, Dxy = sps.kron(d2, I), sps.kron(I, d2), sps.kron(d1, d1)
    return (Dxx.T @ Dxx + Dyy.T @ Dyy + 2 * Dxy.T @ Dxy).tocsc(), (sps.kron(d1, I).T @ sps.kron(d1, I) + sps.kron(I, d1).T @ sps.kron(I, d1)).tocsc()
P2, P1 = penalty()
def penalty_w(om):
    """thin-plate penalty with a per-cell weight om (N, N): stronger smoothing where om is larger"""
    d2 = sps.diags([1, -2, 1], [0, 1, 2], shape=(N - 2, N)); d1 = sps.diags([-1, 1], [0, 1], shape=(N - 1, N)); I = sps.identity(N)
    Dxx, Dyy, Dxy = sps.kron(d2, I), sps.kron(I, d2), sps.kron(d1, d1)
    wxx = om[1:-1, :].reshape(-1); wyy = om[:, 1:-1].reshape(-1); wxy = (0.25 * (om[:-1, :-1] + om[1:, :-1] + om[:-1, 1:] + om[1:, 1:])).reshape(-1)
    return (Dxx.T @ sps.diags(wxx) @ Dxx + Dyy.T @ sps.diags(wyy) @ Dyy + 2 * Dxy.T @ sps.diags(wxy) @ Dxy).tocsc()
def fit_fields(xy, Y, w, beta, beta1=0.0):
    """Y (n, k) targets at chromaticities xy with weights w -> (N, N, k) smooth fields"""
    B = interp_matrix(xy); H = (B.T @ sps.diags(w) @ B + beta * P2 + beta1 * P1 + 1e-9 * sps.identity(N * N)).tocsc()
    lu = spl.splu(H); return lu.solve(np.asarray(B.T @ (w[:, None] * Y))).reshape(N, N, -1)
def build(sets, beta=1.0, beta1=0.0, weights=None, floor=1e-3, fix=True):
    S = np.vstack([nrm(np.clip(v, 0, None)) for v in sets.values()]); w = np.concatenate([np.full(len(v), (weights or {}).get(k, 1.0)) for k, v in sets.items()])
    U = fit_fields(xy_of(S), np.log(np.maximum(S, floor)), w, beta, beta1); T = np.exp(U)
    if fix:
        m = INS; cc = np.concatenate([XY[m], 1 - XY[m].sum(-1, keepdims=True)], -1); R, ok = expfix.fix(T[m], cc, fallback=False); T[m] = R; print("colour fix ok", ok.mean().round(4), flush=True)
    return T
TRAIN = lambda ex=(): {k: ev.Z[k] for k in ("sg", "hr1_pool", "aces", "cie", "morimoto", "nist", "issa_train") if k not in ex}
def extras(names):
    E = {}
    for fn in ("data/public/athanor2027_public_extra.tsv", "data/charts/athanor2027_own_charts.tsv"):
        for l in open(os.environ["REPO"] + "/" + fn):
            f = l.rstrip("\n").split("\t"); E.setdefault(f[0], []).append([float(v) for v in f[2:]])
    return {k: np.clip(np.array(E[k]), 1e-4, None) for k in names}
def rough(T):
    from spektrafilm.profiles.io import load_profile
    Sf = ev.SF[0]; e = np.log2(np.maximum(np.einsum("ijl,lk->ijk", T * ev.D65, Sf), 1e-12))
    d = [np.abs(e[2:] - 2 * e[1:-1] + e[:-2])[:, 1:-1], np.abs(e[:, 2:] - 2 * e[:, 1:-1] + e[:, :-2])[1:-1]]
    near = np.hypot(XY[1:-1, 1:-1, 0] - 0.3127, XY[1:-1, 1:-1, 1] - 0.3290) < 0.06
    return np.percentile((np.maximum(d[0], d[1]).max(-1) * 1000)[near], 95)
def score(T, sets=("issa", "munsell", "natural", "morimoto", "sg", "nist"), lights=(0, 1, 4)):
    E = ev.errs(T); return {k: [float(np.sqrt(E[k][li].mean())) for li in lights] for k in sets}
