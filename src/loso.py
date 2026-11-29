"""Leave-one-set-out: alpha 8's method, training = charts (HR-1 + SG) + ACES + CIE 2017 + all public sets EXCEPT the one tested;
point solves at each held-out spectrum's chromaticity (no table, no smoothing). Same score as bench_public.py.
usage: loso.py"""
import os, sys, numpy as np, warnings; warnings.filterwarnings("ignore")
src = open("build_alchemy2026_a8.py").read().split("args = sys.argv[1:]")[0]; sys.argv = ["x"]; exec(src)
b = open("bench_public.py").read(); exec(b.split("z = np.load")[0].split('"""', 2)[2])   # films, lights
z = np.load("public/public_spectra.npz"); P = {k: np.clip(z[k], 0, None) for k in z.files}
def score(S, R):
    e = []
    for L in (D65, GE):
        err = [np.log2(np.maximum((R * L) @ Sf, 1e-12) / np.maximum((S * L) @ Sf, 1e-12)) for Sf in SF]; e.append(np.sqrt(np.mean(np.square(err))))
    return e
for test in P:
    for with_pub in (False, True):
        tr = [CH, EX] + ([P[k] for k in P if k != test] if with_pub else [])
        solve = prior(np.vstack(tr)); S = P[test]; S = S[(S @ A.T).sum(1) > 1e-6]; R = []
        for s in S:
            s = s / (A @ s).sum(); X = A @ s; r, ok = solve(X / X.sum(), None); R.append(r if r is not None else np.full_like(s, np.nan))
        R = np.array(R); ok = np.isfinite(R).all(1); Sn = S / (S @ A.T).sum(1, keepdims=True)
        e = score(Sn[ok], R[ok]); print(f"{test:17s} {'+public' if with_pub else 'a8 set ':8s} n={ok.sum()}/{len(S)}  D65 {e[0]:.3f}  GE {e[1]:.3f}", flush=True)
