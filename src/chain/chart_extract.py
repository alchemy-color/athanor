"""Extract patch densities of any measured chart from scanned negatives (camera raw, no WB), registered against the
signal chain's prediction. usage: chart_extract.py <film profile> <chart cgats> <base R,G,B> <out name> <frame.ARW> <x0,y0,x1,y1> [<frame> <box> ...]
box = rough centres of the lattice's top-left and bottom-right corner cells, in half-size raw px. Lattice size from the
sample names (letters = x, 'A'..'Z','2A'..; numbers = y). Patch value = median of the central 30 % (halation-safe).
Registration: 4 naming orientations x small box refinements; score = correlation of measured vs predicted density."""
import sys, re, json, numpy as np, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.environ.get("SPEKTRA_PROJECT", ".") + "/tools")
import negative_chart_density as N
from scipy.optimize import minimize
P = os.environ.get("SPEKTRA_PROJECT", ".") + "/"
film, chart, out = sys.argv[1], sys.argv[2], sys.argv[4]
base = None if sys.argv[3] == "auto" else np.array([float(v) for v in sys.argv[3].split(",")]); BASE = None   # auto: each frame's clear film border
jobs = [(sys.argv[i], [float(v) for v in sys.argv[i + 1].split(",")]) for i in range(5, len(sys.argv), 2)]
# chain prediction for this chart (true spectra), reusing chain.py pieces
src = open(os.environ.get("SPEKTRA_WORK", ".") + "/chain/chain.py").read()
pre = src.split("film, npz, frame = sys.argv[1]")[0]
exec(pre.replace('rows, wl, R = cg(P + "analysis/charts/ColorChecker_SG_2024-02-27_M0.cgats.txt")', "rows, wl, R = cg(chart)").replace(
    'hdr = open(P + "analysis/charts/ColorChecker_SG_2024-02-27_M0.cgats.txt")', "hdr = open(chart)"))
import os
EXC = os.environ.get("CHART_EXCLUDE")   # e.g. "^GS" (IT8 grey strip, not on the lattice)
keep = [i for i, r in enumerate(rows) if not (EXC and re.match(EXC, r[1]))]
rows = [rows[i] for i in keep]; R = R[keep]; lab = lab[keep]; C = C[keep]; neutral = C < 4
grey = int(np.argmin(np.where(C < 2, np.abs(lab[:, 0] - 50), 99)))
names = [r[1] for r in rows]; names_orig = list(names)
if all(n.isdigit() for n in names):   # ColorChecker SG files name patches by number: map to the A1..N10 layout (column-major ids)
    def _sg(i): i = int(i); c = (i + 9) // 10; r = 11 - (c * 10 - i + 1); return "ABCDEFGHIJKLMN"[c - 1] + str(r)
    names = [_sg(n) for n in names]
def xy_of(n):
    m = re.match(r"(\d?)([A-Z])(\d+)$", n); x = (26 * (int(m.group(1)) - 1) if m.group(1) else 0) + ord(m.group(2)) - 65; return x, int(m.group(3)) - 1
XYn = np.array([xy_of(n) for n in names])
if os.environ.get("CHART_T") == "1": XYn = XYn[:, ::-1]   # letters are rows (IT8.7: A..L rows, 1..22 columns)
XYn = XYn - XYn.min(0); NX, NY = XYn[:, 0].max() + 1, XYn[:, 1].max() + 1
p = load_profile(film); d = p.data
S = np.nan_to_num(10 ** np.asarray(d.log_sensitivity, float), nan=0.0); CD = np.nan_to_num(np.asarray(d.channel_density, float))
BD = np.asarray(d.base_density, float); _ok = np.isfinite(BD); BD = np.interp(W, W[_ok], BD[_ok]); base_scan = (10 ** -BD * LED) @ SSF
dirp = DirCouplersParams(); dirp.amount = 1.0; dirp.diffusion_size_um = 0.0
dirp.gamma_samelayer_rgb = (0.336, 0.319, 0.273); dirp.gamma_interlayer_r_to_gb = (0.353, 0.302); dirp.gamma_interlayer_g_to_rb = (0.154, 0.353); dirp.gamma_interlayer_b_to_rg = (0.168, 0.226)
gp = GrainParams()
def predict(e):
    raw = (R * LED) @ S; raw = raw / raw[grey] * 0.184; lr = np.log10(np.maximum(raw, 1e-10)) + e
    dc = develop(lr[None], 1.0, np.asarray(d.log_exposure, float), np.asarray(d.density_curves, float), np.asarray(d.density_curves_layers, float) if d.density_curves_layers is not None else None, dirp, gp, p.info.type, bypass_grain=True)[0]
    T = 10 ** -(dc @ CD.T + BD); return -np.log10(((T * LED) @ SSF) / base_scan)
Dp = predict(0.0)
def sample(im, box, flip):
    if len(box) == 4: x0, y0, x1, y1 = box; box = [x0, y0, x1, y0, x0, y1, x1, y1]
    tl, tr, bl, br = [np.array(box[i:i + 2]) for i in (0, 2, 4, 6)]
    X = XYn[:, 0] if not flip[0] else NX - 1 - XYn[:, 0]; Y = XYn[:, 1] if not flip[1] else NY - 1 - XYn[:, 1]
    u = (X / (NX - 1))[:, None]; v = (Y / (NY - 1))[:, None]
    Pt = (1 - u) * (1 - v) * tl + u * (1 - v) * tr + (1 - u) * v * bl + u * v * br
    pitch = min(np.linalg.norm(tr - tl) / (NX - 1), np.linalg.norm(bl - tl) / (NY - 1)); h = max(1, int(0.15 * pitch))
    cx = np.round(Pt[:, 0]).astype(int); cy = np.round(Pt[:, 1]).astype(int)
    v = np.array([np.median(im[max(y - h, 0):y + h + 1, max(x - h, 0):x + h + 1].reshape(-1, 3), 0) for x, y in zip(cx, cy)])
    return -np.log10(np.maximum(v, 1e-6) / (base if BASE is None else BASE))
res = {}
for f, box in jobs:
    im = N.load(P + f); best = None
    if base is None: BASE = np.percentile(im.reshape(-1, 3), 99.9, axis=0)   # the frame's clear border (base + fog) is the brightest
    else: BASE = base
    for flip in ([tuple(int(v) for v in os.environ["FLIP"].split(","))] if os.environ.get("FLIP") else [(0, 0), (1, 0), (0, 1), (1, 1)]):
        def cost(b): Dm = sample(im, b, flip); return -np.mean([np.corrcoef(Dm[:, k], Dp[:, k])[0, 1] for k in range(3)])
        b0 = np.array(box if len(box) == 8 else [box[0], box[1], box[2], box[1], box[0], box[3], box[2], box[3]], float)
        for step in ([float(v) for v in os.environ["STEPS"].split(",")] if os.environ.get("STEPS") else (15.0, 4.0, 1.5)):
            r = minimize(cost, b0, method="Nelder-Mead", options={"xatol": 0.3, "fatol": 1e-6, "maxiter": 1500, "initial_simplex": b0 + np.vstack([np.zeros(8), np.eye(8) * step])}); b0 = r.x
        if best is None or r.fun < best[0]: best = (r.fun, r.x, flip)
    Dm = sample(im, best[1], best[2]); res[f] = Dm
    print(f"{f.split('/')[-1]}: corr {-best[0]:.3f} flip {best[2]} box {np.round(best[1]).astype(int).tolist()}", flush=True)
    json.dump({"box": best[1].tolist(), "flip": list(best[2])}, open(os.environ.get("SPEKTRA_WORK", ".") + f"/chain/charts/{out}__{f.split('/')[-1]}.json", "w"))
np.savez(os.environ.get("SPEKTRA_WORK", ".") + f"/chain/charts/{out}.npz", D=np.array(list(res.values())), frames=np.array([f.split('/')[-1] for f in res]), names=np.array(names_orig), chart=chart)
