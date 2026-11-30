"""10 nm i1Pro readings -> 5 nm: linear vs cubic (not-a-knot) and PCHIP; film-layer exposure difference in stops (rms, max)
over 5 films, D65 and the measured GE bulb. usage: interp10.py <cgats>..."""
import sys, re, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from scipy.interpolate import CubicSpline, PchipInterpolator
from spektrafilm.profiles.io import load_profile
WL = np.arange(380, 781, 5.0); sh = colour.SpectralShape(380, 780, 5); D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values
gt = open("data/illuminants/GE_tungsten_2580K.cgats.txt").read()
GE = np.interp(WL, [float(h[2:]) for h in gt.split("BEGIN_DATA_FORMAT")[1].split()[2:38]], [float(x) for x in gt.split("BEGIN_DATA")[2].split()[2:38]])
SF = [10 ** np.nan_to_num(np.asarray(load_profile(f).data.log_sensitivity, float), nan=-10) for f in
      ["kodak_portra_400_datasheet", "kodak_gold_200_datasheet", "kodak_vision3_500t", "kodak_vision3_250d_5207", "fujifilm_velvia_50"]]
for path in sys.argv[1:]:
    t = open(path, errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
    body = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
    cols = [(i, float(re.sub(r"\D", "", h))) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
    w = np.array([c[1] for c in cols]); R = np.array([[float(r.split()[i]) for i, _ in cols] for r in body]); R = R / 100 if R.max() > 2 else R
    m = (WL >= w[0]) & (WL <= w[-1])
    lin = np.array([np.interp(WL[m], w, r) for r in R])
    out = []
    for nm, f in (("cubic", lambda r: CubicSpline(w, r)(WL[m])), ("pchip", lambda r: PchipInterpolator(w, r)(WL[m]))):
        alt = np.clip(np.array([f(r) for r in R]), 1e-6, None)
        e = np.concatenate([np.log2(((alt * L[m]) @ S[m]) / ((lin * L[m]) @ S[m])).ravel() for S in SF for L in (D65, GE)])
        out.append(f"{nm}: rms {np.sqrt((e**2).mean()):.4f}, max {np.abs(e).max():.4f} stops; max dR {np.abs(alt-lin).max():.4f}")
    print(f"{path.split('/')[-1]}: {len(R)} spectra, step {np.diff(w).min():.0f} nm, {w[0]:.0f}-{w[-1]:.0f} | " + " | ".join(out))
