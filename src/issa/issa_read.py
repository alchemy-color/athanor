"""Read the ISSA xlsx (zipped XML, no openpyxl) -> issa.npz: spectra 380-780/5 (interpolated from 10 nm; flat beyond the
measured range), plus subject / dataset / body-location columns. usage: issa_read.py <xlsx> <out.npz> [--peek]"""
import sys, zipfile, re, numpy as np
import xml.etree.ElementTree as ET
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
z = zipfile.ZipFile(sys.argv[1])
ss = [("".join(t.itertext())) for t in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS)] if "xl/sharedStrings.xml" in z.namelist() else []
wbx = ET.fromstring(z.read("xl/workbook.xml")); names = [s.get("name") for s in wbx.find("m:sheets", NS)]
def col(ref): c = re.match(r"[A-Z]+", ref).group(); n = 0
def colidx(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(): n = n * 26 + ord(ch) - 64
    return n - 1
def sheet(i):
    root = ET.fromstring(z.read(f"xl/worksheets/sheet{i + 1}.xml")); rows = []
    for r in root.iter("{%s}row" % NS["m"]):
        row = {}
        for c in r.findall("m:c", NS):
            v = c.find("m:v", NS); t = c.get("t")
            if v is None:
                isv = c.find("m:is", NS); val = "".join(isv.itertext()) if isv is not None else None
            else: val = ss[int(v.text)] if t == "s" else v.text
            row[colidx(c.get("r"))] = val
        rows.append([row.get(k) for k in range(max(row) + 1)] if row else [])
    return rows
print("sheets", names)
for i, n in enumerate(names):
    R = sheet(i); print("==", n, len(R), "rows")
    if "--peek" in sys.argv:
        for r in R[:3]: print([str(x)[:12] for x in r][:70])
    else:
        hdr = [str(h) for h in R[0]]
        wl_cols = [(k, float(re.sub(r"[^\d.]", "", h))) for k, h in enumerate(hdr) if re.fullmatch(r"\s*\d{3}(\.0)?\s*(nm)?\s*", h or "")]
        if not wl_cols: continue
        W = np.array([w for _, w in wl_cols]); S, meta = [], []
        for r in R[1:]:
            v = [r[k] if k < len(r) else None for k, _ in wl_cols]
            try: v = np.array([float(x) if x not in (None, "") else np.nan for x in v])
            except ValueError: continue
            ok = np.isfinite(v)
            if ok.sum() < 25: continue
            v = v / 100 if np.nanmax(v) > 1.5 else v
            WL = np.arange(380, 781, 5.0); S.append(np.interp(WL, W[ok], v[ok])); meta.append([str(r[k]) if k < len(r) else "" for k in range(min(12, len(r)))])
        S = np.array(S); print("spectra", S.shape, "wl", W.min(), W.max(), "header meta", hdr[:12])
        np.savez(sys.argv[2], spectra=S, meta=np.array(meta, dtype=object), meta_header=np.array(hdr[:12], dtype=object))
