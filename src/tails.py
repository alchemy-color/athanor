"""Long-wavelength tail completion for truncated spectra (Athanor 2026 beta 2).
Spectra measured only to a cut wavelength (i1Pro charts: 730 nm; ISSA: 700 or 740 nm) were extended flat in beta 1.
Here the missing tail is taken from real materials: the k nearest full-range library spectra (Morimoto natural objects,
NIST skin, RAW-to-ACES training spectra, CIE 2017 samples; all measured to 780 nm or beyond), matched on the shape of the
last 150 nm before the cut, each neighbour's tail expressed as a ratio to its own value at the cut, then scaled to the
spectrum's value at the cut (continuous at the cut by construction).
usage: tails.py --cv   (held-out test on the library: complete beyond 700 and 730 nm, rms vs the flat extension)"""
import os, sys, gzip, csv, numpy as np, colour
WL = np.arange(380, 781, 5.0); WK = os.environ.get("SPEKTRA_WORK", os.path.expanduser("~/SpektraWork"))

def library():
    out = []
    rows = list(csv.reader(open(f"{WK}/upsampler/public/morimoto_Reflectance_v1-2.csv", encoding="utf-8-sig")))
    M = np.array([[float(v) for v in r[4:85]] for r in rows[1:] if r and r[0].strip()])
    out.append(M[~morimoto_truncated(M)])   # 25 Morimoto records end at 730 nm (zeros beyond): not tail references
    out.append(np.load(f"{WK}/upsampler/public/public_spectra.npz")["skin_nist"])
    from colour.characterisation import aces_it
    t = aces_it.read_training_data_rawtoaces_v1(); out.append(np.array([np.interp(WL, t.wavelengths, t.values[:, k]) for k in range(t.values.shape[1])]))
    L = [l.split(",") for l in gzip.open(os.path.dirname(colour.__file__) + "/quality/datasets/tcs_cfi2017_5_nm.csv.gz", "rt").read().strip().split("\n")]
    a = np.array([[float(v) for v in l] for l in L]); out.append(np.array([np.interp(WL, a[:, 0], a[:, k]) for k in range(1, a.shape[1])]))
    S = np.clip(np.vstack(out), 1e-4, None); return S[np.isfinite(S).all(1)]

LIB = None
def morimoto_truncated(M): return (M[:, 71:] <= 1e-6).all(1) & (M[:, 70] > 1e-3)   # measured to 730 nm only, stored as 0 beyond

def fix_morimoto(M):
    """Complete the Morimoto records measured only to 730 nm (stored as zeros beyond) like the charts."""
    M = np.array(M, float); b = morimoto_truncated(M)
    if b.any(): M[b] = complete_charts(M[b], 730)
    return M
ALPHA = float(os.environ.get('TAIL_ALPHA', '0.5'))
def complete(S, cut, k=30, alpha=None):
    """S: (n, 81) spectra on WL, valid up to `cut` nm (scalar or per-spectrum array); returns completed copies."""
    global LIB
    if LIB is None: LIB = library()
    S = np.array(S, float); cut = np.broadcast_to(np.asarray(cut, float), (len(S),)).copy()
    for c in np.unique(cut):
        if c >= WL[-1]: continue
        rows = np.where(cut == c)[0]; ic = int(np.argmin(np.abs(WL - c))); win = slice(max(0, ic - 30), ic + 1)
        f = lambda X: np.log(np.clip(X[:, win], 1e-4, None)) - np.log(np.clip(X[:, ic:ic + 1], 1e-4, None))   # shape before the cut, relative to the cut value
        Fl, Fs = f(LIB), f(S[rows]); ratio = np.clip(LIB[:, ic + 1:], 1e-4, None) / np.clip(LIB[:, ic:ic + 1], 1e-4, None)
        d = ((Fs[:, None, :] - Fl[None, :, :]) ** 2).mean(-1); nn = np.argsort(d, 1)[:, :k]; w = np.exp(-d[np.arange(len(rows))[:, None], nn] / (np.median(d[np.arange(len(rows))[:, None], nn], 1, keepdims=True) + 1e-9))
        w /= w.sum(1, keepdims=True); tail = np.exp((w[..., None] * np.log(ratio[nn])).sum(1))   # geometric mean of the neighbours' tail ratios
        a = ALPHA if alpha is None else alpha; S[rows, ic + 1:] = S[rows, ic:ic + 1] * tail ** a   # shrink toward flat (a < 1), chosen by held-out test
    return S

if __name__ == "__main__" and "--cv" in sys.argv:
  L = library(); rng = np.random.default_rng(0); fold = rng.permutation(len(L)) % 5
  for ALPHA in (0.0, 0.25, 0.5, 0.75, 1.0):
    print("alpha", ALPHA)
    for c in (700, 730, 740):
        ic = int(np.argmin(np.abs(WL - c))); e_new, e_flat = [], []
        for k in range(5):
            LIB = L[fold != k]; T = L[fold == k]; P = complete(np.where(WL[None] <= c, T, np.nan), c)
            e_new.append(((P[:, ic + 1:] - T[:, ic + 1:]) ** 2).mean(1)); e_flat.append(((T[:, ic:ic + 1] - T[:, ic + 1:]) ** 2).mean(1))
        en, ef = np.sqrt(np.concatenate(e_new)), np.sqrt(np.concatenate(e_flat))
        print(f"cut {c} nm: tail rms reflectance, completion {en.mean():.4f} (median {np.median(en):.4f})  flat extension {ef.mean():.4f} (median {np.median(ef):.4f})  n={len(en)}")

# ---- final completion used by beta 2 (chosen by the held-out tests above and in FINDINGS 2026-11-30):
#      charts cut at 730 nm: ridge regression on the whole library (lam 1; mean tail rms 0.042 vs 0.048 flat);
#      ISSA skin cut at 700 / 740 nm: ridge regression on NIST skin (lam 0.01; 0.0035 / 0.0018 vs 0.0108 / 0.0077 flat).
def _ridge(lib, c, lam):
    ic = int(np.argmin(np.abs(WL - c)))
    X = lambda S: np.hstack([S[:, ic - 30:ic + 1] / np.clip(S[:, ic:ic + 1], 1e-4, None) - 1, np.ones((len(S), 1))])
    Y = lib[:, ic + 1:] / lib[:, ic:ic + 1] - 1; Xl = X(lib); B = np.linalg.solve(Xl.T @ Xl + lam * np.eye(Xl.shape[1]), Xl.T @ Y)
    return lambda S: np.hstack([S[:, :ic + 1], np.clip(S[:, ic:ic + 1] * (1 + X(S) @ B), 0, None)])

def complete_charts(S, cut=730): return _ridge(library(), cut, 1.0)(np.asarray(S, float))

def complete_skin(S, cuts):
    lib = np.clip(np.load(f"{WK}/upsampler/public/public_spectra.npz")["skin_nist"], 1e-4, None); S = np.array(S, float); cuts = np.asarray(cuts, float)
    for c in np.unique(cuts):
        if c >= WL[-1]: continue
        r = cuts == c; S[r] = _ridge(lib, c, 0.01)(S[r])
    return S
