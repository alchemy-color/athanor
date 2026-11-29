"""Alchemy 2026 upsampler (alpha 4: LOG-reflectance local prior; local prior, + CIE 2017 CFI samples, ACES training spectra, ColorChecker references): a reflectance table over spektrafilm's tc chromaticity grid (192 x 192 x 81, 380-780 nm / 5),
same format as Arctic 2026 (scene illuminant D65, X+Y+Z = 1 under D65). For each cell: the most likely spectrum given the
chromaticity, under a Gaussian prior learnt from the user's measured surface spectra (i1Pro 3, M0) plus a smoothness
term; negatives removed by an active set (bounded least squares where needed). Training excludes the ColorChecker SG
(held out for testing) and printed-dye charts (IT8.7, RA-4 prints).
usage: build_alchemy2026.py [--install]"""
import sys, glob, re, json, numpy as np, colour
from scipy.optimize import lsq_linear
ROOT = os.environ.get("SPEKTRA_PROJECT", ".") + "/upsampler/Chart measurements/"
SETS = {"HR-1": "HR-1/*Patch-Reader_2024-02-26_15h55_M0.txt", "DT2": "CMP DT2/*.txt", "Video": "Video/*_M0.txt", "Passport": "Passport/*_20h15_M0.txt"}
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
spec = []
for name, pat in SETS.items():
    for p in glob.glob(ROOT + pat)[:1]:
        wl, R = cgats(p)
        Ri = np.array([np.interp(WL, wl, r) for r in R])   # flat beyond the measured range
        spec.append(Ri); print(name, Ri.shape, flush=True)
import gzip, os
from colour.characterisation import aces_it
t = aces_it.read_training_data_rawtoaces_v1(); ex = np.array([np.interp(WL, t.wavelengths, t.values[:, k]) for k in range(t.values.shape[1])]); spec.append(ex); print("ACES", ex.shape)
L = [l.split(",") for l in gzip.open(os.path.dirname(colour.__file__) + "/quality/datasets/tcs_cfi2017_5_nm.csv.gz", "rt").read().strip().split("\n")]
a = np.array([[float(v) for v in l] for l in L]); ex = np.array([np.interp(WL, a[:, 0], a[:, k]) for k in range(1, a.shape[1])]); spec.append(ex); print("CFI2017", ex.shape)
cc = colour.SDS_COLOURCHECKERS["BabelColor Average"]; ex = np.array([np.interp(WL, sd.wavelengths, sd.values) for sd in cc.values()]); spec.append(ex); print("CC BabelColor", ex.shape)
S = np.vstack(spec)
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 780, 5)).values
E = colour.SDS_ILLUMINANTS["D65"].copy().align(colour.SpectralShape(380, 780, 5)).values
A = ((E[:, None] * cm) / (E @ cm)[1]).T            # XYZ of a reflectance under D65, white Y = 1
S = S / (S @ A.T).sum(1, keepdims=True)              # each training spectrum at X+Y+Z = 1 (the table's scale)
mu = S.mean(0); C = np.cov(S.T)
D2 = np.diff(np.eye(len(WL)), 2, axis=0); K = np.linalg.inv(D2.T @ D2 + 1e-3 * np.eye(len(WL)))
Sig = C + 1e-4 * K / np.trace(K) * np.trace(C) + 1e-8 * np.eye(len(WL))
Wh = np.linalg.cholesky(np.linalg.inv(Sig)).T         # whitening: ||Wh (s - mu)||^2 = Mahalanobis
def solve(c):
    free = np.ones(len(WL), bool)
    for _ in range(12):
        Af = A[:, free]; Sf = Sig[np.ix_(free, free)]; m = mu[free]
        G = Af @ Sf @ Af.T
        if np.linalg.cond(G) > 1e10: break
        s = np.zeros(len(WL)); s[free] = m + Sf @ Af.T @ np.linalg.solve(G, c - Af @ m)
        if s.min() >= -1e-9: return np.maximum(s, 0), True
        free &= s > 0
        if free.sum() < 4: break
    M = np.vstack([Wh, 1e3 * A]); y = np.concatenate([Wh @ mu, 1e3 * c])   # bounded fallback (outside the reflectance gamut)
    return lsq_linear(M, y, bounds=(0, np.inf), lsmr_tol="auto", max_iter=200).x, False
from spektrafilm.utils import spectral_upsampling as su
from scipy.spatial import cKDTree
K_PC, K_NN, SHRINK = 12, 80, 0.25
Lg = np.log(np.maximum(S, 1e-3))                       # log reflectance (scale = an additive constant)
Lg -= Lg.mean(1, keepdims=True)                        # remove the scale: shape only
muL = Lg.mean(0); U_, sv, Vt = np.linalg.svd(Lg - muL, full_matrices=False); B = Vt[:K_PC].T
Z = (Lg - muL) @ B; Cg = np.cov(Z.T)
XYZt = S @ A.T; xyt = XYZt[:, :2] / XYZt.sum(1, keepdims=True); tree = cKDTree(xyt)
A3 = np.load(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/alchemy2026a3_reflectance_xy_tc.npy").astype(float)
def chroma(z):
    r = np.exp(muL + B @ z); X = A @ r; s_ = X.sum(); return r, X, s_
def solve(c, fallback):
    d, idx = tree.query(c[:2], k=K_NN); h = max(float(np.median(d)), 0.01)
    w = np.exp(-0.5 * (d / h) ** 2); w /= w.sum(); Zl = Z[idx]
    m = w @ Zl; Cl = (Zl - m).T @ ((Zl - m) * w[:, None]); C = (1 - SHRINK) * Cl + SHRINK * Cg + 1e-6 * np.eye(K_PC)
    Ci = np.linalg.inv(C); z = m.copy()
    for it in range(30):   # SQP / Gauss-Newton on the two chromaticity constraints
        r, X, s_ = chroma(z)
        f = np.array([X[0] / s_ - c[0], X[1] / s_ - c[1]])
        dX = A @ (r[:, None] * B)                      # d XYZ / dz
        ds = dX.sum(0); J = np.vstack([(dX[0] * s_ - X[0] * ds) / s_**2, (dX[1] * s_ - X[1] * ds) / s_**2])
        # min (z+dz-m)' Ci (z+dz-m)  s.t. f + J dz = 0
        K = np.block([[Ci, J.T], [J, np.zeros((2, 2))]]); rhs = np.concatenate([-Ci @ (z - m), -f])
        try: dz = np.linalg.solve(K, rhs)[:K_PC]
        except np.linalg.LinAlgError: break
        step = 1.0
        while step > 1e-3 and np.linalg.norm(np.abs(chroma(z + step * dz)[1][:2] / chroma(z + step * dz)[2] - c[:2])) > np.linalg.norm(f) * (1 - 0.1 * step) and np.linalg.norm(f) > 1e-6: step *= 0.5
        z = z + step * dz
        if np.linalg.norm(f) < 1e-6 and np.linalg.norm(step * dz) < 1e-6: break
    r, X, s_ = chroma(z)
    err = np.hypot(X[0] / s_ - c[0], X[1] / s_ - c[1])
    if not np.isfinite(err) or err > 2e-4 or r.max() / s_ > 50: return fallback, False
    return r / s_, True
g = (np.arange(N) / (N - 1)); T = np.zeros((N, N, len(WL)), np.float32); fb = 0
for i in range(N):
    tc = np.stack([np.full(N, g[i]), g], -1); xy = su._quad2tri(tc)
    for j in range(N):
        x, y = xy[j]; sres, ok = solve(np.array([x, y, 1 - x - y]), A3[i, j]); T[i, j] = sres; fb += not ok
    if i % 32 == 0: print("row", i, "fallbacks to alpha 3", fb, flush=True)
TAG = "alchemy2026a4"
out = os.environ.get("SPEKTRA_WORK", ".") + f"/upsampler/{TAG}_reflectance_xy_tc.npy"
np.save(out, T.astype(np.float16)); print("saved", out, "fallbacks to alpha 3", fb)
if "--install" in sys.argv:
    import shutil
    D = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
    shutil.copy(out, D)
    open(D + f"{TAG}_reflectance_xy_tc.toml", "w").write(f'''identifier = "{TAG}"
file = "{TAG}_reflectance_xy_tc.npy"
kind = "reflectance"
title = "Alchemy 2026 (alpha 4)"

[array]
lut_size = 192
bands = 81
spectral_shape = [380, 780, 5]
dtype = "float16"
observer = "CIE 1931 2 Degree Standard Observer"

[reflectance]
scene_illuminant = "D65"
midgray = 0.184
bounded = false
''')
    print("installed")
