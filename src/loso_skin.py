"""Skin 5-fold: training = alpha 8 set + public sets + 4/5 of NIST skin; test on the other 1/5. usage: loso_skin.py"""
import os, sys, numpy as np, warnings; warnings.filterwarnings("ignore")
exec(open("loso.py").read().split("for test in P:")[0].split('"""', 2)[2])
S0 = P["skin_nist"]; fold = np.random.default_rng(0).permutation(len(S0)) % 5; Sall, Rall = [], []
for k in range(5):
    solve = prior(np.vstack([CH, EX] + [P[x] for x in P if x != "skin_nist"] + [S0[fold != k]]))
    for s in S0[fold == k]:
        s = s / (A @ s).sum(); X = A @ s; r, ok = solve(X / X.sum(), None)
        if r is not None: Sall.append(s); Rall.append(r)
e = score(np.array(Sall), np.array(Rall)); print(f"skin 5-fold +public+skin  n={len(Sall)}  D65 {e[0]:.3f}  GE {e[1]:.3f}")
