"""Purple step of Athanor 2026 beta 1 (introduced in internal build alpha 10): blend the unblended a10 table toward alpha 8 in the non-spectral (purple / magenta) hue wedge, only in
its saturated outer part (normalised distance from the D65 white to the locus / purple line >= D0, soft over DW), soft
+-3 deg at the wedge edges. Colours are unchanged (both tables give each cell the same XYZ).
usage: blend_purple.py <D0> <DW> <out id>"""
import os
import sys, numpy as np, colour
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.gamut_compression import _ray_polygon_distance, spectral_locus_xy
V = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
D0, DW, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
n = 192; g = np.linspace(0, 1, n); xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2)
a8 = np.load(V + "alchemy2026a8_reflectance_xy_tc.npy").astype(float); import os; a10u = np.load(os.environ.get("A10_UNBLENDED", "alchemy2026a10_unblended_reflectance_xy_tc.npy")).astype(float)
W = np.array([0.3127, 0.3290]); ang = lambda p: np.degrees(np.arctan2(p[..., 1] - W[1], p[..., 0] - W[0]))
a380, a700 = ang(np.array([0.17411, 0.00496])), ang(np.array([0.73469, 0.26531])); h = ang(xy)
w = np.clip((h - a380) / 6 + 0.5, 0, 1) * np.clip((a700 - h) / 6 + 0.5, 0, 1)
dv = (xy - W).reshape(-1, 2); dist = np.linalg.norm(dv, axis=1); dirn = dv / np.fmax(dist, 1e-12)[:, None]
with np.errstate(all="ignore"): bnd = _ray_polygon_distance(W, dirn, spectral_locus_xy())
dn = (dist / np.fmax(bnd, 1e-12)).reshape(n, n); w = w * np.clip((dn - D0) / DW, 0, 1)
T = (1 - w[..., None]) * a10u + w[..., None] * a8; print(out, "blended cells", int((w > 0).sum()), "fully", int((w > 0.99).sum()))
np.save(V + f"{out}_reflectance_xy_tc.npy", T.astype(np.float16))
open(V + f"{out}_reflectance_xy_tc.toml", "w").write(open(V + "alchemy2026a4_reflectance_xy_tc.toml").read().replace("alchemy2026a4", out).replace("(alpha 4)", f"(alpha 10, saturated purple wedge from alpha 8, d0 {D0})"))
