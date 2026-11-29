"""Render images through Kodak Portra 400 (datasheet build) printed on Kodak Portra Endura with each upsampler, side by
side. Uses the bake of the project's helper (tools/spektra_server.py): a 3D table (n^3, DaVinci Intermediate input,
BT.1886 display output) looked up trilinearly. Same film, paper, exposure and settings for every upsampler.
usage: render_samples.py <out.png> <image.tif (DWG / DaVinci Intermediate)> [--ig 0|1] [--crop x0,y0,x1,y1] [--scale s]
env: SPEKTRA_PROJECT (for tools/)"""
import os, sys, numpy as np, tifffile
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.environ.get("SPEKTRA_PROJECT", "."), "tools"))
import spektra_server as S
UPS = [("Hanatos 2026", "hanatos2026"), ("Arctic 2026", "arctic"), ("Athanor 2026 beta 1", "athanor2026beta1")]
S.UPSAMPLERS["athanor_beta1"] = "athanor_beta1"; S.UPSAMPLERS["athanor2026beta1"] = "athanor2026beta1"
def opt(k, d): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
def lookup(T, n, x):
    T = T.reshape(n, n, n, 3); p = np.clip(x, 0, 1) * (n - 1); i = np.clip(np.floor(p).astype(int), 0, n - 2); f = p - i; out = 0
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (f[..., 2] if db else 1 - f[..., 2]) * (f[..., 1] if dg else 1 - f[..., 1]) * (f[..., 0] if dr else 1 - f[..., 0])
                out = out + w[..., None] * T[i[..., 2] + db, i[..., 1] + dg, i[..., 0] + dr]
    return out
out, src = sys.argv[1], sys.argv[2]; ig = int(opt("--ig", "1")); n = 49; scale = float(opt("--scale", "0.25"))
a = tifffile.imread(src)[..., :3]; img = a.astype(float) / float(np.iinfo(a.dtype).max)
if "--crop" in sys.argv: x0, y0, x1, y1 = [int(v) for v in opt("--crop", "").split(",")]; img = img[y0:y1, x0:x1]
step = max(1, int(round(1 / scale))); img = img[::step, ::step]
tiles = []
for label, up in UPS:
    T = S.bake("kodak_portra_400_datasheet", "kodak_portra_endura", up=up, n=n, ig=ig)
    t = (np.clip(lookup(np.asarray(T, float), n, img), 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(t); d = ImageDraw.Draw(im); d.rectangle([0, 0, 8 + 7 * len(label), 18], fill=(20, 20, 20)); d.text((4, 3), label, fill=(240, 240, 240)); tiles.append(np.asarray(im))
gap = np.full((tiles[0].shape[0], 6, 3), 252, np.uint8)
Image.fromarray(np.concatenate([tiles[0], gap, tiles[1], gap, tiles[2]], 1)).save(out); print("wrote", out, tiles[0].shape)
