"""Smoothness of an upsampling table as the film sees it, measured on a uniform xy lattice (step 0.005) through the same cubic
lookup spektrafilm uses, so it does not depend on the table's own grid. For every lattice colour: log2 exposure of the three
layers of five films (as bench_final.py) under D65. Three measures:
  ripple     what is left after removing the local smooth trend (quadratic fit over a 0.04 x 0.04 xy window): fine wiggles
             that show as banding or mottle in gradients; milli-stops (max over layers, mean over films)
  curvature  largest second difference in four directions, milli-stops per (0.01 xy)^2: how sharply exposure bends (kinks)
  spectral   mean |second difference of log reflectance along wavelength| (420-700 nm), x 1000: jaggedness of the spectra themselves
Regions: near neutral (within 0.06 xy of D65), inside the sRGB triangle, inside the P3 triangle, inside BT.2020 up to 90 % saturation.
usage: smoothness.py [figure.png]    prints a table; writes figures/smoothness.png and figures/smoothness.json
env: SPEKTRA_LUTS"""
import os, sys, json, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.path import Path
from scipy.ndimage import correlate, minimum_filter
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.profiles.io import load_profile
from spektrafilm.model.illuminants import standard_illuminant
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.environ["SPEKTRA_LUTS"] + "/"; out = sys.argv[1] if len(sys.argv) > 1 else HERE + "/../figures/smoothness.png"
TABLES = [("hanatos2026vkdt_irradiance", "Hanatos 2026"), ("arctic2026beta04_reflectance", "Arctic 2026"), ("athanor2026beta2_1_reflectance", "Athanor 2026 beta 2.1"), ("athanor2027_reflectance", "Athanor 2027")]
FILMS = ["kodak_portra_400_datasheet", "kodak_gold_200_datasheet", "kodak_vision3_500t", "kodak_vision3_250d_5207", "fujifilm_velvia_50"]
sh = colour.SpectralShape(380, 780, 5); cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; D55 = np.asarray(standard_illuminant("D55")[:], float); W = np.array([0.3127, 0.3290])
SF = [10 ** np.nan_to_num(np.asarray(load_profile(f).data.log_sensitivity, float), nan=-10) for f in FILMS]
h = 0.005; xs = np.arange(0.0, 0.75 + h / 2, h); ys = np.arange(0.0, 0.85 + h / 2, h); X, Y = np.meshgrid(xs, ys, indexing="ij"); P = np.stack([X, Y], -1).reshape(-1, 2)
loc = (cm / cm.sum(1, keepdims=True))[:65, :2]
def sat(p):   # 0 at white, 1 on the locus polygon, along the ray from white
    v = p - W; r = np.linalg.norm(v, axis=1); out_ = np.full(len(p), np.inf); a = loc; b = np.roll(loc, -1, 0)
    for a0, b0 in zip(a, b):
        e = b0 - a0; den = v[:, 0] * e[1] - v[:, 1] * e[0]; t = ((a0[0] - W[0]) * e[1] - (a0[1] - W[1]) * e[0]) / np.where(den == 0, np.nan, den); u = ((a0[0] - W[0]) * v[:, 1] - (a0[1] - W[1]) * v[:, 0]) / np.where(den == 0, np.nan, den)
        ok = (t > 0) & (u >= 0) & (u <= 1); out_ = np.where(ok, np.fmin(out_, t), out_)
    return np.where(r == 0, 0, 1 / out_)
S = sat(P)
def tri(cs): return Path(colour.RGB_COLOURSPACES[cs].primaries).contains_points(P)
IN = tri("ITU-R BT.2020") & (S <= 0.9)   # the lookup takes BT.2020 RGB; beyond 90 % saturation the rim is steep by construction
REG = {"near neutral": np.hypot(*(P - W).T) < 0.06, "sRGB": tri("sRGB"), "P3": tri("DCI-P3"), "BT.2020, to 90 %": IN}
valid = IN.reshape(X.shape)
k = 4; gx, gy = np.meshgrid(np.arange(-k, k + 1), np.arange(-k, k + 1), indexing="ij"); A = np.stack([np.ones(gx.size), gx.ravel(), gy.ravel(), gx.ravel() ** 2, (gx * gy).ravel(), gy.ravel() ** 2], 1)
K = np.linalg.pinv(A)[0].reshape(2 * k + 1, 2 * k + 1)   # local quadratic fit, value at the centre
xyz = np.stack([P[:, 0], P[:, 1], 1 - P.sum(1)], -1) / np.fmax(P[:, 1:2], 1e-6) * 0.18; rgb = colour.XYZ_to_RGB(xyz, colour.RGB_COLOURSPACES["ITU-R BT.2020"], illuminant=W)
res = {}; maps = {}
for tid, lab in TABLES:
    T = np.load(V + tid + "_xy_tc.npy").astype(float); han = tid.startswith("hanatos")
    tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D55" if han else "D65"); R = np.clip(apply_lut_cubic_2d(T, tc)[0] * b[0][:, None] / (D55 if han else 1.0), 1e-9, None)
    rip = 0; cur = 0
    for Sf in SF:
        e = np.log2(np.maximum((R * D65) @ Sf, 1e-12)).reshape(X.shape + (3,)) * 1000; r_ = 0; c_ = 0
        for l in range(3):
            el = e[..., l]; r_ = np.maximum(r_, np.abs(el - correlate(el, K, mode="nearest")))
            d = [np.abs(np.roll(el, -1, 0) - 2 * el + np.roll(el, 1, 0)), np.abs(np.roll(el, -1, 1) - 2 * el + np.roll(el, 1, 1)),
                 np.abs(np.roll(el, (-1, -1), (0, 1)) - 2 * el + np.roll(el, (1, 1), (0, 1))) / 2, np.abs(np.roll(el, (-1, 1), (0, 1)) - 2 * el + np.roll(el, (1, -1), (0, 1))) / 2]
            c_ = np.maximum(c_, np.max(d, 0) / (h / 0.01) ** 2)
        rip = rip + r_ / len(SF); cur = cur + c_ / len(SF)
    okr = minimum_filter(valid, 2 * k + 1); okc = minimum_filter(valid, 3)
    L = np.log(np.maximum(R, 1e-6))[:, 8:65]; spec = (np.abs(np.diff(L, 2, axis=1)).mean(1) * 1000).reshape(X.shape)
    res[lab] = {}
    for rn, m in REG.items():
        m = m.reshape(X.shape); res[lab][rn] = {"ripple p95": float(np.percentile(rip[m & okr], 95)), "ripple rms": float(np.sqrt((rip[m & okr] ** 2).mean())), "curvature p95": float(np.percentile(cur[m & okc], 95)), "spectral mean": float(spec[m & valid].mean())}
    maps[lab] = np.where(okr, rip, np.nan)
print(f"{'':24s}" + "".join(f"{rn:>30s}" for rn in REG)); print(f"{'':24s}" + "".join(f"{'ripple p95  curv p95  spec':>30s}" for _ in REG))
for lab in res: print(f"{lab:24s}" + "".join(f"{res[lab][rn]['ripple p95']:14.2f}{res[lab][rn]['curvature p95']:9.1f}{res[lab][rn]['spectral mean']:7.1f}" for rn in REG))
json.dump(res, open(os.path.splitext(out)[0] + ".json", "w"), indent=1)
BG, INK, MUTED, GRID = "#fcfcfb", "#1f1f1e", "#6b6a64", "#e4e3de"; C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.edgecolor": GRID, "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig = plt.figure(figsize=(12, 7)); gs = fig.add_gridspec(2, 12, height_ratios=[1.25, 1], hspace=0.3, wspace=0.6, left=0.05, right=0.98, top=0.9, bottom=0.09)
sr = colour.RGB_COLOURSPACES["sRGB"].primaries
for i, (tid, lab) in enumerate(TABLES):
    ax = fig.add_subplot(gs[0, 3 * i:3 * i + 3]); im = ax.imshow(maps[lab].T, origin="lower", extent=[xs[0], xs[-1], ys[0], ys[-1]], cmap="magma_r", vmin=0, vmax=8)
    ax.plot(np.r_[loc[:, 0], loc[0, 0]], np.r_[loc[:, 1], loc[0, 1]], color=MUTED, lw=0.7); ax.plot(np.r_[sr[:, 0], sr[0, 0]], np.r_[sr[:, 1], sr[0, 1]], color=INK, lw=0.8, ls="--")
    ax.set_xlim(0, 0.75); ax.set_ylim(0, 0.85); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(lab, fontsize=10)
cax = ax.inset_axes([0.72, 0.55, 0.04, 0.4]); cb = fig.colorbar(im, cax=cax); cb.set_label("ripple (mstop)", fontsize=8); cb.ax.tick_params(labelsize=7)
for j, (key, ttl) in enumerate([("ripple p95", "Ripple, p95 (milli-stops)"), ("curvature p95", "Curvature, p95 (mstop per (0.01 xy)²)"), ("spectral mean", "Spectral jaggedness (mean, x 1000)")]):
    ax = fig.add_subplot(gs[1, 4 * j:4 * j + 4]); rn = list(REG); w = 0.2
    for i, (tid, lab) in enumerate(TABLES): ax.bar(np.arange(len(rn)) + (i - 1.5) * w, [res[lab][r][key] for r in rn], w * 0.9, color=C[i], label=lab)
    ax.set_xticks(np.arange(len(rn)), [r.replace(", ", ",\n") for r in rn], fontsize=8); ax.set_title(ttl, fontsize=10, loc="left"); ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    if j == 2: ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.suptitle("Smoothness as film sees it (5 films, D65, cubic lookup on a uniform xy lattice); maps: ripple, dashed = sRGB", x=0.05, ha="left", fontsize=11)
fig.savefig(out, dpi=140); print("wrote", out)
