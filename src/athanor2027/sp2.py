"""Athanor 2027, part 2 (film functionals; build() here is the earlier per-cell refinement, kept for the record; a27.py is the builder).
sp.py + film-weighted refinement. Alongside the 81 band fields, the same solve fits the
log exposure of K film functionals (bank films x layers x lights) at every training spectrum: m_k(c) = conditional-mean
log exposure, the optimum of the error metric. Each cell's log spectrum is then moved, as little as possible and smoothly in
wavelength, to give those exposures, with its colour exact (Gauss-Newton, batched over cells)."""
import _env
import os, sys, numpy as np, sp, ev
from scipy.cluster.vq import kmeans2
N = sp.N; A = sp.A
STORED = os.environ["REPO"] + "/data/athanor2027/film_functionals.npz"
def functionals(nf=24, lights=("D65", "A"), exclude_bench=False, seed=0, stored=True):
    """(K, 81) exposure functionals: nf representative films (k-means of the bank's log sensitivities) x 3 layers x lights.
    The default set, as used for the published table, is read from data/athanor2027/film_functionals.npz when present."""
    if stored and nf == 24 and tuple(lights) == ("D65", "A") and not exclude_bench and os.path.exists(STORED): return np.load(STORED)["W"]
    b = np.load(os.environ["A27"] + "/bank.npz"); S = b["S"]; names = list(b["names"])
    if exclude_bench:
        k = [i for i, n in enumerate(names) if n not in ev.FILMS]; S = S[k]
    F = np.log(np.maximum(S, 1e-4)).reshape(len(S), -1); np.random.seed(seed); cen, lab = kmeans2(F, nf, minit="++", seed=seed)
    rep = [int(np.where(lab == j)[0][np.argmin(((F[lab == j] - cen[j]) ** 2).sum(1))]) for j in range(nf) if (lab == j).any()]
    W = np.array([(ev.LIGHTS[l][:, None] * S[r]).T for l in lights for r in rep]).reshape(-1, 81); return W / W.sum(1, keepdims=True)
def build(sets, beta=100.0, weights=None, W=None, mu=1.0, gam=1.0, floor=1e-3, its=3, beta_f=None, verbose=False):
    S = np.vstack([sp.nrm(np.clip(v, 0, None)) for v in sets.values()]); w = np.concatenate([np.full(len(v), (weights or {}).get(k, 1.0)) for k, v in sets.items()])
    xy = sp.xy_of(S); Y = np.log(np.maximum(S, floor)); E = np.log(np.maximum(S @ W.T, 1e-9))
    if beta_f is None or beta_f == beta: F = sp.fit_fields(xy, np.hstack([Y, E]), w, beta); U, M = F[..., :81], F[..., 81:]
    else: U = sp.fit_fields(xy, Y, w, beta); M = sp.fit_fields(xy, E, w, beta_f)
    m = sp.INS; u = U[m]; M = M[m]; cc = np.concatenate([sp.XY[m], 1 - sp.XY[m].sum(-1, keepdims=True)], -1)
    R, ok = sp.expfix.fix(np.exp(u), cc, fallback=False); u = np.log(np.maximum(R, 1e-12)); u0 = u.copy()
    d2 = np.diff(np.eye(81), 2, axis=0); Q = np.eye(81) + gam * d2.T @ d2
    for it in range(its if mu > 0 else 0):
        rs = 0.0
        for c0 in range(0, len(u), 3000):
            sl = slice(c0, c0 + 3000); r = np.exp(u[sl]); e = r @ W.T; J = (r[:, None, :] * W[None]) / e[:, :, None]; res = M[sl] - np.log(e)
            C = r[:, None, :] * A[None]; cres = cc[sl] - r @ A.T
            H = Q[None] + mu * np.matmul(J.transpose(0, 2, 1), J); g = -(u[sl] - u0[sl]) @ Q + mu * np.matmul(J.transpose(0, 2, 1), res[..., None])[..., 0]
            KKT = np.zeros((len(r), 84, 84)); KKT[:, :81, :81] = H; KKT[:, :81, 81:] = C.transpose(0, 2, 1); KKT[:, 81:, :81] = C
            sol = np.linalg.solve(KKT, np.concatenate([g, cres], 1)[..., None])[..., 0]; u[sl] = u[sl] + np.clip(sol[:, :81], -1, 1); rs += (res ** 2).sum()
        if verbose: print(f"  it {it}: exposure residual rms {np.sqrt(rs / M.size):.4f} (log)", flush=True)
    R, ok = sp.expfix.fix(np.exp(u), cc, fallback=False); T = np.exp(U); T[m] = R; return T
