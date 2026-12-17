"""Cache the beta 2.1 training sets with labels (same loading as build_alchemy2026_a8.py --public --clean --issa 2000 --tails,
A8_POOL=4) plus unpooled HR-1, test sets and the bench's ISSA test draw -> data27.npz"""
import _env
import os, sys, numpy as np, warnings; warnings.filterwarnings("ignore")
R = os.environ["REPO"] + "/src/"; sys.path.insert(0, R); os.chdir(R)
src = open(R + "build_alchemy2026_a8.py").read().split("args = sys.argv[1:]")[0]
def load(pool):
    if pool: os.environ["A8_POOL"] = "4"
    else: os.environ.pop("A8_POOL", None)
    sys.argv = ["x", "--public", "--clean", "--issa", "2000", "--tails"]; g = {}; exec(src, g); return g
g = load(True); CH, CHN, EX = g["CH"], np.array(g["CHN"]), g["EX"]
assert EX.shape[0] == 190 + 99 + 359 + 100 + 2000, EX.shape
out = dict(sg=CH[CHN == "SG"], hr1_pool=CH[CHN == "HR-1"], aces=EX[:190], cie=EX[190:289], morimoto=EX[289:648], nist=EX[648:748], issa_train=EX[748:])
g2 = load(False); out["hr1_full"] = g2["CH"][np.array(g2["CHN"]) == "HR-1"]
z = np.load(os.environ["SPEKTRA_WORK"] + "/upsampler/public/public_spectra.npz"); zi = np.load(os.environ["SPEKTRA_WORK"] + "/upsampler/public/issa/issa.npz", allow_pickle=True)
IS = np.clip(zi["spectra"], 0, None); sub = np.array([f"{a}_{b}" for a, b in zi["meta"][:, [1, 2]]]); rng = np.random.default_rng(0)
us = np.unique(sub); te = np.isin(sub, list(set(rng.choice(us, len(us) // 5, replace=False))))
out["t_issa"] = IS[te][rng.choice(te.sum(), 1000, replace=False)]
import tails
out["issa_train_all"] = tails.complete_skin(IS[~te], zi["meta"][~te][:, 10].astype(float)); out["issa_train_all_sub"] = sub[~te]
for k in z.files: out["t_" + k] = np.clip(z[k], 0, None)
np.savez(os.environ["A27"] + "/data27.npz", **out); print({k: v.shape for k, v in out.items()})
