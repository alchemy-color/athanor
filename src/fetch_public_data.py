"""Fetch the public spectral datasets Athanor was trained or tested on (not redistributed here; see CREDITS.md).
usage: fetch_public_data.py <out folder>
- ISSA skin archive (CC BY 4.0): figshare file 52744241 (md5 67e15398f96dd9af08b5d209d2522e19)
- Morimoto et al. natural objects v1.2 (CC BY 4.0): Zenodo 5217752, Reflectance_v1-2.csv
- NIST skin reflectance: download the CSV by hand from the data.gov page (link printed)
- UEF Munsell / natural (test only; UEF grants no commercial licence): download by hand under UEF's terms (link printed)
ACES training spectra and CIE 2017 samples come with colour-science."""
import hashlib, os, sys, urllib.request

out = sys.argv[1] if len(sys.argv) > 1 else "public"
os.makedirs(out, exist_ok=True)
FILES = [
    ("ISSA_17_Jan_2025_Yan_Lu.xlsx", "https://ndownloader.figshare.com/files/52744241", "67e15398f96dd9af08b5d209d2522e19"),
    ("morimoto_Reflectance_v1-2.csv", "https://zenodo.org/records/5217752/files/Reflectance_v1-2.csv?download=1", None),
]
for name, url, md5 in FILES:
    path = os.path.join(out, name)
    if not os.path.exists(path):
        print("fetching", name); urllib.request.urlretrieve(url, path)
    if md5:
        got = hashlib.md5(open(path, "rb").read()).hexdigest(); print(name, "md5", "ok" if got == md5 else f"MISMATCH {got}")
print("By hand: NIST skin  https://catalog.data.gov/dataset/reference-data-set-of-human-skin-reflectance")
print("By hand (test only, UEF terms): https://sites.uef.fi/spectral/databases-software/")
