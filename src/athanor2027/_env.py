"""Paths for the Athanor 2027 scripts. Defaults: the repository this file is in; caches in $SPEKTRA_WORK/athanor2027 (env A27).
env: SPEKTRA_LUTS (spektrafilm's data/luts/spectral_upsampling, for the reference tables), SPEKTRA_WORK (public data in
$SPEKTRA_WORK/upsampler/public, as src/build_alchemy2026_a8.py), SPEKTRA_PROJECT (only fol.py: the author's sample frames)."""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.environ.setdefault("REPO", REPO)
os.environ.setdefault("SPEKTRA_WORK", os.path.expanduser("~/SpektraWork"))
os.environ.setdefault("A27", os.path.join(os.environ["SPEKTRA_WORK"], "athanor2027"))
os.environ.setdefault("GE_SPECTRUM", REPO + "/data/illuminants/GE_tungsten_2580K.cgats.txt")
os.environ.setdefault("SG_FILE", REPO + "/data/charts/ColorChecker_SG_i1Pro3_M0.cgats.txt")
os.makedirs(os.environ["A27"] + "/cand", exist_ok=True)
