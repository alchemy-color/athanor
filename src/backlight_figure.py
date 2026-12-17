"""figures/backlight_check.png: the iPad primaries against the camera's sensitivities, and the frame test of one
Gold 200 negative scanned on the LED and on the iPad (numbers from data/results/crossval_2026-12-17.txt).
usage: python src/backlight_figure.py   (from the repository root; SPEKTRA_PROJECT as for chain.py)"""
import os, re, sys, json, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def cg(path):
    t = open(path, errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
    body = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
    sc = [(i, float(re.sub(r"\D", "", h))) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
    rows = [r.split("\t") if "\t" in r else r.split() for r in body]
    return rows, np.array([w for _, w in sc]), np.array([[float(r[i]) for i, _ in sc] for r in rows])
rows, wl, S = cg(ROOT + "/data/film_spectra/ipad_pro_12in_primaries_2026-12-01.cgats.txt")
names = [r[1].lower() for r in rows]
pick = lambda k: S[names.index(k)]
res = {}
for l in open(ROOT + "/data/results/crossval_2026-12-17.txt"):
    f = l.strip().split("|")
    if f[0] == "Gold 200, LED, SG" and f[2] == "in-sample": res["led"] = [float(x) for x in f[5:9]]
    if f[2] == "ipad-white": res["ipad"] = [float(x) for x in f[5:9]]
fig, (a, b) = plt.subplots(1, 2, figsize=(12.6, 4.6))
cam = None
p = os.environ.get("SPEKTRA_PROJECT", ".") + "/"
if os.path.exists(p + "upsampler/Sony_ILCE-7M4_380_780_5.json"):   # PhysLight data, not redistributed here
    cam = json.load(open(p + "upsampler/Sony_ILCE-7M4_380_780_5.json"))["spectral_data"]["data"]["main"]
if cam is not None:
    W = np.arange(380, 781, 5.0); C = np.array([cam[str(int(w))] for w in W], float); C = C / C.max() * S.max()
    for k, c in enumerate(("#d62728", "#2ca02c", "#1f77b4")): a.fill_between(W, C[:, k], color=c, alpha=0.10, lw=0)
for k, c in (("red", "#d62728"), ("green", "#2ca02c"), ("blue", "#1f77b4")): a.plot(wl, pick(k), color=c, lw=2, label="iPad " + k)
a.set_xlim(380, 730); a.set_yticks([]); a.set_xlabel("wavelength (nm)"); a.legend(fontsize=9)
a.set_title("iPad Pro primaries, measured (i1Pro 3, 10 nm)" + ("\nshaded: A7 IV sensitivities (PhysLight)" if cam is not None else ""), fontsize=11)
lab = ["Hanatos 2026", "Arctic 2026", "Athanor 2026 beta 2.1", "Athanor 2027"]; x = np.arange(4)
b.bar(x - 0.18, res["led"], 0.36, color="#9a9a9a", label="LED backlight (Gold 200 SG, +1 EV)")
b.bar(x + 0.18, res["ipad"], 0.36, color="#404040", label="iPad backlight (same roll, SG, +1 EV)")
b.set_xticks(x); b.set_xticklabels(lab, fontsize=9); b.set_ylabel("rms density vs measured-spectra path (D)"); b.legend(fontsize=9)
b.set_title("Upsampler order is the same with either backlight", fontsize=11)
fig.tight_layout(); fig.savefig(ROOT + "/figures/backlight_check.png", dpi=100); print("backlight_check.png", res)
