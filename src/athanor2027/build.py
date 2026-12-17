"""Build an Athanor 2027 table. usage: build.py <id> [out dir] key=value ...
keys: beta, mu, rho, iters, kappa, leafw, nf, d0, fade, extras=a,b,c, w_<set>=weight   (sets: sg hr1_pool aces cie morimoto nist issa_train + extras)
-> $A27/cand/<id>_raw.npy (solve), <id>_rim.npy (rim3) and <out dir>/<id>_reflectance_xy_tc.{npy,toml} (expfix; default out dir $A27/luts).
The published table (src/build_athanor2027.sh):
  build.py athanor2027 mu=10 beta=550 w_aces=6 w_cie=6 w_morimoto=6 w_issa_train=3 w_nist=3 leafw=1.5"""
import _env
import sys, os, subprocess, numpy as np, sp, sp2, a27
sys.path.insert(0, os.environ["REPO"] + "/src"); import rim3
args = sys.argv[2:]; out = args.pop(0) if args and "=" not in args[0] else os.environ["A27"] + "/luts"; os.makedirs(out, exist_ok=True)
kw = dict(a.split("=") for a in args); tid = sys.argv[1]
beta = float(kw.get("beta", 100)); mu = float(kw.get("mu", 0)); ex = [x for x in kw.get("extras", "msc_soil,mogao,own_cmp_dt2,own_custom205,own_passport,own_ccvideo").split(",") if x]
wts = {k[2:]: float(v) for k, v in kw.items() if k.startswith("w_")}; W = sp2.functionals(int(kw.get("nf", 24))) if mu > 0 else None
T = a27.build({**sp.TRAIN(), **(sp.extras(ex) if ex else {})}, beta, weights=wts, mu=mu, W=W, rho=float(kw.get("rho", 3)), iters=int(kw.get("iters", 10)), kappa=float(kw.get("kappa", 0)), leafw=float(kw.get("leafw", 1)), verbose=False)
A = os.environ["A27"]; raw = f"{A}/cand/{tid}_raw.npy"; np.save(raw, T.astype(np.float32)); rim3.main(raw, f"{A}/cand/{tid}_rim.npy", float(kw.get("d0", 0.9)), float(kw.get("fade", 0.08)))
print(subprocess.run([sys.executable, "-W", "ignore", os.environ["REPO"] + "/src/expfix.py", f"{A}/cand/{tid}_rim.npy", f"{out}/{tid}_reflectance_xy_tc.npy"], capture_output=True, text=True).stdout.strip().split("\n")[-1])
name = "Athanor 2027" if tid == "athanor2027" else "Athanor 2027 variant " + tid
open(f"{out}/{tid}_reflectance_xy_tc.toml", "w").write(open(os.environ["REPO"] + "/tables/athanor2026beta2_1_reflectance_xy_tc.toml").read().replace("athanor2026beta2_1", tid).replace("Athanor 2026 beta 2.1", name))
