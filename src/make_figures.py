"""Figures for the README (static PNGs, light surface). usage: make_figures.py  (run from $SPEKTRA_WORK/upsampler; writes ../figures)"""
import os, sys, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures") + "/"; os.chdir((os.environ.get("SPEKTRA_WORK", ".") + "/upsampler"))
BG, INK, MUTED, GRID = "#fcfcfb", "#1f1f1e", "#6b6a64", "#e4e3de"; C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.edgecolor": GRID, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
# 1 benchmark: values from bench_final.py (D65; 95 % bootstrap intervals) and, for Athanor's training sets, held-out estimates (heldout_clean.py; no interval)
sets = ["ISSA skin (held-out subjects)", "NIST skin", "Munsell (UEF)", "Natural objects (UEF)", "Natural objects (Morimoto)", "ColorChecker SG colours"]
vals = {"Hanatos 2026": ([0.080, 0.080, 0.201, 0.283, 0.291, 0.329], [(0.078, 0.081), (0.077, 0.084), (0.192, 0.210), (0.255, 0.308), (0.267, 0.315), (0.278, 0.379)]),   # read as a D65 reflectance table (2026-12-17)
        "Arctic 2026": ([0.063, 0.044, 0.100, 0.223, 0.193, 0.183], [(0.061, 0.065), (0.039, 0.049), (0.095, 0.104), (0.201, 0.244), (0.178, 0.209), (0.157, 0.208)]),
        "Athanor 2026 beta 2.1": ([0.021, 0.020, 0.112, 0.243, 0.190, 0.113], [(0.020, 0.022), None, (0.108, 0.116), (0.219, 0.267), None, None]),
        "Athanor 2027": ([0.023, 0.026, 0.102, 0.237, 0.176, 0.122], [(0.021, 0.024), (0.024, 0.029), (0.098, 0.105), (0.214, 0.261), (0.163, 0.188), (0.100, 0.143)])}   # src/athanor2027/hold.py (NIST, Morimoto held out; SG 10-fold CV)
fig, ax = plt.subplots(figsize=(8, 4.8)); y = np.arange(len(sets)); h = 0.2
for k, (n, (v, ci)) in enumerate(vals.items()):
    yy = y + (k - 1.5) * h; ax.barh(yy, v, h * 0.88, color=C[k], label=n)
    for yi, vi, c in zip(yy, v, ci):
        if c: ax.plot([c[0], c[1]], [yi, yi], color=INK, lw=1)
ax.set_yticks(y, sets); ax.invert_yaxis(); ax.set_xlabel("film layer exposure error, rms stops (D65)"); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9)
ax.set_title("Reconstruction error on measured spectra, 5 films", loc="left", fontsize=11, pad=44)
fig.text(0.01, 0.005, "Athanor on NIST, Morimoto and SG: held-out estimates (set removed from training; SG cross-validated). Lines: 95 % bootstrap intervals (none for beta 2.1 on those three).", fontsize=7.5, color=MUTED)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT + "benchmark.png", dpi=160); plt.close(fig)
# 2 gamut coverage of the training charts (CIE 1931 xy, D65)
sh = colour.SpectralShape(380, 780, 5); cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values; D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values
def xy(S): X = (S * D65) @ cm; return X[:, :2] / X.sum(1, keepdims=True)
exec(open("build_alchemy2026_a8.py").read().split("import colour as _c")[0].split('"""', 2)[2])
def chart(p): wl, R = cgats(glob.glob(ROOT + p)[0]); return np.array([np.interp(WL, wl, r) for r in R])
z = np.load("public/public_spectra.npz"); zi = np.load("public/issa/issa.npz", allow_pickle=True)
groups = [("natural objects (Morimoto)", z["natural_morimoto"], C[5], 6), ("NIST skin", z["skin_nist"], C[3], 8),
          ("ISSA skin (sample)", zi["spectra"][::15], C[4], 6), ("HR-1 (i1Pro 3)", chart(SETS["HR-1"]), C[0], 8), ("ColorChecker SG (i1Pro 3)", chart(SETS["SG"]), C[1], 14)]
def tsv(p, keys): return np.array([[float(v) for v in l.split("\t")[2:]] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", p)) if l.split("\t")[0] in keys])
groups = [("author's CMP DT2, custom, Passport, Video (2027)", tsv("data/charts/athanor2027_own_charts.tsv", ("own_cmp_dt2", "own_custom205", "own_passport", "own_ccvideo")), "#9a9a94", 6),
          ("Munsell soil chart, Mogao pigments (2027)", tsv("data/public/athanor2027_public_extra.tsv", ("msc_soil", "mogao")), "#7a4fd6", 6)] + groups
fig, ax = plt.subplots(figsize=(6, 6)); loc = cm[:, :2] / cm.sum(1, keepdims=True); ax.plot(np.r_[loc[:, 0], loc[0, 0]], np.r_[loc[:, 1], loc[0, 1]], color=MUTED, lw=1)
for n, S, c, s in groups: p = xy(np.clip(S, 1e-6, None)); ax.scatter(p[:, 0], p[:, 1], s=s, color=c, label=n, edgecolors=BG, linewidths=0.4)
ax.set_xlim(0, 0.75); ax.set_ylim(0, 0.85); ax.set_aspect("equal"); ax.set_xlabel("x"); ax.set_ylabel("y"); ax.legend(frameon=False, fontsize=8, loc="upper right")
ax.set_title("Athanor 2027 training spectra, xy under D65\n(the ACES and CIE 224:2017 sets are not shown)", loc="left", fontsize=10); fig.tight_layout(); fig.savefig(OUT + "gamut_coverage.png", dpi=160); plt.close(fig)
# 3 roughness maps: four tables (film-exposure 2nd difference, Portra 400, near neutral)
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.profiles.io import load_profile
Sf = 10 ** np.nan_to_num(np.asarray(load_profile("kodak_portra_400_datasheet").data.log_sensitivity, float), nan=-10)
V = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
fig, axs = plt.subplots(1, 4, figsize=(13, 3.4))
from spektrafilm.model.illuminants import standard_illuminant
D55 = np.asarray(standard_illuminant("D55")[:], float)
for ax, (tid, lab) in zip(axs, [("hanatos2026vkdt_irradiance", "Hanatos 2026"), ("arctic2026beta04_reflectance", "Arctic 2026"), ("athanor2026beta2_1_reflectance", "Athanor 2026 beta 2.1"), ("athanor2027_reflectance", "Athanor 2027")]):
    T = np.load(V + f"{tid}_xy_tc.npy").astype(float)   # Hanatos 2026 is a D65 reflectance table too (see bench_final.py)
    e = np.log2(np.maximum(np.einsum("ijl,lk->ijk", T * D65, Sf), 1e-12))
    d = np.maximum(np.abs(e[2:] - 2 * e[1:-1] + e[:-2])[:, 1:-1], np.abs(e[:, 2:] - 2 * e[:, 1:-1] + e[:, :-2])[1:-1]).max(-1) * 1000
    n = T.shape[0]; g = np.linspace(0, 1, n); xyc = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2)[1:-1, 1:-1]
    ok = (T.max(-1) > 0)[1:-1, 1:-1]; near = np.hypot(xyc[..., 0] - 0.3127, xyc[..., 1] - 0.3290) < 0.06; lo, hi = n // 4, n * 3 // 4
    im = ax.imshow(np.where(ok, np.clip(d, 0, 40), np.nan)[lo:hi, lo:hi].T, origin="lower", cmap="Blues", vmin=0, vmax=40); ax.contour(near[lo:hi, lo:hi].T.astype(float), [0.5], colors=[INK], linewidths=0.8)
    ax.set_title(f"{lab}\np95 {np.percentile(d[near & ok], 95):.1f} mstop", fontsize=10); ax.set_xticks([]); ax.set_yticks([])
cb = fig.colorbar(im, ax=axs, shrink=0.8, pad=0.01); cb.set_label("mstop", fontsize=8)
fig.suptitle("Table roughness (Portra 400 exposure, 2nd difference between cells; central half of each table).\nOutline: within 0.06 xy of the D65 white, where p95 is taken. Dark corner: the steep rim at the violet end of the spectral locus.", x=0.02, ha="left", fontsize=10); fig.savefig(OUT + "roughness.png", dpi=160, bbox_inches="tight"); plt.close(fig)
# 4 Portra reference balance sweep (chain, datasheet build; FINDINGS 2026-11-29)
K = [3500, 4000, 4500, 5000, 5500, 6500]; ge = [0.0575, 0.0445, 0.0445, 0.047, 0.057, 0.074]; led = [0.089, 0.070, 0.059, 0.0565, 0.054, 0.056]
fig, ax = plt.subplots(figsize=(6, 3.6)); ax.plot(K, ge, color=C[1], lw=2, marker="o", ms=5, label="GE tungsten frames"); ax.plot(K, led, color=C[0], lw=2, marker="o", ms=5, label="D50 LED frames")
ax.set_xlabel("assumed layer balance of Portra 400 (K; D50 ~5000, D55 ~5500)"); ax.set_ylabel("rms density error vs scan (D)"); ax.yaxis.grid(True, color=GRID); ax.legend(frameon=False)
ax.set_title("One film, two lights: the balance both agree on", loc="left", fontsize=11); fig.tight_layout(); fig.savefig(OUT + "portra_balance.png", dpi=160); plt.close(fig)
print("figures written:", sorted(os.listdir(OUT)))
