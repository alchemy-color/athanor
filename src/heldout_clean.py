"""Held-out estimates for Athanor 2026 beta 1's training sets (licence-clean config: charts + ACES + CIE + Morimoto + NIST +
2,000 ISSA), point solves, 5-film mean as bench_final.py: NIST and Morimoto each left out of training; SG colours by
10-fold CV over the chart patches. usage: heldout_clean.py   (beta 2: A8_POOL=4 HELDOUT_EXTRA=--tails heldout_clean.py)"""
import os, sys, numpy as np, warnings; warnings.filterwarnings("ignore")
sys.argv = ["x", "--public", "--clean", "--issa", "2000"] + os.environ.get("HELDOUT_EXTRA", "").split()   # beta 2: HELDOUT_EXTRA="--tails" with A8_POOL=4
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_alchemy2026_a8.py")).read().split("args = sys.argv[1:]")[0])
b = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bench_public.py")).read(); exec(b.split("z = np.load")[0].split('"""', 2)[2])
z = np.load(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/public/public_spectra.npz"); P = {k: np.clip(z[k], 0, None) for k in ("skin_nist", "natural_morimoto")}
assert EX.shape[0] == 190 + 99 + 359 + 100 + 2000, EX.shape
EXa = EX[:289]; EXis = EX[748:]   # ACES + CIE, ISSA
def score(S, R):
    return [np.sqrt(np.mean([np.log2(np.maximum((R * L) @ Sf, 1e-12) / np.maximum((S * L) @ Sf, 1e-12)) ** 2 for Sf in SF])) for L in (D65, GE)]
def run(train, S):
    solve = prior(np.vstack(train)); Sk, R = [], []
    for s in S:
        if (A @ s).sum() < 1e-6: continue
        s = s / (A @ s).sum(); X = A @ s; r, ok = solve(X / X.sum(), None)
        if r is not None: Sk.append(s); R.append(r)
    return score(np.array(Sk), np.array(R))
for k in P: print(k, "held out: D65 / GE", np.round(run([CH, EXa, EXis] + [P[j] for j in P if j != k], P[k]), 3), flush=True)
sg = np.array([n == "SG" for n in CHN]); fold = np.random.default_rng(0).permutation(len(CH)) % 10; Sk, R = [], []
for f in range(10):
    solve = prior(np.vstack([CH[fold != f], EX]))
    for i in np.where((fold == f) & sg)[0]:
        s = CH[i] / (A @ CH[i]).sum(); X = A @ s; r, ok = solve(X / X.sum(), None)
        if r is not None: Sk.append(s); R.append(r)
print("SG (CV, incl. 6 greys) D65 / GE", np.round(score(np.array(Sk), np.array(R)), 3))
