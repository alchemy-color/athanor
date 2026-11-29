"""ISSA sheet -> $SPEKTRA_WORK/upsampler/public/issa/issa.npz: spectra at 380-780 / 5 nm (from 10 nm, flat beyond each record's
range), origin, subject, ethnicity, body location, SPIN/SPEX. usage: issa_parse.py"""
import os
import sys, numpy as np
sys.argv = ["x", os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/public/issa/ISSA_17_Jan_2025_Yan_Lu.xlsx", "/dev/null", "--peek"]
exec(open(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/tools_issa/issa_read.py").read().split('print("sheets"')[0])
R = sheet(1); W = np.arange(360, 781, 10.0); WL = np.arange(380, 781, 5.0); S, M = [], []
for r in R:
    if not r or r[0] is None: continue
    try: int(float(r[0]))
    except ValueError: continue
    v = np.array([float(r[k]) if k < len(r) and r[k] not in (None, "") else np.nan for k in range(13, 56)])
    ok = np.isfinite(v)
    if ok.sum() < 25: continue
    S.append(np.interp(WL, W[ok], v[ok])); M.append([str(r[k]) if k < len(r) else "" for k in range(12)])
S = np.array(S); S = S / 100 if np.nanmedian(S) > 1.5 else S; M = np.array(M, dtype=object)
print("records", S.shape, "reflectance range", S.min().round(3), S.max().round(3), "median at 550", np.median(S[:, 34]).round(3))
for k, n in [(1, "origin"), (3, "ethnicity"), (6, "body location"), (8, "SPIN/SPEX")]:
    u, c = np.unique(M[:, k], return_counts=True); print(n, dict(zip(u[:14], c[:14])))
print("subjects (origin+subject)", len(set(map(tuple, M[:, [1, 2]]))))
np.savez(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/public/issa/issa.npz", spectra=S, meta=M)
