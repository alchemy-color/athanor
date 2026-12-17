"""Held-out scoring of a build configuration. usage: hold.py <tag> key=value ...   (beta, mu, rho, iters, extras=a,b,c, w_<set>=weight)
issa / munsell / natural: from the full build; morimoto, nist: builds without that set; sg: 10-fold CV over the SG colours."""
import _env
import sys, os, numpy as np, sp, sp2, ev, a27
kw = dict(a.split("=") for a in sys.argv[2:]); tag = sys.argv[1]
beta = float(kw.get("beta", 100)); mu = float(kw.get("mu", 0)); ex = [x for x in kw.get("extras", "msc_soil,mogao,own_cmp_dt2,own_custom205,own_passport,own_ccvideo").split(",") if x]
wts = {k[2:]: float(v) for k, v in kw.items() if k.startswith("w_")}; EX = sp.extras(ex) if ex else {}
W = sp2.functionals(int(kw.get("nf", 24)), exclude_bench=bool(int(kw.get("xb", 0)))) if mu > 0 else None
def sets(drop=()): return {**sp.TRAIN(drop), **EX}
def B(st): return a27.build(st, beta, weights=wts, mu=mu, W=W, rho=float(kw.get("rho", 3)), iters=int(kw.get("iters", 10)), gam=float(kw.get("gam", 1)), kappa=float(kw.get("kappa", 0)), leafw=float(kw.get("leafw", 1)), ksig=float(kw.get("ksig", 3)), verbose=False)
Ls = list(ev.LIGHTS.values()); T = B(sets()); E = ev.errs(T); np.save(os.environ["A27"] + f"/cand/{tag}_raw.npy", T.astype(np.float32))
for k in ("morimoto", "nist"):
    Tk = B(sets((k,))); E[k] = np.array([ev.e2(ev.TEST[k], ev.recon(Tk, ev.TEST[k]), L) for L in Ls])
S = ev.TEST["sg"]; fold = np.random.default_rng(0).permutation(len(S)) % 10; e = np.zeros((len(Ls), len(S))); full = sets()
xs = sp.xy_of(sp.nrm(full["sg"])); xt = sp.xy_of(sp.nrm(S))
for f in range(10):
    te = fold == f; drop = (np.linalg.norm(xs[:, None] - xt[te][None], axis=-1) < 1e-4).any(1); st = dict(full); st["sg"] = full["sg"][~drop]; Tf = B(st)
    for li, L in enumerate(Ls): e[li, te] = ev.e2(S[te], ev.recon(Tf, S[te]), L)
E["sg"] = e; np.save(os.environ["A27"] + f"/cand/{tag}_E.npy", E, allow_pickle=True)
print(f"rough {sp.rough(T):.1f}"); ev.report(E, f"{tag} {kw} (morimoto, nist held out; sg 10-fold CV)")
