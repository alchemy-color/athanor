"""Does ISSA skin help? Point solves (alpha 8 method), each test set held out of training. Training = alpha 9 set (charts +
ACES + CIE 2017 + public sets) +/- ISSA (none / 2,000 / all, subjects in the test fold excluded). Tests: NIST skin, 1,000 ISSA
records of held-out subjects, Morimoto natural, Munsell. usage: issa_test.py"""
import os, sys, numpy as np, warnings; warnings.filterwarnings("ignore")
exec(open("loso.py").read().split("for test in P:")[0].split('"""', 2)[2])
z = np.load("public/issa/issa.npz", allow_pickle=True); IS = np.clip(z["spectra"], 0, None); subj = np.array([f"{a}_{b}" for a, b in z["meta"][:, [1, 2]]])
us = np.unique(subj); rng = np.random.default_rng(0); test_subj = set(rng.choice(us, len(us) // 5, replace=False)); te = np.isin(subj, list(test_subj))
IS_tr, IS_te = IS[~te], IS[te][rng.choice(te.sum(), 1000, replace=False)]
def run(train, S):
    solve = prior(np.vstack(train)); R = []; Sk = []
    for s in S:
        if (A @ s).sum() < 1e-6: continue
        s = s / (A @ s).sum(); X = A @ s; r, ok = solve(X / X.sum(), None)
        if r is not None: R.append(r); Sk.append(s)
    e = score(np.array(Sk), np.array(R)); return f"{e[0]:.3f} / {e[1]:.3f} (n {len(R)}/{len(S)})"
for cfg, extra in [("no ISSA", []), ("+ISSA 2k", [IS_tr[rng.choice(len(IS_tr), 2000, replace=False)]]), ("+ISSA all", [IS_tr])]:
    out = []
    for test, S in [("NIST skin", P["skin_nist"]), ("ISSA held-out", IS_te), ("Morimoto", P["natural_morimoto"]), ("Munsell", P["munsell_uef"])]:
        pub = [P[k] for k in P if not (test == "NIST skin" and k == "skin_nist") and not (test == "Morimoto" and k == "natural_morimoto") and not (test == "Munsell" and k == "munsell_uef")]
        out.append(f"{test} {run([CH, EX] + pub + extra, S)}")
    print(f"{cfg:10s} | " + " | ".join(out), flush=True)
