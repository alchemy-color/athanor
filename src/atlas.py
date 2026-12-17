"""Diagnostic sheets for a reflectance upsampling table, after the layout of Arctic's film atlas and characterization sheets
(pixls.us, "spektrafilm tech discussions"); our own implementation.

usage: atlas.py film <table> <film profile> <relight D55|A|GE> <out.jpg>
       atlas.py char <table> <out.jpg>
  <table>: athanor2027 | athanor2026beta2_1 | arctic2026beta04 | hanatos2026   (read from $SPEKTRA_LUTS)
env: SPEKTRA_LUTS (spektrafilm's spectral_upsampling folder), SPEKTRA_WORK (for upsampler/public data), GE_SPECTRUM.

Definitions (all maps on a regular CIE 1931 xy grid, 0.0025 step, inside the spectral locus; all tables are read at D65 scene
chromaticities, Hanatos 2026 included: the vkdt 2026 table is a reflectance table for D65):
- R: the table's spectrum at the cell, scaled to unit luminance (Y = 1 under D65).
- E_k: film layer k exposure of R under the relight light L, relative to a perfect white (log2 E = 0 at white).
- colour part: E_c = M . XYZ_L(R), M the 3x3 least-squares fit of the layer sensitivities x L onto the CIE CMFs x L;
  LUT part: E_l = E - E_c (what the spectrum's shape adds beyond its colour); LUT share = E_l / E.
- film stretch = || grad log2 E || over the three layers, stops per 0.01 xy; LUT stretch = || grad E_l / (E ln 2) ||.
- spectral twin = || grad (I - C+C) R || / ||R|| per 0.01 xy (C: CMFs under D65): change of the metameric-black part.
- kinks = || grad LUT stretch || per (0.01 xy)^2. R = 0 bands: bands with R below 1e-6 of the cell's peak.
- d = distance from the D65 white as a fraction of the distance to the locus along the same ray; inner = inside the sRGB triangle.
"""
import os, sys, csv, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.colors import LogNorm, TwoSlopeNorm
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import map_coordinates
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.gamut_compression import _ray_polygon_distance, spectral_locus_xy
from spektrafilm.profiles.io import load_profile
from spektrafilm.model.illuminants import standard_illuminant

LU = os.environ.get("SPEKTRA_LUTS", "luts"); WK = os.environ.get("SPEKTRA_WORK", ".")
WL = np.arange(380, 781, 5.0); SH = colour.SpectralShape(380, 780, 5)
CMF = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(SH).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(SH).values; D55 = np.asarray(standard_illuminant("D55")[:], float)
W = np.array([0.31271, 0.32902]); LOC = spectral_locus_xy(); LPATH = Path(LOC)
P2020 = np.array([[0.708, 0.292], [0.170, 0.797], [0.131, 0.046]]); P709 = np.array([[0.64, 0.33], [0.30, 0.60], [0.15, 0.06]])
NAMES = {"athanor2027": "Athanor 2027", "athanor2026beta2_1": "Athanor 2026 beta 2.1", "athanor2026beta2": "Athanor 2026 beta 2", "athanor2026beta1": "Athanor 2026 beta 1", "arctic2026beta04": "Arctic 2026 beta 04", "hanatos2026": "Hanatos 2026"}

def light(name):
    if name == "D55": return D55
    if name == "A": return colour.SDS_ILLUMINANTS["A"].copy().align(SH).values
    t = open(os.environ.get("GE_SPECTRUM", "data/illuminants/GE_tungsten_2580K.cgats.txt")).read()
    w = [float(h[2:]) for h in t.split("BEGIN_DATA_FORMAT")[1].split()[2:38]]; v = [float(x) for x in t.split("BEGIN_DATA")[2].split()[2:38]]
    return np.interp(WL, w, v)

ADAPT = {"on": False}
SC = {"E": None}   # scene illuminant of the characterization (D65; Hanatos: its own D55 white)   # Hanatos: indexed with a D55 white; lookups adapt D65 scene chromaticities to D55 (Bradford), as spektrafilm does
def table(tid):
    ADAPT["on"] = False   # Hanatos 2026: the vkdt 2026 table is a reflectance table for D65: T x D65 has the cell's chromaticity (in-locus mean |dxy| 0.005; as an emission table read with D55 it is off by 0.02). Until 2026-12-18 it was read here as an emission table, like the 2025 table.
    if tid == "hanatos2026": return np.load(f"{LU}/hanatos2026vkdt_irradiance_xy_tc.npy").astype(float)
    return np.load(f"{LU}/{tid}_reflectance_xy_tc.npy").astype(float)

def adapt_xy(xy):
    w65 = colour.xy_to_XYZ(W); w55 = colour.xy_to_XYZ(colour.temperature.CCT_to_xy_CIE_D(5503 * 1.4388 / 1.4380))
    X = colour.xy_to_XYZ(xy.reshape(-1, 2)); Xa = colour.adaptation.chromatic_adaptation_VonKries(X, w65, w55, transform="Bradford")
    return (Xa[:, :2] / Xa.sum(1, keepdims=True)).reshape(xy.shape)

def grid(step=0.0025):
    xs = np.arange(0.0, 0.74 + 1e-9, step); ys = np.arange(0.0, 0.84 + 1e-9, step); X, Y = np.meshgrid(xs, ys)
    xy = np.stack([X, Y], -1); inside = LPATH.contains_points(xy.reshape(-1, 2)).reshape(X.shape)
    return xs, ys, xy, inside

def sample(T, xy):
    n = T.shape[0]; g = np.linspace(0, 1, n); I = RegularGridInterpolator((g, g), T, bounds_error=False, fill_value=None)
    if ADAPT["on"]: xy = adapt_xy(xy)
    tc = np.clip(su._tri2quad(xy.reshape(-1, 2)), 0, 1); return I(tc).reshape(xy.shape[:-1] + (T.shape[-1],))

def unit(R):   # luminance 1 under the scene light SC
    Y = (R * SC["E"]) @ CMF[:, 1] / (SC["E"] @ CMF[:, 1]); return R / np.where(np.abs(Y) > 1e-9, Y, np.nan)[..., None]

def dfrac(xy):
    v = xy.reshape(-1, 2) - W; r = np.linalg.norm(v, axis=1); dirn = v / np.fmax(r, 1e-12)[:, None]
    with np.errstate(all="ignore"): b = _ray_polygon_distance(W, dirn, LOC)
    return (r / np.fmax(b, 1e-12)).reshape(xy.shape[:-1]), np.degrees(np.arctan2(v[:, 1], v[:, 0])).reshape(xy.shape[:-1]) % 360

def inside_tri(xy, P): return Path(P).contains_points(xy.reshape(-1, 2)).reshape(xy.shape[:-1])

ND = 240   # display: the table's own square tc coordinates (as Arctic's sheets), maps resampled from the xy grid
def to_disp(Z, xs, ys):
    g = (np.arange(ND) + 0.5) / ND; tc = np.stack(np.meshgrid(g, g, indexing="xy"), -1)   # [row=tc1, col=tc0]
    xy = su._quad2tri(tc.reshape(-1, 2)).reshape(ND, ND, 2); ok = LPATH.contains_points(xy.reshape(-1, 2)).reshape(ND, ND)
    st = xs[1] - xs[0]; co = [(xy[..., 1] - ys[0]) / st, (xy[..., 0] - xs[0]) / st]
    if Z.ndim == 3: out = np.stack([map_coordinates(np.nan_to_num(Z[..., k], nan=0.0), co, order=1) for k in range(Z.shape[-1])], -1)
    else:
        nanm = map_coordinates(np.isnan(Z).astype(float), co, order=1) > 0.5; out = map_coordinates(np.nan_to_num(Z, nan=0.0), co, order=1); out[nanm] = np.nan
    if out.ndim == 2: out[~ok] = np.nan
    return out, ok

def xy2disp(P):
    tc = su._tri2quad(np.asarray(P, float).reshape(-1, 2)); return tc[:, 0] * ND - 0.5, tc[:, 1] * ND - 0.5

def outlines(ax, xs=None, ys=None):
    for P in (P2020, P709):
        c = np.vstack([P, P[:1]]); dense = np.vstack([np.linspace(c[i], c[i + 1], 60) for i in range(3)]); u, v = xy2disp(dense)
        ax.plot(u, v, ":", color="w", lw=0.6, alpha=0.8)

def show(ax, Z, mask, xs, ys, title, cmap="magma", norm=None, cb=True, contours=None, fig=None):
    Zm, ok = to_disp(np.where(mask, Z, np.nan), xs, ys); im = ax.imshow(Zm, origin="lower", cmap=cmap, norm=norm, interpolation="nearest")
    if contours is not None: ax.contour(Zm, levels=contours, colors="k", linewidths=0.25, alpha=0.5)
    outlines(ax); ax.set_title(title, fontsize=7); ax.set_xticks([]); ax.set_yticks([]); ax.set_facecolor("black" if cmap in ("magma", "inferno") else "white")
    ax.set_xlim(0, ND); ax.set_ylim(0, ND)
    if cb and fig is not None: fig.colorbar(im, ax=ax, fraction=0.04, pad=0.01)
    return im

def grad(Z, step):   # per 0.01 xy, returns (gy, gx)
    gy, gx = np.gradient(Z, step); return gy * 0.01, gx * 0.01

def p99(v): v = v[np.isfinite(v)]; return float(np.percentile(v, 99)) if v.size else float("nan")

# ---------------------------------------------------------------------------------------------------------- film atlas
def film_sheet(tid, film, relight, out):
    SC["E"] = D65; T = table(tid); L = light(relight); xs, ys, xy, ins = grid(); step = xs[1] - xs[0]
    R = unit(sample(T, xy)); R[~ins] = np.nan
    S = 10 ** np.nan_to_num(np.asarray(load_profile(film).data.log_sensitivity, float), nan=-10)   # (81, 3) R G B
    SL = S * L[:, None]; white = L @ S; E = (R @ SL) / white
    CL = CMF * L[:, None]; M = np.linalg.lstsq(CL, SL, rcond=None)[0]; Ec = (R @ CL @ M) / white; El = E - Ec
    lE = np.log2(np.fmax(E, 1e-9)); share = El / E
    d, hue = dfrac(xy); inner = inside_tri(xy, P709) & ins
    gl = [grad(lE[..., k], step) for k in range(3)]; film_st = np.sqrt(sum(a ** 2 + b ** 2 for a, b in gl))
    lut_k = []
    for k in range(3):
        gy, gx = grad(El[..., k], step); lut_k.append(np.hypot(gy, gx) / (E[..., k] * np.log(2)))
    col_k = []
    for k in range(3):
        gy, gx = grad(Ec[..., k], step); col_k.append(np.hypot(gy, gx) / (E[..., k] * np.log(2)))
    lut_st = np.sqrt(sum(v ** 2 for v in lut_k)); col_st = np.sqrt(sum(v ** 2 for v in col_k))
    C = (CMF * D65[:, None]).T; Pn = np.eye(81) - np.linalg.pinv(C) @ C; F = R @ Pn.T
    gF = np.gradient(F, step, axis=(0, 1)); twin = np.sqrt((gF[0] ** 2 + gF[1] ** 2).sum(-1)) * 0.01 / np.linalg.norm(R, axis=-1)
    ky, kx = grad(lut_st, step); kink = np.hypot(ky, kx)
    pk = np.nanmax(R, -1); zb = np.sum(R < 1e-6 * pk[..., None], -1).astype(float); zb[~ins] = np.nan
    # path skin -> vegetation -> green, rings
    skin_xy, veg_xy = path_anchors()
    u = veg_xy - skin_xy; s = np.linspace(-0.3, 3.0, 400); pts = skin_xy + s[:, None] * u
    dp, _ = dfrac(pts[None])[0], None; keep = (dp[0] < 0.97) & LPATH.contains_points(pts); s, pts = s[keep], pts[keep]
    def along(Z, P): return map_coordinates(np.nan_to_num(Z), [(P[:, 1] - ys[0]) / step, (P[:, 0] - xs[0]) / step], order=1)
    hues = np.arange(0, 360, 1.0); dirn = np.stack([np.cos(np.radians(hues)), np.sin(np.radians(hues))], 1)
    with np.errstate(all="ignore"): bnd = _ray_polygon_distance(W, dirn, LOC)
    rings = {dd: W + (dd * bnd)[:, None] * dirn for dd in (0.2, 0.4, 0.6, 0.8)}
    # ray max of LUT stretch per hue (inside d < 0.98), median over hues
    ray = [np.nanmax(along(lut_st, W + np.outer(np.linspace(0.02, 0.98, 60) * b_, dv))) for b_, dv in zip(bnd, dirn)]
    # metrics
    pS, pL = along(film_st, pts), along(lut_st, pts)
    m = {"stretch inner p99": p99(film_st[inner]), "LUT inner p99": p99(lut_st[inner]), "LUT p99 d<0.75": p99(lut_st[ins & (d < 0.75)]),
         "LUT ray max (median hue)": float(np.median(ray)), "path stretch peak": float(pS.max()), "path LUT peak": float(pL.max()),
         "path LUT peak at s": float(s[np.argmax(pL)]), "kink inner p99": p99(kink[inner]), "spec inner p99": p99(twin[inner]),
         "cells with R=0": float(np.nanmean(zb[ins] > 0))}
    # figure
    fig = plt.figure(figsize=(25, 20)); gs = fig.add_gridspec(4, 5, hspace=0.16, wspace=0.12, top=0.94, bottom=0.04, left=0.03, right=0.98)
    A = lambda r, c: fig.add_subplot(gs[r, c])
    lo, hi = np.nanpercentile(lE[ins], 1, axis=0), np.nanpercentile(lE[ins], 99, axis=0)
    view = np.clip((lE - lo) / (hi - lo), 0, 1); vd, ok = to_disp(view, xs, ys); vd[~ok] = 1
    ax = A(0, 0); ax.imshow(vd, origin="lower"); outlines(ax); ax.set_title("the film's view: red, green, blue layer log E as RGB (1-99 % each)", fontsize=7); ax.set_xticks([]); ax.set_yticks([])
    for k, nm in enumerate(("red", "green", "blue")):
        Z = lE[..., k]; lv = np.arange(np.floor(np.nanmin(Z[ins])), np.ceil(np.nanmax(Z[ins])) + 0.01, 0.25)
        show(A(0, 1 + k), Z, ins, xs, ys, f"log2 E {nm} layer, lines every 1/4 stop", cmap="viridis", contours=lv, fig=fig)
    LN = LogNorm(1e-2, 3)
    show(A(0, 4), film_st, ins, xs, ys, f"film stretch ||grad log2 E|| (stops per 0.01 xy); inner p99 {m['stretch inner p99']:.3f}", norm=LN, fig=fig)
    SN = TwoSlopeNorm(0, -0.6, 0.6)
    for k, nm in enumerate(("red", "green", "blue")):
        show(A(1, k), share[..., k], ins, xs, ys, f"LUT share of the {nm} exposure E_lut/E, lines every 2 %", cmap="RdBu_r", norm=SN, contours=np.arange(-0.6, 0.61, 0.02), fig=fig)
    show(A(1, 3), lut_st, ins, xs, ys, f"LUT stretch: the LUT's part of grad log2 E; inner p99 {m['LUT inner p99']:.3f}", norm=LN, fig=fig)
    show(A(1, 4), twin, ins, xs, ys, "spectral twin ||grad (I - C+C) R|| / ||R|| per 0.01 xy", norm=LogNorm(1e-2, 3), fig=fig)
    for k, nm in enumerate(("red", "green", "blue")):
        show(A(2, k), lut_k[k], ins, xs, ys, f"LUT stretch, {nm} layer (stops per 0.01 xy)", norm=LN, fig=fig)
    ax = A(2, 3); show(ax, kink, ins, xs, ys, "kinks ||grad LUT stretch|| (stops per (0.01 xy)^2); cyan: onset of R = 0 bands", norm=LN, fig=fig)
    ax.contour(to_disp(np.where(ins, (zb > 0).astype(float), np.nan), xs, ys)[0], levels=[0.5], colors="c", linewidths=0.6)
    show(A(2, 4), zb, ins, xs, ys, f"bands at R = 0 ({100 * m['cells with R=0']:.0f} % of cells)", cmap="cividis", norm=matplotlib.colors.Normalize(0, 20), fig=fig)
    col = ["#c0392b", "#2e7d32", "#1f5fae"]
    p0, p1, p2 = A(3, 0), A(3, 1), A(3, 2)
    for k in range(3): p0.plot(s, along(lE[..., k], pts), color=col[k], lw=1.4, label=("red", "green", "blue")[k]); p0.plot(s, along(np.log2(np.fmax(Ec[..., k], 1e-9)), pts), "--", color=col[k], lw=0.9)
    p0.set_title("log2 E along skin (0) -> vegetation (1) -> green; dashed = colour part only", fontsize=7); p0.legend(fontsize=6)
    for k in range(3): p1.plot(s, along(share[..., k], pts), color=col[k], lw=1.4)
    p1.set_title("LUT share of each exposure along the path", fontsize=7)
    for k in range(3): p2.plot(s, along(lut_k[k], pts), color=col[k], lw=1, label=f"LUT, {('red', 'green', 'blue')[k]}")
    p2.plot(s, pS, "k", lw=1.8, label="film stretch"); p2.plot(s, along(col_st, pts), ":", color="grey", label="colour part"); p2.plot(s, pL, "--", color="k", lw=1, label="LUT part")
    p2.set_title("stretch along the path (stops per 0.01 xy)", fontsize=7); p2.legend(fontsize=6)
    for ax_ in (p0, p1, p2):
        ax_.axvline(0, color="#d08a3c", lw=0.8); ax_.axvline(1, color="#2e7d32", lw=0.8); ax_.set_xlabel("s", fontsize=7); ax_.tick_params(labelsize=6); ax_.grid(alpha=0.3)
    hs = {"skin": np.degrees(np.arctan2(*(skin_xy - W)[::-1])) % 360, "vegetation": np.degrees(np.arctan2(*(veg_xy - W)[::-1])) % 360,
          "blue": np.degrees(np.arctan2(*(P709[2] - W)[::-1])) % 360}
    rc = {0.2: "#20124d", 0.4: "#7b2d8e", 0.6: "#d0587e", 0.8: "#f2b134"}
    ax = A(3, 3)
    for dd, P in rings.items(): ax.plot(hues, along(lut_st, P), color=rc[dd], lw=1, label=f"d = {dd}")
    ax.set_yscale("log"); ax.set_title("LUT stretch around rings of constant saturation d (fraction of the way to the locus)", fontsize=7); ax.legend(fontsize=6)
    ax2 = A(3, 4)
    for dd, ls in ((0.2, "-"), (0.6, "--")):
        for k in range(3): ax2.plot(hues, along(share[..., k], rings[dd]), ls, color=col[k], lw=1, label=f"{('red', 'green', 'blue')[k]}, d = {dd}")
    ax2.set_ylim(-0.6, 1.2); ax2.set_title("LUT share of each exposure around the rings (solid d 0.2, dashed d 0.6)", fontsize=7); ax2.legend(fontsize=5, ncol=2)
    for ax_ in (ax, ax2):
        for nm, h in hs.items(): ax_.axvline(h, color="grey", lw=0.6, ls=":"); ax_.text(h, ax_.get_ylim()[1], nm, fontsize=5, va="top")
        ax_.set_xlabel("hue angle around white (deg)", fontsize=7); ax_.tick_params(labelsize=6); ax_.grid(alpha=0.3)
    hdr = "   ".join(f"{k} {v:.3g}" if "cells" not in k else f"{k} {v:.2f}" for k, v in m.items())
    fig.suptitle(f"film atlas of {NAMES.get(tid, tid)}: {film}, {relight} relight - per layer E = colour part M.xyz + the LUT's part\n{hdr}   (inner = sRGB triangle)", fontsize=11, y=0.985)
    fig.savefig(out, dpi=80, bbox_inches="tight", pil_kwargs={"quality": 85}); plt.close(fig)
    return m

def path_anchors():
    zi = np.load(f"{WK}/upsampler/public/issa/issa.npz", allow_pickle=True)["spectra"]
    def mxy(S): X = (np.clip(S, 0, None) * D65) @ CMF; X = X.sum(0); return X[:2] / X.sum()
    return mxy(zi), mxy(morimoto("leaf"))

def morimoto(cat=None):
    rows = list(csv.reader(open(f"{WK}/upsampler/public/morimoto_Reflectance_v1-2.csv", encoding="utf-8-sig")))
    out = [np.array([float(v) for v in r[4:85]]) for r in rows[1:] if r and r[0].strip() and (cat is None or r[0].strip() == cat)]
    return np.clip(np.array(out), 0, None)

# ------------------------------------------------------------------------------------------------- characterization sheet
def recover(T, S):   # measured spectra -> the table's spectrum at their scene-light chromaticity, at the same XYZ sum
    X = (S * SC["E"]) @ CMF; xy = X[:, :2] / X.sum(1, keepdims=True); R = sample(T, xy[None])[0]
    XR = (R * SC["E"]) @ CMF; return R * (X.sum(1) / np.fmax(XR.sum(1), 1e-12))[:, None]

def char_sheet(tid, out):
    T = table(tid); ADAPT["on"] = False; SC["E"] = D65
    wD65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
    xs, ys, xy, ins = grid(0.004); step = xs[1] - xs[0]
    Rraw = sample(T, xy); R = unit(Rraw); R[~ins] = np.nan; d, hue = dfrac(xy)
    Xr = (R * SC["E"]) @ CMF; xyr = Xr[..., :2] / Xr.sum(-1, keepdims=True); dxy = np.linalg.norm(xyr - xy, axis=-1); dxy[~ins] = np.nan
    Xt = colour.xyY_to_XYZ(np.concatenate([xy, np.full(xy.shape[:-1] + (1,), 0.5)], -1)); Xr2 = Xr / np.fmax(Xr[..., 1:2], 1e-12) * 0.5
    dE = colour.delta_E(colour.XYZ_to_Lab(Xt, wD65), colour.XYZ_to_Lab(Xr2, wD65), method="CIE 2000"); dE[~ins] = np.nan
    fig = plt.figure(figsize=(24, 21)); gs = fig.add_gridspec(4, 4, hspace=0.32, wspace=0.22, top=0.95, bottom=0.04, left=0.04, right=0.98); A = lambda r, c: fig.add_subplot(gs[r, c])
    pal = plt.cm.tab10.colors
    for c, (nm, S) in enumerate((("Forest (Morimoto leaves, full-range records)", morimoto("leaf")), ("Skin (ISSA, held-out subjects; records end at 700 or 740 nm, drawn flat beyond)", issa_test(60)))):
        S = S[S[:, WL > 740].max(1) > 0]   # 25 Morimoto records end at 730 nm and are stored as zero beyond it
        ax = A(0, c); Rc = recover(T, S); idx = np.linspace(0, len(S) - 1, min(len(S), 40)).astype(int)
        for i in idx: ax.plot(WL, S[i], color="0.8", lw=0.6)
        ax.plot(WL, S.mean(0), "k", lw=2, label="measured (mean)"); ax.plot(WL, Rc.mean(0), color=pal[0], lw=2, label="recovered (LUT, mean)")
        for j, i in enumerate(idx[:5]): ax.plot(WL, Rc[i], color=pal[j + 1], lw=0.9)
        ax.set_title(f"{nm}\nmeasured vs recovered reflectance", fontsize=8); ax.set_xlabel("wavelength (nm)", fontsize=8); ax.legend(fontsize=7)
    rgb = np.clip(colour.XYZ_to_sRGB(np.nan_to_num(Xr2), illuminant=wD65), 0, 1); rd, ok = to_disp(rgb, xs, ys); rd[~ok] = 0.15
    ax = A(0, 2); ax.imshow(rd, origin="lower"); outlines(ax); ax.set_xticks([]); ax.set_yticks([])
    hb = np.arange(0, 360, 45.0); dv = np.stack([np.cos(np.radians(hb)), np.sin(np.radians(hb))], 1)
    with np.errstate(all="ignore"): bb = _ray_polygon_distance(W, dv, LOC)
    bp = W + (0.95 * bb)[:, None] * dv; ax.scatter(*xy2disp(bp), marker="x", c=[pal[i % 10] for i in range(8)], s=40)
    ax.set_title("Recovered LUT colour (sRGB); x = boundary samples (d 0.95)", fontsize=9)
    ax = A(0, 3); Rb = unit(sample(T, bp[None])[0])
    for i in range(8): ax.plot(WL, Rb[i], color=pal[i % 10], lw=1.2)
    ax.axhline(1, color="grey", ls="--", lw=0.6); ax.set_title("Reflectances around the gamut boundary (8 hues, unit luminance)", fontsize=9); ax.set_xlabel("wavelength (nm)", fontsize=8)
    uv = np.nansum((R * SC["E"])[..., (WL >= 380) & (WL <= 410)], -1) * 5 / 100; nir = np.nansum((R * SC["E"])[..., WL >= 700], -1) * 5 / 100
    show(A(1, 0), uv, ins, xs, ys, "UV-tail reflected energy  sum R_unit E (380-410 nm, scene light)", cmap="Purples", fig=fig)
    show(A(1, 1), nir, ins, xs, ys, "NIR-tail reflected energy  sum R_unit E (700-780 nm, scene light; tables end at 780 nm)", cmap="Reds", fig=fig)
    show(A(1, 2), dxy, ins, xs, ys, f"Chromaticity error |dxy| on a 0.004 xy lattice, cubic lookup (median {np.nanmedian(dxy):.1e}, mean {np.nanmean(dxy):.1e})", cmap="inferno", norm=matplotlib.colors.Normalize(0, 0.02), fig=fig)
    show(A(1, 3), dE, ins, xs, ys, f"CIELAB dE00 of recovered colour (median {np.nanmedian(dE):.2f}, mean {np.nanmean(dE):.2f})", cmap="inferno", norm=matplotlib.colors.Normalize(0, 10), fig=fig)
    ax = A(2, 0); Rw = unit(sample(T, W[None, None])[0])[0]
    for k, (P, cc) in enumerate(zip(P2020, ("r", "g", "b"))):
        dv_ = (P - W) / np.linalg.norm(P - W); seg = W + np.linspace(0.005, 0.02, 4)[:, None] * dv_
        for j, Rs in enumerate(unit(sample(T, seg[None])[0])): ax.plot(WL, Rs, color=cc, lw=0.6 + 0.3 * j, alpha=0.5 + 0.15 * j)
    ax.plot(WL, Rw, "k", lw=2, label="white cell"); ax.set_title("White vicinity: white and segments towards Rec.2020 R / G / B (0.005-0.02 xy)", fontsize=9); ax.legend(fontsize=7)
    ax = A(2, 1)
    for P, ls, lab in ((P2020, "-", "Rec.2020"), (P709, "--", "sRGB")):
        Rp = unit(sample(T, P[None])[0])
        for k, cc in enumerate(("r", "g", "b")): ax.plot(WL, Rp[k], ls, color=cc, lw=1.3, label=f"{('red', 'green', 'blue')[k]} ({lab})")
    ax.axhline(1, color="grey", ls=":", lw=0.6); ax.legend(fontsize=6, ncol=2); ax.set_title("Saturated primary reflectances (unit luminance)", fontsize=9)
    peak = np.nanmax(R, -1) * 0.184; peak[~ins] = np.nan
    show(A(2, 2), peak, ins, xs, ys, "Peak reflectance at mid-grey luminance (Y = 0.184); > 1 is not a physical reflectance", cmap="RdBu_r", norm=TwoSlopeNorm(1, 0, max(2, np.nanpercentile(peak, 99))), fig=fig)
    ax = A(2, 3); dist = np.linalg.norm(xy - W, axis=-1); ax.scatter(dist[ins], dxy[ins], s=1, alpha=0.4); ax.set_xlim(0, 0.35); ax.set_title("Chromaticity error vs colour saturation (xy distance from white)", fontsize=9); ax.set_xlabel("saturation", fontsize=8)
    if tid.startswith("athanor"):
        wmap = prior_maps(xy, ins)
        show(A(3, 0), wmap[0], ins, xs, ys, "Training data near each cell (beta sets): skin - vegetation share of the 80 nearest spectra (%)", cmap="RdBu_r", norm=TwoSlopeNorm(0, -100, 100), fig=fig)
        show(A(3, 1), wmap[1], ins, xs, ys, "Training data near each cell (beta sets): natural - chart share of the 80 nearest spectra (%)", cmap="RdBu_r", norm=TwoSlopeNorm(0, -100, 100), fig=fig)
    else:
        for c in (0, 1):
            ax = A(3, c); ax.axis("off"); ax.text(0.5, 0.5, "prior-weight maps: not available for this table\n(its training data and weights are not published)", ha="center", va="center", fontsize=9)
    srcs = sources(); a1, a2 = A(3, 2), A(3, 3)
    for j, (nm, S) in enumerate(srcs.items()):
        S = S[(S @ CMF[:, 1]) > 0]; X = (S * SC["E"]) @ CMF; xym = X[:, :2] / X.sum(1, keepdims=True); Rc = recover(T, S)
        Su = S / X.sum(1, keepdims=True); Ru = Rc / X.sum(1, keepdims=True); rms = np.sqrt(((Ru - Su) ** 2).mean(1)) / np.fmax(Su.mean(1), 1e-9)
        Xc = (Rc * SC["E"]) @ CMF; e = np.linalg.norm(Xc[:, :2] / Xc.sum(1, keepdims=True) - xym, axis=1); sat = np.linalg.norm(xym - W, axis=1)
        a1.scatter(sat, rms, s=3, alpha=0.5, color=pal[j], label=f"{nm} (n={len(S)})"); a2.scatter(sat, e, s=3, alpha=0.5, color=pal[j], label=f"{nm} (n={len(S)})")
    a1.set_title("Per-spectrum RMS reflectance error by source (relative, brightness factored out)", fontsize=9); a1.set_ylim(0, 0.6)
    a2.set_title("Per-spectrum chromaticity error |dxy| by source", fontsize=9)
    for a in (a1, a2): a.set_xlim(0, 0.35); a.set_xlabel("saturation (xy distance from white)", fontsize=8); a.legend(fontsize=6); a.grid(alpha=0.3)
    fig.suptitle(f"{NAMES.get(tid, tid)} spectral-upsampling table - characterization: reflectance recovered under a D65 scene white (380-780 nm)", fontsize=13, y=0.985)
    fig.savefig(out, dpi=80, bbox_inches="tight", pil_kwargs={"quality": 85}); plt.close(fig)

def issa_test(n):
    zi = np.load(f"{WK}/upsampler/public/issa/issa.npz", allow_pickle=True); IS = np.clip(zi["spectra"], 0, None)
    sub = np.array([f"{a}_{b}" for a, b in zi["meta"][:, [1, 2]]]); rng = np.random.default_rng(0); us = np.unique(sub)
    te = np.isin(sub, list(set(rng.choice(us, len(us) // 5, replace=False)))); return IS[te][rng.choice(te.sum(), n, replace=False)]

def sources():
    z = np.load(f"{WK}/upsampler/public/public_spectra.npz")
    return {"Munsell (UEF)": z["munsell_uef"], "Natural objects (UEF)": z["natural_uef"], "Natural objects (Morimoto)": z["natural_morimoto"], "NIST skin": z["skin_nist"], "ISSA skin, held-out subjects": issa_test(500)}

def prior_maps(xy, ins):
    from scipy.spatial import cKDTree
    z = np.load(f"{WK}/upsampler/public/public_spectra.npz"); zi = np.load(f"{WK}/upsampler/public/issa/issa.npz", allow_pickle=True)
    def cxy(S): X = (np.clip(S, 0, None) * D65) @ CMF; X = X[X.sum(1) > 0]; return X[:, :2] / X.sum(1, keepdims=True)
    charts = np.vstack([cxy(c) for c in chart_spectra()]); skin = np.vstack([cxy(z["skin_nist"]), cxy(issa_test(2000))]); leaf = cxy(morimoto("leaf"))
    other_nat = cxy(morimoto())
    P = np.vstack([charts, skin, leaf, other_nat]); lab = np.concatenate([np.zeros(len(charts)), np.ones(len(skin)), 2 * np.ones(len(leaf)), 3 * np.ones(len(other_nat))])
    tr = cKDTree(P); q = xy.reshape(-1, 2); dd, ii = tr.query(q, k=80); h = np.fmax(np.median(dd, 1, keepdims=True), 0.01); w = np.exp(-0.5 * (dd / h) ** 2); w /= w.sum(1, keepdims=True)
    L = lab[ii]; sk = (w * (L == 1)).sum(1); vg = (w * (L == 2)).sum(1); nat = (w * (L >= 1)).sum(1); art = (w * (L == 0)).sum(1)
    return [100 * (sk - vg).reshape(xy.shape[:-1]), 100 * (nat - art).reshape(xy.shape[:-1])]

def chart_spectra():
    import glob, re
    root = os.environ.get("CHART_DIR", "data/charts"); out = []
    for f in glob.glob(f"{root}/*.cgats.txt"):
        t = open(f, errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
        body = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
        cols = [(i, float(re.sub(r"\D", "", h))) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
        R = np.array([[float(r.split()[i]) for i, _ in cols] for r in body]); R = R / 100 if R.max() > 2 else R
        out.append(np.array([np.interp(WL, [w for _, w in cols], r) for r in R]))
    return out

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "film": print(film_sheet(a[1], a[2], a[3], a[4]))
    else: char_sheet(a[1], a[2]); print("ok")
