"""Alchemy 2026 alpha 8 (2026-11-29, user: "grab neutrals from the SG and colours from HR-1"): alpha 4's method (local
log-reflectance PCA prior, k nearest training spectra by chromaticity, exact chromaticity by SQP) on a new training set:
HR-1 + the whole ColorChecker SG (i1Pro 3, M0), chart near-neutrals (C*ab < 4) dropped except the 6 ColorChecker Classic
greys inside the SG (ids 45 55 65 75 85 95; user: the other greys show rounding errors), + ACES training spectra + CIE 2017 CFI
(natural surfaces). Dropped vs alpha 4: DT2, Video, Passport, ColorChecker BabelColor (overlap HR-1 / SG).
usage: build_alchemy2026_a8.py [--cv K] [--tag ID] [--public] [--install]
  --issa N: alpha 10 = alpha 9 + N ISSA skin spectra (test fold of 20 % of subjects excluded, same split as issa_test.py)
  --tails: beta 2, complete the tails of truncated spectra from real materials (tails.py) instead of extending flat
  --clean: with --public, leave out the UEF sets (Munsell, natural): UEF grants no commercial licence
  --public: alpha 9 = alpha 8 + the public sets in upsampler/public (natural surfaces, skin)
  --cv K: K-fold cross-validation over the chart patches (no table): each fold's patches are solved with a prior built
          without them; prints spectral rms and film-exposure errors (Portra 400 layers, stops) under D65 and the GE bulb."""

import sys, os, glob, re, json, numpy as np, colour
from scipy.optimize import lsq_linear
ROOT = os.environ.get("SPEKTRA_PROJECT", ".") + "/upsampler/Chart measurements/"
SETS = {"HR-1": "HR-1/*Patch-Reader_2024-02-26_15h55_M0.txt", "SG": "SG/ColorChecker SG_Patch-Reader_2024-02-27_19h42_M0.txt"}   # alpha 8: HR-1 colours + the whole SG (user 2026-11-29)
WL = np.arange(380, 781, 5.0); N = 192
def cgats(p):
    t = open(p, errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
    rows = [r.split() for r in t.split("BEGIN_DATA")[2 if t.count("BEGIN_DATA") > 2 else 1].split("END_DATA")[0].strip().split("\n")] if False else None
    body = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
    cols = [(i, h) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
    wl = np.array([float(re.sub(r"\D", "", h)) for _, h in cols]); out = []
    for r in body:
        f = r.split()
        try: out.append([float(f[i]) for i, _ in cols])
        except Exception: pass
    R = np.array(out); R = R / 100.0 if R.max() > 2 else R
    return wl, R
import gzip, os

import colour as _c
def chart(name, pat):
    p = glob.glob(ROOT + pat)[0]; wl, R = cgats(p)
    TAILS = '--tails' in sys.argv
    t = open(p, errors="ignore").read(); bodyl = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
    ids = [l.split()[0] for l in bodyl if l.strip()][:len(R)]
    Ri = np.array([np.interp(WL, wl, r) for r in R])
    if TAILS and wl.max() < WL[-1]:   # beta 2: tail beyond the i1Pro range from real materials (tails.py), not flat
        import tails; Ri = tails.complete_charts(Ri, wl.max())
    return Ri, ids
cm_ = _c.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(_c.SpectralShape(380, 780, 5)).values
d50 = _c.SDS_ILLUMINANTS["D50"].copy().align(_c.SpectralShape(380, 780, 5)).values
def chroma_ab(R):
    X = (R * d50) @ cm_ / (d50 @ cm_)[1]; L = _c.XYZ_to_Lab(X, _c.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]); return np.hypot(L[:, 1], L[:, 2])
CH, CHN, NEU = [], [], []
for name, pat in SETS.items():
    R, ids = chart(name, pat); Cab = chroma_ab(R)
    keep = (Cab >= 4) | (np.isin(ids, ["45", "55", "65", "75", "85", "95"]) if name == "SG" else np.zeros(len(R), bool))
    if os.environ.get("A8_KEEP_NEUTRALS"): NEU.append(R[~keep])   # test knob: the dropped greys join training only
    CH.append(R[keep]); CHN += [name] * int(keep.sum()); print(name, len(R), "kept", int(keep.sum()), flush=True)
if os.environ.get("A8_POOL"):   # test knob (2026-11-30, user idea): pool HR-1 into one mean spectrum per group of similar colours (dE00 < r);
    # SG kept as measured; HR-1 groups within r of an SG patch are dropped (SG covers them). Mean spectrum = mean colour (linear).
    from scipy.cluster.hierarchy import linkage, fcluster
    _r = float(os.environ["A8_POOL"]); _lab = lambda R: _c.XYZ_to_Lab((R * d50) @ cm_ / (d50 @ cm_)[1], _c.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"])
    _n = dict(zip(SETS, CH)); _H, _S = _n["HR-1"], _n["SG"]; LH, LS = _lab(_H), _lab(_S)
    _iu = np.triu_indices(len(LH), 1); _cl = fcluster(linkage(_c.delta_E(LH[_iu[0]], LH[_iu[1]], method="CIE 2000"), "average"), _r, "distance")
    _P = np.array([_H[_cl == k].mean(0) for k in np.unique(_cl)]); LP = _lab(_P)
    _dS = np.array([_c.delta_E(LS, l, method="CIE 2000").min() for l in LP]); _P = _P[_dS >= _r]
    print(f"pool dE00 {_r}: HR-1 {len(_H)} -> {len(np.unique(_cl))} groups -> {len(_P)} beyond the SG", flush=True)
    CH = [_S, _P]; CHN = ["SG"] * len(_S) + ["HR-1"] * len(_P)
CH = np.vstack(CH)
from colour.characterisation import aces_it
t = aces_it.read_training_data_rawtoaces_v1(); EX = [np.array([np.interp(WL, t.wavelengths, t.values[:, k]) for k in range(t.values.shape[1])])]
L_ = [l.split(",") for l in gzip.open(os.path.dirname(colour.__file__) + "/quality/datasets/tcs_cfi2017_5_nm.csv.gz", "rt").read().strip().split("\n")]
a_ = np.array([[float(v) for v in l] for l in L_]); EX.append(np.array([np.interp(WL, a_[:, 0], a_[:, k]) for k in range(1, a_.shape[1])]))
for _x in [x for x in os.environ.get("A8_EXTRA", "").split(",") if x]:   # test knob: extra charts in training only (DT2, Video, Passport)
    EX.append(chart(_x, {"DT2": "CMP DT2/*.txt", "Video": "Video/*_M0.txt", "Passport": "Passport/*_20h15_M0.txt"}[_x])[0])
EX += NEU
if "--public" in sys.argv:   # alpha 9 (2026-11-29): + the public sets (Munsell UEF, natural UEF, Morimoto natural, NIST skin), for natural surfaces and skin
    _z = np.load(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/public/public_spectra.npz")
    _keep = [k for k in _z.files if not ("--clean" in sys.argv and k.endswith("_uef"))]   # --clean: no UEF sets (UEF grants no commercial licence)
    _pub = {k: np.clip(_z[k], 0, None) for k in _keep}
    if '--tails' in sys.argv and 'natural_morimoto' in _pub: import tails; _pub['natural_morimoto'] = tails.fix_morimoto(_pub['natural_morimoto'])   # beta 2: 25 records end at 730 nm (zeros beyond)
    EX += list(_pub.values()); print("public sets:", _keep, flush=True)
if "--issa" in sys.argv:   # alpha 10 (2026-11-29): + N ISSA skin spectra (Lu, Wuerger et al. 2025, CC BY 4.0), from subjects outside the fixed 20 % test fold
    _n = int(sys.argv[sys.argv.index("--issa") + 1]); _zi = np.load(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/public/issa/issa.npz", allow_pickle=True)
    _IS = np.clip(_zi["spectra"], 0, None)
    if '--tails' in sys.argv: import tails; _IS = tails.complete_skin(_IS, _zi["meta"][:, 10].astype(float))   # beta 2: skin tails from NIST skin, not flat
    _sub = np.array([f"{a}_{b}" for a, b in _zi["meta"][:, [1, 2]]]); _rng = np.random.default_rng(0)
    _us = np.unique(_sub); _test = set(_rng.choice(_us, len(_us) // 5, replace=False)); _tr = ~np.isin(_sub, list(_test)); _ = _rng.choice(_tr.sum() if False else 1, 1)
    _rng2 = np.random.default_rng(1); EX.append(_IS[_tr][_rng2.choice(_tr.sum(), min(_n, _tr.sum()), replace=False)]); print("ISSA", min(_n, _tr.sum()), "of", _tr.sum(), "training-fold records", flush=True)
if os.environ.get("A8_POOL_NAT"):   # test knob (2026-11-30): pool Morimoto and ISSA like HR-1 (mean spectrum per dE00 < r group)
    from scipy.cluster.hierarchy import linkage, fcluster
    _rn = float(os.environ["A8_POOL_NAT"]); _ri = float(os.environ.get("A8_POOL_ISSA", _rn)); _lab = lambda R: _c.XYZ_to_Lab((R * d50) @ cm_ / (d50 @ cm_)[1], _c.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"])
    def _pool(B, _r):
        if _r <= 0: return B
        L = _lab(B); iu = np.triu_indices(len(L), 1); cl = fcluster(linkage(_c.delta_E(L[iu[0]], L[iu[1]], method="CIE 2000"), "average"), _r, "distance")
        return np.array([B[cl == k].mean(0) for k in np.unique(cl)])
    _sz = [len(b) for b in EX]; EX = [(_pool(b, _rn) if n == 359 else _pool(b, _ri) if n == 2000 else b) for b, n in zip(EX, _sz)]
    print("pooled natural:", _sz, "->", [len(b) for b in EX], flush=True)
EX = np.vstack(EX); print("charts", len(CH), "natural", len(EX), flush=True)
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 780, 5)).values
E = colour.SDS_ILLUMINANTS["D65"].copy().align(colour.SpectralShape(380, 780, 5)).values
A = ((E[:, None] * cm) / (E @ cm)[1]).T
from scipy.spatial import cKDTree
K_PC, K_NN, SHRINK = int(os.environ.get("A8_PC", 12)), int(os.environ.get("A8_NN", 80)), float(os.environ.get("A8_SH", 0.25))
def prior(S):
    S = S / (S @ A.T).sum(1, keepdims=True)
    Lg = np.log(np.maximum(S, 1e-3)); Lg -= Lg.mean(1, keepdims=True)
    muL = Lg.mean(0); _, _, Vt = np.linalg.svd(Lg - muL, full_matrices=False); B = Vt[:K_PC].T
    Z = (Lg - muL) @ B; Cg = np.cov(Z.T); XYZt = S @ A.T; tree = cKDTree(XYZt[:, :2] / XYZt.sum(1, keepdims=True))
    def chroma(z):
        r = np.exp(muL + B @ z); X = A @ r; return r, X, X.sum()
    def solve(c, fallback):
        d, idx = tree.query(c[:2], k=K_NN); h = max(float(np.median(d)), 0.01)
        h *= float(os.environ.get('A8_BW', 1))   # test knob (2026-11-30): wider neighbour weight = fewer neighbour flips
        w = np.exp(-0.5 * (d / h) ** 2); w /= w.sum(); Zl = Z[idx]
        m = w @ Zl; Cl = (Zl - m).T @ ((Zl - m) * w[:, None]); C = (1 - SHRINK) * Cl + SHRINK * Cg + 1e-6 * np.eye(K_PC)
        Ci = np.linalg.inv(C); z = m.copy()
        for it in range(30):
            r, X, s_ = chroma(z)
            f = np.array([X[0] / s_ - c[0], X[1] / s_ - c[1]])
            dX = A @ (r[:, None] * B); ds = dX.sum(0); J = np.vstack([(dX[0] * s_ - X[0] * ds) / s_**2, (dX[1] * s_ - X[1] * ds) / s_**2])
            K = np.block([[Ci, J.T], [J, np.zeros((2, 2))]]); rhs = np.concatenate([-Ci @ (z - m), -f])
            try: dz = np.linalg.solve(K, rhs)[:K_PC]
            except np.linalg.LinAlgError: break
            step = 1.0
            while step > 1e-3 and np.linalg.norm(np.abs(chroma(z + step * dz)[1][:2] / chroma(z + step * dz)[2] - c[:2])) > np.linalg.norm(f) * (1 - 0.1 * step) and np.linalg.norm(f) > 1e-6: step *= 0.5
            z = z + step * dz
            if np.linalg.norm(f) < 1e-6 and np.linalg.norm(step * dz) < 1e-6: break
        r, X, s_ = chroma(z); err = np.hypot(X[0] / s_ - c[0], X[1] / s_ - c[1])
        if not np.isfinite(err) or err > 2e-4 or r.max() / s_ > 50: return fallback, False
        return r / s_, True
    return solve
args = sys.argv[1:]
if "--cv" in args:
    K = int(args[args.index("--cv") + 1]); rng = np.random.default_rng(0); fold = rng.permutation(len(CH)) % K
    from spektrafilm.profiles.io import load_profile
    pp = load_profile("kodak_portra_400_datasheet"); Sf = 10 ** np.nan_to_num(np.asarray(pp.data.log_sensitivity, float), nan=-10)
    ge = np.interp(WL, *[np.array(v) for v in zip(*[(float(h[2:]), float(x)) for h, x in zip(open(os.environ.get("GE_SPECTRUM", "data/illuminants/GE_tungsten_2580K.cgats.txt")).read().split("BEGIN_DATA_FORMAT")[1].split()[2:38], open(os.environ.get("GE_SPECTRUM", "data/illuminants/GE_tungsten_2580K.cgats.txt")).read().split("BEGIN_DATA")[2].split()[2:38])])])
    res = []
    for k in range(K):
        solve = prior(np.vstack([CH[fold != k], EX]))
        for i in np.where(fold == k)[0]:
            s = CH[i] / (A @ CH[i]).sum(); X = A @ s; c = X / X.sum(); r, ok = solve(c, None)
            if r is None: continue
            row = [np.sqrt(((r - s) ** 2).mean()) / s.mean()]
            for L in (E, ge): row.append(np.sqrt((np.log2(((r * L) @ Sf) / ((s * L) @ Sf)) ** 2).mean()))
            res.append(row + [CHN[i] == "SG"])
    res = np.array(res, float)
    np.save(os.environ.get("CV_OUT", "/tmp/a8cv.npy") if os.environ.get("CV_OUT") else os.path.expanduser("~/SpektraWork/upsampler/a8_cv.npy"), res)
    sg = res[res[:, 3] == 1]; print(f"  SG only n={len(sg)}: D65 rms {np.sqrt((sg[:, 1]**2).mean()):.4f}  GE rms {np.sqrt((sg[:, 2]**2).mean()):.4f}")
    print(f"CV K={K} n={len(res)}/{len(CH)}  rel spectral rms median {np.median(res[:, 0]):.3f}  | Portra exposure error, stops: D65 rms {np.sqrt((res[:, 1]**2).mean()):.4f} p95 {np.percentile(res[:, 1], 95):.4f}  GE rms {np.sqrt((res[:, 2]**2).mean()):.4f} p95 {np.percentile(res[:, 2], 95):.4f}")
    sys.exit()
solve = prior(np.vstack([CH, EX]))
A3 = np.load(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/alchemy2026a3_reflectance_xy_tc.npy").astype(float)
from spektrafilm.utils import spectral_upsampling as su
g = (np.arange(N) / (N - 1)); T = np.zeros((N, N, len(WL)), np.float32); fb = 0
for i in range(N):
    tc = np.stack([np.full(N, g[i]), g], -1); xy = su._quad2tri(tc)
    for j in range(N):
        x, y = xy[j]; sres, ok = solve(np.array([x, y, 1 - x - y]), A3[i, j]); T[i, j] = sres; fb += not ok
    if i % 32 == 0: print("row", i, "fallbacks to alpha 3", fb, flush=True)
TAG = args[args.index("--tag") + 1] if "--tag" in args else "alchemy2026a8raw"
out = os.environ.get("SPEKTRA_WORK", ".") + f"/upsampler/{TAG}_reflectance_xy_tc.npy"
np.save(out, T.astype(np.float16)); print("saved", out, "fallbacks to alpha 3", fb)
if "--install" in args:
    import shutil
    D = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
    shutil.copy(out, D)
    open(D + f"{TAG}_reflectance_xy_tc.toml", "w").write(open(D + "alchemy2026a4_reflectance_xy_tc.toml").read().replace("alchemy2026a4", TAG).replace("(alpha 4)", "(alpha 8, unsmoothed)"))
    print("installed")
