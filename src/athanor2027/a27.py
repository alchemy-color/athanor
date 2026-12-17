"""Athanor 2027 builder : the whole table in one regularised, colour-exact solve.
  minimise  sum_i w_i |U(c_i) - log s_i|^2  +  beta * thin-plate energy of U over the table grid
  subject to: every in-locus cell's spectrum exp(U_c) has exactly the cell's chromaticity,
and, with weight mu, each cell's film exposures follow the fitted conditional-mean log-exposure fields M_k (film bank).
Solved by alternation: U-step = one prefactored sparse solve for all bands, pulled (weight rho) toward V; V-step = per-cell
projection onto the exact colour (Gauss-Newton), with the film term in the last film_its iterations. The constraint is applied to
cells up to saturation DMAX (0.97); the rim beyond 0.9 is rebuilt afterwards by rim3.py, as in beta 2.1."""
import _env
import os, sys, numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl, warnings; warnings.filterwarnings("ignore")
import sp, sp2, ev
N, A, XY, INS = sp.N, sp.A, sp.XY, sp.INS
D2 = np.diff(np.eye(81), 2, axis=0)
sys.path.insert(0, os.environ["REPO"] + "/src"); import rim3 as _r3
_v = XY - _r3.W; _rr = np.linalg.norm(_v, axis=-1); _b, _k, _u = _r3.cross((_v / np.fmax(_rr, 1e-12)[..., None]).reshape(-1, 2)); DSAT = (_rr.reshape(-1) / _b).reshape(N, N)   # saturation: 0 white, 1 locus
DMAX = float(os.environ.get("A27_DMAX", 0.97))
def project(u, cc, Q, Qi, W=None, M=None, mu=None, its=6, v0=None):
    """per cell: min |v - u|_Q^2 (+ mu_c * sum_k (log e_k(v) - M_k)^2)  s.t.  A exp(v) = cc. Gauss-Newton, batched."""
    v = u.copy() if v0 is None else v0.copy()
    for it in range(its):
        for c0 in range(0, len(v), 3000):
            sl = slice(c0, c0 + 3000); r = np.exp(np.clip(v[sl], -30, 30)); C = r[:, None, :] * A[None]; cres = cc[sl] - r @ A.T
            if W is None:
                g = -(v[sl] - u[sl])                                              # in Q units: step = Qi (Q g + C' lam) -> g + Qi C' lam
                CQ = C @ Qi; S = np.matmul(CQ, C.transpose(0, 2, 1)); lam = np.linalg.solve(S + 1e-12 * np.eye(3), (cres - np.einsum("nkl,nl->nk", C, g))[..., None])[..., 0]
                step = g + np.einsum("nkl,nk->nl", CQ, lam)
            else:
                e = r @ W.T; J = (r[:, None, :] * W[None]) / e[:, :, None]; res = M[sl] - np.log(e); m_ = mu[sl][:, None, None]
                H = Q[None] + m_ * np.matmul(J.transpose(0, 2, 1), J); g = -(v[sl] - u[sl]) @ Q + m_[:, 0] * np.matmul(J.transpose(0, 2, 1), res[..., None])[..., 0]
                K = np.zeros((len(r), 84, 84)); K[:, :81, :81] = H; K[:, :81, 81:] = C.transpose(0, 2, 1); K[:, 81:, :81] = C
                step = np.linalg.solve(K, np.concatenate([g, cres], 1)[..., None])[:, :81, 0]
            mx = np.abs(step).max(1, keepdims=True); v[sl] = v[sl] + step * np.minimum(1, 1.5 / np.fmax(mx, 1e-9))
    r = np.exp(v); X = r @ A.T; err = np.abs(X[:, :2] / X.sum(1, keepdims=True) - cc[:, :2]).max(1); return v, err
def build(sets, beta=100.0, weights=None, mu=10.0, gam=1.0, rho=0.3, iters=12, floor=1e-3, W=None, verbose=True, conf_h=1.0, dual=False, film_its=3, kappa=0.0, ksig=3.0, leafw=1.0):
    S = np.vstack([sp.nrm(np.clip(v, 0, None)) for v in sets.values()]); w = np.concatenate([np.full(len(v), (weights or {}).get(k, 1.0)) for k, v in sets.items()])
    xy = sp.xy_of(S); Y = np.log(np.maximum(S, floor))
    if leafw != 1.0:   # real leaves (chlorophyll red edge: R750 / R675 > 2.5, greenish chromaticity) weigh more, so greens follow foliage
        nat = np.concatenate([np.full(len(v), k in ('morimoto', 'aces', 'cie')) for k, v in sets.items()]); leaf = nat & (S[:, 74] / np.maximum(S[:, 59], 1e-6) > 2.5) & (xy[:, 1] > xy[:, 0]) & (xy[:, 1] > 0.36); w = np.where(leaf, w * leafw, w)
        if verbose: print("  leaves:", int(leaf.sum()), flush=True)
    B = sp.interp_matrix(xy); BtW = B.T @ sps.diags(w)
    m = (INS & (DSAT <= DMAX)).reshape(-1); rvec = np.where(m, rho, 0.0)
    P = sp.P2
    if kappa > 0:   # adaptive smoothing: the penalty grows with the local data weight (dense, noisy regions are smoothed more)
        from scipy.ndimage import gaussian_filter as _gf
        dn = _gf(np.asarray(BtW.sum(1)).reshape(N, N), ksig); P = sp.penalty_w(1 + kappa * dn)
    H0 = (BtW @ B + beta * P + 1e-9 * sps.identity(N * N)).tocsc(); lu0 = spl.splu(H0); lu = spl.splu((H0 + sps.diags(rvec)).tocsc())
    rhs = np.asarray(BtW @ Y); U = lu0.solve(rhs)
    Mf = None; muc = None
    if W is not None and mu > 0:
        Mf = lu0.solve(np.asarray(BtW @ np.log(np.maximum(S @ W.T, 1e-9))))[m]
        dens = np.asarray(BtW.sum(1)).reshape(N, N); from scipy.ndimage import gaussian_filter
        conf = np.clip(gaussian_filter(dens, 2.0) / conf_h, 0, 1).reshape(-1)[m]; muc = mu * conf     # film term only where there is data
    Q = np.eye(81) + gam * D2.T @ D2; Qi = np.linalg.inv(Q)
    cc = np.concatenate([XY.reshape(-1, 2)[m], 1 - XY.reshape(-1, 2)[m].sum(-1, keepdims=True)], -1)
    V = U[m].copy(); Lam = np.zeros_like(V)
    for it in range(iters):
        V, err = project(U[m] + Lam, cc, Q, Qi, W if (Mf is not None and it >= iters - film_its) else None, Mf, muc, its=4 if it else 12, v0=V if it else None)
        if dual: Lam += U[m] - V
        R2 = rhs.copy(); R2[m] += rho * (V - Lam); U = lu.solve(R2)
        if verbose:
            dd = DSAT.reshape(-1)[m]; df = np.abs(U[m] - V).max(1)
            print(f"  admm {it}: |U - V| rms {np.sqrt(((U[m] - V) ** 2).mean()):.4f}; max by d<0.5 / 0.5-0.8 / 0.8-0.9 / >0.9: " + " / ".join(f"{df[(dd >= a) & (dd < b)].max():.3f}" for a, b in ((0, .5), (.5, .8), (.8, .9), (.9, 2))) + f"; colour err max {err.max():.1e}", flush=True)
    V, err = project(U[m], cc, Q, Qi, None, its=12)      # final: exact colour, minimal change
    if verbose: print(f"  final projection: change rms {np.sqrt(((U[m] - V) ** 2).mean()):.4f} max {np.abs(U[m] - V).max():.3f}; colour err max {err.max():.1e}", flush=True)
    T = np.exp(np.clip(U, -30, 30)); T[m] = np.exp(V); return T.reshape(N, N, 81)
