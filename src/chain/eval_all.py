"""Run the chain on every registered chart frame (corr >= 0.9) and collect per-upsampler errors into results.csv."""
import re, subprocess, os, csv, glob
T = os.environ.get("CHAIN_LOGS", "logs") + "/"
corr = {}
for f in glob.glob(T + "*.output") + ["charts/corr_extra.txt"]:
    for m in re.finditer(r"((?:CineStill|Portra|Gold|Ultramax|Studio)[^:]*?\.ARW): corr ([\d.]+)", open(f, errors="ignore").read()): corr[m.group(1)] = max(corr.get(m.group(1), 0), float(m.group(2)))   # best fit (kept in the _xx files)
CH = os.environ.get("SPEKTRA_PROJECT", ".") + "/upsampler/Chart measurements/"
HR = CH + "HR-1/HR1 2021-01 XYZ-Lab-Spectrum Full chart_Lumariver_Patch-Reader_2024-02-26_15h28_M0_XYZ_Patch-Reader_2024-02-26_15h55_M0.txt"
DT = CH + "CMP DT2/CMP DT2 395 SPECTRAL.txt"; IT = CH + "IT8.7/IT8.7_R190808D55_M0_Patch-Reader_2024-03-13_22h42_M0_Lumariver.txt"
SETS_ALL = [("portra_hr1", HR, "kodak_portra_400", {}), ("gold_hr1", HR, "kodak_gold_200_datasheet", {}), ("ultramax_hr1", HR, "kodak_ultra_max_400_datasheet", {}),
        ("cs400d_hr1", HR, "kodak_vision3_250d_5207", {}), ("cs50d_hr1", HR, "kodak_vision3_50d", {}), ("cs800t_hr1", HR, "kodak_vision3_500t", {"SCENE_ILL": "A"}),
        ("cs400d_dt2", DT, "kodak_vision3_250d_5207", {}), ("cs50d_dt2", DT, "kodak_vision3_50d", {}), ("cs800t_dt2", DT, "kodak_vision3_500t", {"SCENE_ILL": "A"}),
        ("cs800t_led_hr1", HR, "kodak_vision3_500t", {}), ("cs800t_led_dt2", DT, "kodak_vision3_500t", {}),   # 2026-12-01: frames 25 / 26 are D50-LED lit (were in the tungsten sets)
        ("gold_day_sg", os.environ.get("SPEKTRA_PROJECT", ".") + "/analysis/charts/ColorChecker_SG_2024-02-27_M0.cgats.txt", "kodak_gold_200_datasheet", {"SCENE_ILL": "D55"}),
        ("cs50d_it8", IT, "kodak_vision3_50d", {}), ("cs800t_it8", IT, "kodak_vision3_500t", {"SCENE_ILL": "A"})]
SETS = [x for x in SETS_ALL if not os.environ.get("ONLY") or x[0] in os.environ["ONLY"].split(",")]
import numpy as np
rows = []
for name, chart, film, env in SETS:
    ps = sorted(glob.glob(f"charts/{name}_[01][01].npz")) + ([f"charts/{name}.npz"] if os.path.exists(f"charts/{name}.npz") else [])
    best = {}
    for p, fr in [(p, fr) for p in ps for fr in np.load(p, allow_pickle=True)["frames"]]:
        e = dict(os.environ, CHART=chart, **env)
        r = subprocess.run([os.path.expanduser("~/.venvs/spektrafilm/bin/python"), "-W", "ignore", "chain.py", film, p, fr, *os.environ.get("METHODS", "hanatos2025,arctic2026beta04,alchemy2026a4").split(",")], env=e, capture_output=True, text=True)
        out = r.stdout
        def grab(lab):
            m = re.search(rf"^{lab}\s+neutral rms \[([^\]]*)\]\s+colour rms \[([^\]]*)\]\s+all ([\d.]+)(?:.*vs true-spectra path rms ([\d.]+))?", out, re.M)
            return m
        rc = re.search(r"registration corr ([\d.]+)", out); rc = float(rc.group(1)) if rc else 0
        if rc < 0.9 or rc <= best.get(fr, (0,))[0]: continue
        rec = {"set": name, "frame": fr, "corr": rc, "exposure": (re.search(r"offset ([+-][\d.]+)", out) or [None, ""])[1]}
        for lab in ["true spectra"] + os.environ.get("METHODS", "hanatos2025,arctic2026beta04,alchemy2026a4").split(","):
            m = grab(lab)
            if m: rec[lab + " all"] = m.group(3); rec[lab + " vs_true"] = m.group(4) or ""
        if fr in best: rows.remove(best[fr][1])
        best[fr] = (rc, rec); rows.append(rec); print(name, fr, {k: v for k, v in rec.items() if "vs_true" in k or k == "true spectra all"}, flush=True)
keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("set", "frame", "corr", "exposure"), k))
w = csv.DictWriter(open(os.environ.get("OUT", "results.csv"), "w", newline=""), fieldnames=keys); w.writeheader(); w.writerows(rows)
