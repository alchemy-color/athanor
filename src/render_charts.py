"""Render the measured colour charts as images from their i1Pro 3 spectra (no photographs): each patch's sRGB colour
(spectrum under D50, Bradford-adapted to D65), laid out from the patch names (letter column + row number) or, without
names, in measurement order by the file's row length. usage: render_charts.py <chart folder> <out folder>"""
import os, re, sys, glob, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
CHARTS = [  # (title, file pattern, use in Athanor, layout)
    # layouts, checked against the author's film photographs of the charts (HR-1, DT2, SG) and the files' own row counts:
    #   names: letters = columns, numbers = rows (1 at top); names_t: letters = rows; id10: SAMPLE_ID = (column-1)*10 + row;
    #   video: measurement order, 7 rows x 10 columns, column by column; passport: 26 creative patches (3 measured columns) + Classic 24 (6 x 4)
    ("Superchroma HR-1, 1,131 patches", "HR-1/*Patch-Reader_2024-02-26_15h55_M0.txt", "533 spectra in training (near-neutrals removed, the rest pooled)", "names"),
    ("X-Rite ColorChecker SG, 140 patches", "SG/ColorChecker SG_Patch-Reader_2024-02-27_19h42_M0.txt", "87 in training (81 colours + the 6 Classic greys, which are also the grey reference of the film-frame test)", "id10"),
    ("CMP DT2, 522 patches", "CMP DT2/*.txt", "246 in training from Athanor 2027 (left out of the 2026 betas)", "names_t"),
    ("X-Rite ColorChecker Video, 70 patches", "Video/*_M0.txt", "17 in training from Athanor 2027 (left out of the 2026 betas)", "video"),
    ("X-Rite ColorChecker Passport, 50 patches", "Passport/*_20h15_M0.txt", "30 in training from Athanor 2027 (left out of the 2026 betas). Left: the 26 creative-enhancement patches in measured columns; right: the Classic 24", "passport"),
    ("IT8.7 (R190808), 288 patches", "IT8.7/IT8.7_R190808D55_M0_Patch-Reader_2024-03-13_22h42_M0_Lumariver.txt", "measured; left out (photographic dyes; it raised the cross-validated SG error)", "names")]
sh = colour.SpectralShape(380, 780, 5); WL = np.arange(380, 781, 5.0); cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D50 = colour.SDS_ILLUMINANTS["D50"].copy().align(sh).values; wD50 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]
def read(path):
    t = open(path, errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
    body = [r.split() for r in re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")]
    cols = [(i, float(re.sub(r"\D", "", h))) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
    R = np.array([[float(r[i]) for i, _ in cols] for r in body]); R = R / 100 if R.max() > 2 else R
    R = np.array([np.interp(WL, [w for _, w in cols], r) for r in R])
    names = [r[hdr.index("SAMPLE_NAME")] for r in body] if "SAMPLE_NAME" in hdr else None
    ids = [int(r[hdr.index("SAMPLE_ID")]) for r in body] if "SAMPLE_ID" in hdr and all(re.fullmatch(r"\d+", r[hdr.index("SAMPLE_ID")]) for r in body) else None
    rl = int(re.search(r"LGOROWLENGTH\s+(\d+)", t).group(1)) if re.search(r"LGOROWLENGTH\s+(\d+)", t) else int(np.sqrt(len(R)))
    return R, names, rl, ids
def colidx(s):
    n = 0
    for ch in s: n = n * 26 + (ord(ch) - 64) if ch.isalpha() else n
    lead = re.match(r"^(\d+)", s); return n + (26 * (int(lead.group(1)) - 1) if lead else 0) - 1
def layout(names, rl, n, kind="names", ids=None):
    if kind == "id10": return [((i - 1) % 10, (i - 1) // 10) for i in ids]
    if kind == "video": return [(i % 7, i // 7) for i in range(n)]
    if kind == "passport":   # ids 1-26 creative (columns of 10, 10, 6), ids 27-50 Classic 24 in reading order (6 x 4), one empty column between
        return [((i - 1) % 10, (i - 1) // 10) if i <= 26 else ((i - 27) // 6 + 3, (i - 27) % 6 + 4) for i in ids]
    if kind == "names_t" and names:
        return [(colidx(re.fullmatch(r"(\d?[A-Z]{1,2})(\d+)", x).group(1)), int(re.fullmatch(r"(\d?[A-Z]{1,2})(\d+)", x).group(2)) - 1) for x in names]
    if names and all(re.fullmatch(r"\d?[A-Z]{1,2}\d+", x) for x in names):
        pos = []
        for x in names:
            m = re.fullmatch(r"(\d?[A-Z]{1,2})(\d+)", x); c, r = m.group(1), int(m.group(2))
            pos.append((r - 1, colidx(c)) if not c.startswith("GS") else (None, int(m.group(2))))
        if any(x.startswith("GS") for x in names): pos = [(p[1], p[0]) if p[0] is not None else p for p in pos]   # IT8.7: letters are rows
        rows = max(p[0] for p in pos if p[0] is not None) + 1
        return [(rows + 1, p[1]) if p[0] is None else p for p in pos]
    return [(i // rl, i % rl) for i in range(n)]
tiles = []
for title, pat, use, kind in CHARTS:
    f = glob.glob(os.path.join(SRC, pat)); R, names, rl, ids = read(f[0])
    X = (R * D50) @ cm / (D50 @ cm)[1]; rgb = np.clip(colour.XYZ_to_sRGB(X, illuminant=wD50, chromatic_adaptation_transform="Bradford"), 0, 1)
    pos = layout(names, rl, len(R), kind, ids); nr = max(p[0] for p in pos) + 1; nc = max(p[1] for p in pos) + 1
    img = np.full((nr * 10, nc * 10, 3), 0.18)
    for (r, c), col in zip(pos, rgb): img[r * 10 + 1:r * 10 + 10, c * 10 + 1:c * 10 + 10] = col
    tiles.append((title, use, img)); plt.imsave(os.path.join(OUT, re.sub(r"[^a-z0-9]+", "_", title.lower().split(",")[0]).strip("_") + ".png"), img)
import textwrap
fig, axs = plt.subplots(3, 2, figsize=(11, 13), facecolor="#fcfcfb")
for ax, (title, use, img) in zip(axs.ravel(), tiles):
    ax.imshow(img, interpolation="nearest"); ax.set_axis_off(); ax.set_title(title + "\n" + textwrap.fill(use, 60), fontsize=9, color="#1f1f1e", loc="left")
fig.suptitle("Charts measured with an X-Rite i1Pro 3 (M0), rendered from the measured spectra (sRGB; D50 adapted to D65).\nThe custom chart (150 spectra in training from Athanor 2027) is not shown.", x=0.01, ha="left", fontsize=11, color="#1f1f1e")
fig.tight_layout(rect=(0, 0, 1, 0.97)); fig.savefig(os.path.join(OUT, "..", "charts.png"), dpi=150, facecolor="#fcfcfb"); print("written", [t[0] for t in tiles])
