"""Colour statistics of the image samples, as shown under each sample in docs/compare.html and quoted in README 5.3.
For each sample and material: pixels are selected inside a box (fractions of width and height) by CIELAB hue, chroma and
lightness windows (sRGB decoded, D65). Only pixels that pass in all three renders are used, so the three numbers refer to
the same pixels. Reported in the order Hanatos 2026 / Arctic 2026 / Athanor 2027: median hue h (degrees), median chroma
C*ab, hue spread (10th to 90th percentile). Windows: greens h 90-170 C > 15; sky h 200-300 C > 8 L > 45; skin h 20-85
C 10-60 L 25-90 inside a box on the skin; others as listed in M below.
usage: sample_stats.py [--write]   (--write puts the lines into docs/compare.html; always writes docs/sample_stats.json)"""
import os, re, sys, json, numpy as np, colour
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + "/../docs/"
UPS = ["hanatos2026", "arctic", "athanor2027"]; W = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
FULL = (0, 1, 0, 1)
def G(box=FULL): return dict(h=(90, 170), c=(15, 999), L=(0, 100), box=box)
def SKY(box=FULL): return dict(h=(200, 300), c=(8, 999), L=(45, 100), box=box)
def SKIN(box, L=(25, 90)): return dict(h=(20, 85), c=(10, 60), L=L, box=box)
def X(h, c, box=FULL, L=(0, 100)): return dict(h=h, c=c, L=L, box=box)
# sample -> [(label, window, what to print: h hue, c chroma, s spread)], then free text
M = {
 "various_greens_sky": ([("Greens", G(), "hs"), ("Sky", SKY((0, 1, 0, 0.4)), "hc")], ""),
 "orchard": ([("Grass and leaves", G(), "h"), ("Sky", SKY((0, 1, 0, 0.35)), "c")], ""),
 "quince": ([("Leaves", X((90, 200), (15, 999)), "hc")], "Look at the turquoise highlights on the glossy leaves."),
 "goat_green_hand": ([("Grass", G(), "h"), ("Hand", SKIN((0.12, 0.34, 0.08, 0.42)), "h")], ""),
 "sky_greens_dark_neutral": ([("Sky", SKY((0, 1, 0, 0.5)), "hc"), ("Greens", G(), "h")], "Check that the dark facade stays neutral."),
 "bicycle_sky_green": ([("Greens", G(), "h"), ("Sky", SKY((0, 1, 0, 0.45)), "c")], "Compare the brick reds directly."),
 "deep_blue_sky_pastel_yellow": ([("Sky", SKY((0, 1, 0, 0.6)), "hc"), ("Pastel facades", X((50, 100), (8, 35), (0, 1, 0.3, 0.9), (60, 100)), "h")], ""),
 "red_jacket": ([("Coat", X((-40, 50), (40, 999)), "h"), ("Grass", G(), "h")], "Lower coat hue = toward magenta."),
 "fruits_vegetables": ([("Herbs and artificial grass", G(), "hs")], "Compare the carrots and radishes directly."),
 "phacelia": ([("Foliage", G(), "hs")], "Look at the blue-violet of the flowers."),
 "poppy": ([("Reds (poppy and brick)", X((0, 60), (35, 999)), "hc"), ("Foliage", G(), "h")], ""),
 "raspberries": ([("Ripe berry", X((0, 60), (35, 999)), "hs"), ("Leaves", G(), "h")], ""),
 "goat": ([("Foliage", G(), "h")], "Check that the near-white fur stays neutral."),
 "hand_blue_cloth": ([("Blue cloth", X((250, 320), (15, 999)), "hc"), ("Skin", SKIN((0.4, 0.62, 0, 0.55)), "hs")], ""),
 "sky": ([("Sky", SKY(), "hc")], ""),
 "portrait_1": ([("Skin", SKIN((0.25, 0.8, 0.2, 0.85)), "hsc")], "Lower skin hue = redder."),
 "portrait_2": ([("Skin", SKIN((0.25, 0.5, 0.25, 0.5)), "hs"), ("Teal hair", X((110, 220), (15, 999), (0.45, 0.8, 0.12, 0.6)), "h")], ""),
 "portrait_3": ([("Skin", SKIN((0.2, 0.9, 0.15, 0.95)), "hs")], ""),
 "portrait_4": ([("Skin", SKIN((0.3, 0.7, 0.3, 0.75), (5, 45)), "hsc"), ("Ochre background", X((40, 100), (20, 999), (0.75, 1, 0, 0.5), (55, 100)), "h")], ""),
 "portrait_5": ([("Skin", SKIN((0.3, 0.7, 0.35, 0.95), (35, 90)), "hsc")], ""),
 "portrait_6": ([("Skin", SKIN((0.35, 0.75, 0.35, 0.95)), "hs"), ("Ivy", X((90, 200), (8, 999)), "h")], ""),
 "portrait_7": ([("Skin", SKIN((0.25, 0.75, 0.15, 0.95)), "hsc")], ""),
 "portrait_8": ([("Skin", SKIN((0.3, 0.6, 0.55, 0.8)), "hs"), ("Leaves", X((90, 200), (8, 999)), "h")], ""),
 "synthetic": ([], "Look for banding or breaks in the saturated ramps. Athanor 2027 renders the saturated green band yellower than the other two (README section 4: its yellow to green span is narrower)."),
}
def lab(f):
    L = colour.XYZ_to_Lab(colour.sRGB_to_XYZ(np.asarray(Image.open(f).convert("RGB"), float) / 255), W)
    return L[..., 0], np.degrees(np.arctan2(L[..., 2], L[..., 1])), np.hypot(L[..., 1], L[..., 2])
def window(L, h, c, w):
    lo, hi = w["h"]; hh = np.where(h < 0, h + 360, h) if hi > 180 else h   # hue in (-180, 180]; windows reaching past 180 use 0-360
    H_, W_ = L.shape; x0, x1, y0, y1 = w["box"]; b = np.zeros(L.shape, bool); b[int(y0 * H_):int(y1 * H_), int(x0 * W_):int(x1 * W_)] = True
    return b & (hh > lo) & (hh < hi) & (c > w["c"][0]) & (c < w["c"][1]) & (L > w["L"][0]) & (L < w["L"][1]), hh
out = {}; lines = {}
for s, (mats, tail) in M.items():
    R = [lab(f"{D}img/{s}__{u}.jpg") for u in UPS]; parts = []; out[s] = {}
    for name, w, what in mats:
        ms = [window(*r, w) for r in R]; m = ms[0][0] & ms[1][0] & ms[2][0]; n = int(m.sum())
        hue = [float(np.median(x[1][m])) % 360 for x in ms]; hue = [v - 360 if v > 330 and w["h"][0] < 0 else v for v in hue]
        chroma = [float(np.median(r[2][m])) for r in R]; spread = [float(np.percentile(x[1][m], 90) - np.percentile(x[1][m], 10)) for x in ms]
        out[s][name] = {"pixels": n, "share": n / m.size, "hue": hue, "chroma": chroma, "spread": spread}
        t = []
        if "h" in what: t.append("hue " + " / ".join(f"{v:.0f}°".replace("-", "−") for v in hue))
        if "s" in what: t.append("spread " + " / ".join(f"{v:.0f}°" for v in spread))
        if "c" in what: t.append("chroma " + " / ".join(f"{v:.1f}" for v in chroma))
        parts.append(f"{name}: " + ", ".join(t) + ".")
        print(f"{s:28s} {name:28s} n {n:7d} ({100 * n / m.size:4.1f} %)  h {hue[0]:6.1f} {hue[1]:6.1f} {hue[2]:6.1f}  C {chroma[0]:5.1f} {chroma[1]:5.1f} {chroma[2]:5.1f}  spread {spread[0]:5.1f} {spread[1]:5.1f} {spread[2]:5.1f}")
    lines[s] = " ".join(parts + ([tail] if tail else []))
json.dump(out, open(D + "sample_stats.json", "w"), indent=1)
if "--write" in sys.argv:
    t = open(D + "compare.html").read()
    for s, l in lines.items():
        t, k = re.subn(r'(\{ id: "%s",[^\n]*?look: ")[^"]*(")' % s, lambda m_: m_.group(1) + l + m_.group(2), t); assert k == 1, s
    open(D + "compare.html", "w").write(t); print("compare.html updated")
