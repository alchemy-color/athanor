"""Render camera frames (S-Log3 / S-Gamut3.Cine) or DaVinci Wide Gamut / Intermediate images through Kodak Portra 400
(datasheet build) on Kodak Portra Endura with chosen upsamplers, using the helper's bake (tools/spektra_server.py, 49^3,
input gamut compression on, strength --igs, default 3 as in Alchemy Film). Pre-adjustment per frame, before the film: exposure scaled so the log-average luminance
(5-95 % quantiles) is 18 % grey, then --ev (default -0.5); black level --bl (default 0); output sRGB; optional grey-world white balance on mid-tones (--wb), as a camera operator would.
usage: render_photos.py <out.png> <image> [--input slog3|di] [--wb 0|1] [--ev E] [--width W] [--ups hanatos2026,arctic,athanor2027]
       [--tiles <prefix>] (also save each upsampler as <prefix>__<id>.jpg)  [--crop x0,y0,x1,y1] (source pixels, before downsizing)
env: SPEKTRA_PROJECT (for tools/)"""
import os, sys, numpy as np, tifffile, colour
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.environ.get("SPEKTRA_PROJECT", "."), "tools"))
import spektra_server as S
S.UPSAMPLERS["athanor_beta1"] = "athanor_beta1"; S.UPSAMPLERS["athanor2026beta1"] = "athanor2026beta1"
NAMES = {"athanor2027": "Athanor 2027", "athanor2026beta2_1": "Athanor 2026 beta 2.1", "athanor2026beta2": "Athanor 2026 beta 2", "athanor2026beta1": "Athanor 2026 beta 1", "athanor_beta1": "Athanor 2026 beta 1", "arctic": "Arctic 2026", "hanatos2026": "Hanatos 2026", "hanatos2026vkdt": "Hanatos 2026"}
FILE = {"hanatos2026vkdt": "hanatos2026"}   # tile file name; hanatos2026vkdt = the vkdt 2026 table read as a D65 reflectance table (src/hanatos2026vkdt_reflectance_xy_tc.toml)
ICC = __import__("PIL.ImageCms", fromlist=["x"]).ImageCmsProfile(__import__("PIL.ImageCms", fromlist=["x"]).createProfile("sRGB")).tobytes()
def opt(k, d): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
def to_srgb(v):   # bake output: Rec.709 primaries, BT.1886 (2.4) -> sRGB encoding (same primaries)
    return colour.cctf_encoding(np.clip(v, 0, 1) ** 2.4, function="sRGB")
def lookup(T, n, x):
    T = T.reshape(n, n, n, 3); p = np.clip(x, 0, 1) * (n - 1); i = np.clip(np.floor(p).astype(int), 0, n - 2); f = p - i; out = 0
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (f[..., 2] if db else 1 - f[..., 2]) * (f[..., 1] if dg else 1 - f[..., 1]) * (f[..., 0] if dr else 1 - f[..., 0])
                out = out + w[..., None] * T[i[..., 2] + db, i[..., 1] + dg, i[..., 0] + dr]
    return out
out, src = sys.argv[1], sys.argv[2]; kind = opt("--input", "slog3"); wb = int(opt("--wb", "0")); ev = float(opt("--ev", "-0.5")); bl = float(opt("--bl", "0.0")); W = int(opt("--width", "480"))
ups = opt("--ups", "athanor2027").split(","); n = 49
for _u in ups: S.UPSAMPLERS.setdefault(_u, _u)   # test tables (e.g. v_n3m) by their file id
a = tifffile.imread(src)[..., :3]; img = a.astype(float) / float(np.iinfo(a.dtype).max)
if "--crop" in sys.argv: x0, y0, x1, y1 = [int(v) for v in opt("--crop", "").split(",")]; img = img[y0:y1, x0:x1]
step = max(1, img.shape[1] // W)
if step > 1:   # box average (large raw stills: no aliasing), then exact width
    h, w = (img.shape[0] // step) * step, (img.shape[1] // step) * step; img = img[:h, :w].reshape(h // step, step, w // step, step, -1).mean((1, 3))
if kind == "slog3": lin = colour.RGB_to_RGB(colour.models.log_decoding_SLog3(img), "S-Gamut3.Cine", "DaVinci Wide Gamut")
else: lin = S.decode_cctf(img, "DaVinci Intermediate")
if kind == "slog3":
    Y = np.fmax(0.2742 * lin[..., 0] + 0.8738 * lin[..., 1] - 0.1480 * lin[..., 2], 1e-5); q = np.quantile(np.log(Y), [0.05, 0.95])
    m = np.exp(np.log(Y)[(np.log(Y) > q[0]) & (np.log(Y) < q[1])].mean()); lin = lin * (0.18 / m) * 2 ** ev
    if wb:
        Y = 0.2742 * lin[..., 0] + 0.8738 * lin[..., 1] - 0.1480 * lin[..., 2]; mid = (Y > 0.05) & (Y < 0.6)
        g = np.exp(np.log(np.fmax(lin[mid], 1e-5)).mean(0)); lin = lin * (g.mean() / g)
if kind != "slog3" and "--ev" in sys.argv: lin = lin * 2 ** ev   # DaVinci Intermediate frames: plain exposure change (no auto exposure)
enc = colour.models.oetf_DaVinciIntermediate(np.fmax(lin, 0)) if (kind == "slog3" or "--ev" in sys.argv) else img
tiles = []
for up in ups:
    T = np.asarray(S.bake(opt("--film", "kodak_portra_400_datasheet"), opt("--paper", "kodak_portra_endura"), up=up, n=n, ig=int(opt("--ig", "1")), igs=float(opt("--igs", "3")), bl=bl), float)
    im = Image.fromarray((np.clip(to_srgb(lookup(T, n, enc)), 0, 1) * 255).astype(np.uint8))
    if "--tiles" in sys.argv: im.save(f"{opt('--tiles', '')}__{FILE.get(up, up)}.jpg", quality=92, subsampling=0, icc_profile=ICC)   # unlabelled
    if len(ups) > 1:
        d = ImageDraw.Draw(im); lab = NAMES.get(up, up); d.rectangle([0, 0, 8 + 7 * len(lab), 18], fill=(20, 20, 20)); d.text((4, 3), lab, fill=(240, 240, 240))
    tiles.append(np.asarray(im))
gap = np.full((tiles[0].shape[0], 6, 3), 252, np.uint8); row = [tiles[0]]
for t in tiles[1:]: row += [gap, t]
Image.fromarray(np.concatenate(row, 1)).save(out, quality=92, subsampling=0, icc_profile=ICC); print("wrote", out)
