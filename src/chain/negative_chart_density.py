"""Measure a scanned colour negative of a ColorChecker SG: patch densities per raw channel, per frame.

usage: negative_chart_density.py <spec.json> [--check]
spec (analysis/highlight_formation/specs/<film>.json):
  {"film": "Portra 400", "dir": "analysis/highlight_formation/raw/Portra 400 ",
   "frames": {"06": [[x,y] A1, [x,y] N1, [x,y] A10, [x,y] N10], ...},   # rough patch centres, half-size raw px
   "base_frames": ["04", "05", ...]}                                      # frames for the base estimate, or "all"
  "frames": "auto" finds the chart in every frame (detect(); frames without a chart are skipped).
  Frame keys: full file stem, or its last "_" part.
Raw decoding (rawpy): camera RGB, linear, black subtracted, no white balance, no colour matrix, half size.
Density per channel = -log10(I / I_base); I_base = 99.95th percentile per channel over the base frames (deepest
shadows ~ base + fog when no clear rebate frame exists). Patch grid: the 4 rough corners are refined by a small
affine search (max spread of patch means, min within-patch noise). Patch value = median of the central 40 %.
Output: analysis/highlight_formation/<film>__patches.npz (D[frame, 140, 3], names, frames, base) and with --check
an overlay per frame (<film>__grid.jpg) to verify the grid on the page.
Cache: decoded frames in ~/.cache/spektra_neg (outside iCloud).
"""
import json, sys
from pathlib import Path
import numpy as np
import colour

ROOT = Path(__file__).resolve().parent.parent
DEBUG = False
_SG = colour.CCS_COLOURCHECKERS["ColorCheckerSG - After November 2014"]
LY_SG = np.log10(np.array([_SG.data[k][2] for k in _SG.data]))
CACHE = Path.home() / ".cache/spektra_neg"


def load(path):
    CACHE.mkdir(parents=True, exist_ok=True)
    c = CACHE / (Path(path).parent.name.strip().replace(" ", "_") + "__" + Path(path).stem.replace(" ", "_") + ".npy")
    if c.exists(): return np.load(c)
    import rawpy
    with rawpy.imread(str(path)) as r:
        im = r.postprocess(gamma=(1, 1), no_auto_bright=True, output_color=rawpy.ColorSpace.raw, use_camera_wb=False,
                           user_wb=[1, 1, 1, 1], half_size=True, output_bps=16).astype(np.float32) / 65535
    np.save(c, im); return im


def centres(corners, p=None):
    a1, n1, a10, n10 = [np.array(c, float) for c in corners]
    u = np.linspace(0, 1, 14); v = np.linspace(0, 1, 10)
    U, V = np.meshgrid(u, v)                                   # rows 1..10, columns A..N
    P = ((1 - U) * (1 - V))[..., None] * a1 + (U * (1 - V))[..., None] * n1 + ((1 - U) * V)[..., None] * a10 + (U * V)[..., None] * n10
    P = P.reshape(-1, 2)
    if p is not None:                                          # affine tweak about the centre
        c = P.mean(0); A = np.array([[1 + p[0], p[1]], [p[2], 1 + p[3]]]); P = (P - c) @ A.T + c + p[4:6]
    return P


def sample(img, P, r):
    out = np.empty((len(P), 3)); noise = np.empty(len(P))
    for k, (x, y) in enumerate(P):
        x, y = int(round(x)), int(round(y)); w = img[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1].reshape(-1, 3)
        out[k] = np.median(w, 0); noise[k] = np.std(w[:, 1])
    return out, noise


def refine(dimg, corners, affine=True):
    """affine search (coarse), then every patch centred on its own (min edge energy in a window of ~patch size),
    then a homography fitted through those centres (outliers > 0.08 pitch dropped) gives the final grid."""
    from scipy.optimize import minimize
    from scipy.ndimage import uniform_filter, sobel
    pitch = np.linalg.norm(np.subtract(corners[1], corners[0])) / 13; r = max(int(pitch * 0.2), 3)
    def cost(p):
        m, n = sample(dimg, centres(corners, p), r)
        return np.mean(n) / (np.std(m[:, 1]) + 1e-6)
    if affine:      # hand-given rough corners only; detected corners are already on the lattice
        best = min((minimize(cost, np.r_[0, 0, 0, 0, dx, dy], method="Nelder-Mead", options=dict(xatol=0.3, fatol=1e-5, maxiter=600))
                    for dx in (-pitch / 4, 0, pitch / 4) for dy in (-pitch / 4, 0, pitch / 4)), key=lambda o: o.fun)
        P0 = centres(corners, best.x)
    else:
        P0 = centres(corners)
    g = dimg[..., 1]; e = np.hypot(sobel(g, 0), sobel(g, 1))
    hw = int(pitch * 0.30); E = uniform_filter(e, 2 * hw + 1)                 # edge energy in a patch-sized box
    s = int(pitch * 0.25); P1 = np.empty_like(P0)
    for k, (x, y) in enumerate(P0.astype(int)):
        w = E[y - s:y + s + 1, x - s:x + s + 1]; j = np.unravel_index(np.argmin(w), w.shape)
        P1[k] = (x - s + j[1], y - s + j[0])
    ideal = np.stack(np.meshgrid(np.arange(14), np.arange(10)), -1).reshape(-1, 2).astype(float)
    keep = np.ones(len(P1), bool)
    for _ in range(3):
        H = homography(ideal[keep], P1[keep]); P = apply_h(H, ideal)
        keep = np.linalg.norm(P - P1, axis=1) < 0.08 * pitch
    return P, max(int(pitch * 0.18), 3)


def homography(a, b):
    A = []
    for (x, y), (u, v) in zip(a, b):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    return np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)


def apply_h(H, a):
    p = np.c_[a, np.ones(len(a))] @ H.T; return p[:, :2] / p[:, 2:]


def detect(dimg):
    """find the SG automatically: flat square blobs (low edge energy, bounded by edges) of a common size -> lattice
    (pitch, angle from nearest neighbours) -> best 14 x 10 window -> homography -> corner centres (A1, N1, A10, N10).
    Assumes the chart roughly upright (|rotation| < 45 deg). Returns None when fewer than 50 patches fit."""
    from scipy import ndimage as ndi
    g = ndi.gaussian_filter(dimg[..., 1], 1.5); e = np.hypot(ndi.sobel(g, 0), ndi.sobel(g, 1))
    best = None
    for q in (0.10, 0.18, 0.3):
        lab, n = ndi.label(e < q * np.percentile(e, 99.5))
        objs = ndi.find_objects(lab); areas = ndi.sum(np.ones_like(g), lab, np.arange(1, n + 1))
        cand = []
        for i, sl in enumerate(objs):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if areas[i] < 150 or not (0.45 < w / h < 2.2) or areas[i] / (w * h) < 0.7: continue
            cand.append(((sl[1].start + sl[1].stop) / 2, (sl[0].start + sl[0].stop) / 2, areas[i]))
        if len(cand) < 40: continue
        c = np.array(cand); la = np.log(c[:, 2]); hist, edges = np.histogram(la, bins=30)
        m = edges[np.argmax(hist)] + (edges[1] - edges[0]) / 2; c = c[np.abs(la - m) < 0.45]
        if best is None or len(c) > len(best): best = c
    if DEBUG: print('   candidates', None if best is None else len(best))
    if best is None or len(best) < 40: return None
    pts = best[:, :2]
    d = np.linalg.norm(pts[:, None] - pts[None], axis=-1); np.fill_diagonal(d, np.inf)
    nn = d.min(1); pitch = np.median(nn)
    vec = [pts[j] - pts[i] for i in range(len(pts)) for j in np.where(d[i] < 1.7 * pitch)[0]]
    ang = np.array([np.arctan2(v[1], v[0]) for v in vec]); a4 = np.angle(np.mean(np.exp(4j * ang))) / 4
    V = np.array(vec)                                                            # two lattice vectors (skew allowed)
    def axis(t):
        dt = np.angle(np.exp(2j * (np.arctan2(V[:, 1], V[:, 0]) - t))) / 2       # angle difference mod 180
        g = V[np.abs(dt) < np.radians(20)]; g = g * np.sign(g @ [np.cos(t), np.sin(t)])[:, None]
        return np.median(g, 0)
    B = np.stack([axis(a4), axis(a4 + np.pi / 2)], 1); u = pts @ np.linalg.inv(B).T
    if DEBUG: print("   a4", round(np.degrees(a4), 1), "B", np.round(B, 1).tolist(), "nvec", len(V))
    # lattice indices by growing from the most central point: steps of up to 2 cells between neighbours, rounded
    # locally (tolerates perspective and scale drift across the chart)
    ij = np.full((len(u), 2), 10 ** 6); s0 = int(np.argmin(np.linalg.norm(pts - np.median(pts, 0), axis=1))); ij[s0] = 0
    todo = [s0]
    while todo:
        a = todo.pop()
        for b in np.where((d[a] < 2.4 * pitch) & (ij[:, 0] == 10 ** 6))[0]:
            st = u[b] - u[a]; r = np.round(st)
            if np.linalg.norm(st - r) < 0.25 and np.abs(r).max() <= 2: ij[b] = ij[a] + r.astype(int); todo.append(b)
    ok = ij[:, 0] != 10 ** 6; ij, pts = ij[ok], pts[ok]
    # densest 14 x 10 window
    bestw = max(((x0, y0) for x0 in range(ij[:, 0].min() - 13, ij[:, 0].max() + 1) for y0 in range(ij[:, 1].min() - 9, ij[:, 1].max() + 1)),
                key=lambda o: np.sum((ij[:, 0] >= o[0]) & (ij[:, 0] < o[0] + 14) & (ij[:, 1] >= o[1]) & (ij[:, 1] < o[1] + 10)))
    w = (ij[:, 0] >= bestw[0]) & (ij[:, 0] < bestw[0] + 14) & (ij[:, 1] >= bestw[1]) & (ij[:, 1] < bestw[1] + 10)
    if DEBUG: print('   pitch', round(pitch, 1), 'indexed', len(ij), 'in window', int(w.sum()))
    if w.sum() < 50: return None
    L = (ij[w] - bestw).astype(float); P = pts[w]
    keep = np.ones(len(L), bool)
    for _ in range(3):
        H = homography(L[keep], P[keep]); keep = np.linalg.norm(apply_h(H, L) - P, axis=1) < 0.15 * pitch
    # lattice offset: the 14 x 10 placement whose patch densities correlate best with the SG reference log Y
    import colour
    sg = colour.CCS_COLOURCHECKERS["ColorCheckerSG - After November 2014"]
    ly = np.log10(np.array([sg.data[k][2] for k in sg.data]))
    grid = np.stack(np.meshgrid(np.arange(14), np.arange(10)), -1).reshape(-1, 2).astype(float)
    r = max(int(pitch * 0.15), 2); scores = {}
    for dx in range(-4, 5):
        for dy in range(-3, 4):
            Pc = apply_h(H, grid + [dx, dy])
            if Pc.min() < r or Pc[:, 0].max() >= dimg.shape[1] - r or Pc[:, 1].max() >= dimg.shape[0] - r: continue
            m, _ = sample(dimg, Pc, r); scores[(dx, dy)] = np.corrcoef(m[:, 1], ly)[0, 1]
    ranked = sorted(scores.items(), key=lambda kv: -kv[1]); (dx, dy), sc = ranked[0]; sc2 = ranked[1][1] if len(ranked) > 1 else 0
    if DEBUG: print("   placement", ranked[:3], "pitch", round(pitch, 1), "lattice pts", int(w.sum()))
    if sc < 0.5 or sc - sc2 < 0.1: return None                     # weak or ambiguous placement
    return apply_h(H, np.array([[0, 0], [13, 0], [0, 9], [13, 9]], float) + [dx, dy]).tolist(), round(sc, 3)


def estimate_base(ims):
    """clear film base: brightest orange-masked pixels (B/G < 0.7) of the roll, excluding bare backlight (neutral) and
    clipped pixels. 99.9th percentile per channel."""
    px = np.concatenate([im[::4, ::4].reshape(-1, 3) for im in ims])
    m = (px[:, 2] < 0.7 * px[:, 1]) & (px.max(1) < 0.95 * px.max()) & (px[:, 1] > 0)
    return np.percentile(px[m], 99.9, axis=0)


def main(spec_path, check):
    S = json.load(open(spec_path)); d = ROOT / S["dir"]; film = S["film"].strip().replace(" ", "_")
    allf = sorted(d.glob("*.ARW"))
    def find(k): return next(f for f in allf if f.stem == k or f.stem.endswith("_" + k))
    if S.get("base_frames", "all") == "all":
        base = estimate_base([load(f) for f in allf])
    else:
        base = np.max([np.percentile(load(find(k)).reshape(-1, 3), 99.95, axis=0) for k in S["base_frames"]], 0)
    names = [f"{c}{r}" for r in range(1, 11) for c in "ABCDEFGHIJKLMN"]
    frames = S["frames"] if S["frames"] != "auto" else {f.stem: None for f in allf}
    D, grids, used = [], [], []
    for k, corners in frames.items():
        im = load(find(k)); dimg = -np.log10(np.fmax(im, 1e-5) / base)
        auto = corners is None
        if auto:
            det = detect(dimg)
            if det is None: print(f"frame {k}: no chart found"); continue
            corners, score = det
        P, r = refine(dimg, corners, affine=not auto); m, _ = sample(dimg, P, r)
        cc = np.corrcoef(m[:, 1], LY_SG)[0, 1]
        if cc < 0.8: print(f"frame {k}: grid rejected (corr {cc:.2f})"); continue
        D.append(m); grids.append((k, dimg, P, r)); used.append(k)
        print(f"frame {k}: corr {cc:.3f}, D(G) min/max {m[:, 1].min():.2f}/{m[:, 1].max():.2f}")
    out = ROOT / "analysis/highlight_formation" / f"{film}__patches.npz"
    np.savez(out, D=np.array(D), names=names, frames=used, base=base); print("wrote", out.name, "base", np.round(base, 4))
    if check:
        from PIL import Image, ImageDraw
        rows = []
        for k, dimg, P, r in grids:
            t = Image.fromarray((np.clip(dimg[..., 1] / 1.4, 0, 1) * 255).astype(np.uint8)).convert("RGB"); dr = ImageDraw.Draw(t)
            for x, y in P: dr.rectangle([x - r, y - r, x + r, y + r], outline=(255, 0, 0), width=2)
            pitch = np.linalg.norm(P[13] - P[0]) / 13; h = int(pitch * 1.6)
            crops = []
            for i in (0, 13, 66, 126, 139):                                   # A1, N1, G5, A10, N10 (+ neighbours)
                x, y = P[i].astype(int); c = t.crop((x - h, y - h, x + h, y + h)).resize((220, 220)); ImageDraw.Draw(c).text((4, 4), f"{k} {names[i]}", fill=(255, 255, 0)); crops.append(c)
            row = Image.new("RGB", (220 * 5, 220))
            for j, c in enumerate(crops): row.paste(c, (220 * j, 0))
            rows.append(row)
        sh = Image.new("RGB", (1100, 220 * len(rows)))
        for j, rw in enumerate(rows): sh.paste(rw, (0, 220 * j))
        sh.save(ROOT / "analysis/highlight_formation" / f"{film}__grid.jpg", quality=80)


if __name__ == "__main__":
    main(sys.argv[1], "--check" in sys.argv)
