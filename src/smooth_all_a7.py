"""Alchemy 2026 alpha 7 candidates (2026-11-24, user: a5 posterizes smooth gradients, worse than a4): the tables were fitted
cell by cell, so neighbouring cells differ 5-10x more than Arctic / Hanatos (film-exposure 2nd difference near neutral,
p95 28-55 mstop vs 8 / 5); the plugin's 65^3 LUT aliases that into bands and blotches. Constrained smoothing of EVERY cell:
Jacobi average of the 4 neighbours with a pull lam to the cell's own spectrum, projected back onto the cell's exact XYZ, >= 0.
usage: smooth_all_a7.py <source id> <lam> <iterations> <out id>"""
import os
import numpy as np, colour, sys, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from opt_einsum import contract
U = os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/"; src, lam, its, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
T0 = np.load(U + f"{src}_reflectance_xy_tc.npy").astype(float); T = T0.copy(); N = T.shape[0]
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 780, 5)).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(colour.SpectralShape(380, 780, 5)).values; A = ((D65[:, None] * cm) / (D65 @ cm)[1]).T
AAi = np.linalg.inv(A @ A.T); C0 = contract("ijl,kl->ijk", T0, A)   # each cell keeps its own colour as built
for it in range(its):
    P = np.pad(T, ((1, 1), (1, 1), (0, 0)), mode="edge")
    s0 = ((P[2:, 1:-1] + P[:-2, 1:-1] + P[1:-1, 2:] + P[1:-1, :-2]) / 4 + lam * T0) / (1 + lam)
    for _ in range(3): s0 = np.maximum(s0 - contract("ijk,kl->ijl", contract("ijl,kl->ijk", s0, A) - C0, AAi @ A), 0)
    T = s0
err = np.abs(contract("ijl,kl->ijk", T, A) - C0).max(-1) / np.maximum(C0.sum(-1), 1e-9)
print(out, "relative colour error p99 / max", f"{np.percentile(err, 99):.1e} / {err.max():.1e}")
np.save(U + f"{out}_reflectance_xy_tc.npy", T.astype(np.float16))
V = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
np.save(V + f"{out}_reflectance_xy_tc.npy", T.astype(np.float16))
t = open(V + f"{src}_reflectance_xy_tc.toml").read().replace(f'"{src}', f'"{out}').replace("(alpha", f"(smoothed lam {lam}, from {src}; alpha")
open(V + f"{out}_reflectance_xy_tc.toml", "w").write(t); print("installed", out)
