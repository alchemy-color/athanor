"""Film sensitivity bank for the film term: every colour camera film among spektrafilm's installed profiles with 3 usable
layer sensitivities (380-780 nm, 5 nm), duplicates dropped -> $A27/bank.npz (S: (n, 81, 3) normalised linear sensitivities, names).
The 144 functionals the published table was built with are stored in data/athanor2027/film_functionals.npz (sp2.functionals)."""
import _env
import os, glob, json, numpy as np, collections, warnings; warnings.filterwarnings("ignore")
from spektrafilm.profiles.io import load_profile
import spektrafilm
D = os.path.dirname(spektrafilm.__file__) + "/data/profiles/"
S = []; names = []; cm = collections.Counter()
for p in sorted(glob.glob(D + "*.json")):
    n = os.path.basename(p)[:-5]
    if "__" in n or n.startswith("custom_"): continue
    try: pr = load_profile(n)
    except Exception: continue
    i = pr.info; ls = np.asarray(pr.data.log_sensitivity, float)
    if ls.shape != (81, 3) or i.stage != "filming" or i.support != "film": continue
    cm[i.channel_model] += 1
    if i.channel_model == "bw": continue
    s = 10 ** np.nan_to_num(ls, nan=-10)
    pk = np.arange(380, 781, 5)[s.argmax(0)]
    if not (pk[0] > pk[1] > pk[2]) or pk[0] > 700 or (s[70:, :].sum(0) / s.sum(0)).max() > 0.2: print("skip", n, pk); continue
    S.append(s / s.sum(0)); names.append(n)
print(cm, len(names))
S = np.array(S)
# dedupe: identical sensitivities (rms log diff over the top 2 decades < 0.02)
keep = []
for k in range(len(S)):
    if all(np.abs(S[k] - S[j]).sum() > 0.03 for j in keep): keep.append(k)
print("distinct", len(keep))
np.savez(os.environ["A27"] + "/bank.npz", S=S[keep], names=np.array(names)[keep]); print([names[k] for k in keep])
