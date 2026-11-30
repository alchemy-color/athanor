#!/bin/sh
# Athanor 2026 beta 2.1 (2026-11-30): beta 2's training and smoothing, with the rim rebuilt by rim3.py (deterministic mix of
# the table at d = 0.9 and the 5 nm locus spectrum along each ray from white; outside cells take their ray's locus
# spectrum) after Hanatos' wavelength-sweep report. Needs b2_p from build_beta2.sh (same env, A8_POOL=4).
set -e
cd "$(dirname "$0")"; PY=${PY:-python}; V=${SPEKTRA_LUTS}
[ -f b2_p_reflectance_xy_tc.npy ] || sh build_beta2.sh
$PY -W ignore rim3.py b2_p_reflectance_xy_tc.npy b21_r_reflectance_xy_tc.npy 0.9 0.08 | tail -1
$PY -W ignore fixcolour.py b21_r_reflectance_xy_tc.npy athanor2026beta2_1_reflectance_xy_tc.npy | tail -1
cp athanor2026beta2_1_reflectance_xy_tc.npy "$V/"; sed 's/athanor2026beta2/athanor2026beta2_1/g; s/Athanor 2026 beta 2,/Athanor 2026 beta 2.1,/' "$V/athanor2026beta2_reflectance_xy_tc.toml" > "$V/athanor2026beta2_1_reflectance_xy_tc.toml"
echo "beta 2.1 built"
