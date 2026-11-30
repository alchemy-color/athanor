#!/bin/sh
# Athanor 2026 beta 2: tails completed from real materials (tails.py), rim blended into a bounded smooth spectrum (rim.py).
set -e
export A8_POOL=${A8_POOL:-4}   # HR-1 pooled: one mean spectrum per group of colours within dE00 4 (user idea 2026-11-30); SG kept as measured
cd "$(dirname "$0")"; PY=${PY:-python}; V=${SPEKTRA_LUTS}
mk_toml(){ sed "s/alchemy2026a4/$1/g; s/(alpha 4)/($2)/" "$V/alchemy2026a4_reflectance_xy_tc.toml" > "$V/$1_reflectance_xy_tc.toml"; cp "$1_reflectance_xy_tc.npy" "$V/"; }
$PY -W ignore build_alchemy2026_a8.py --tails --tag b2ref_raw | tail -1; mk_toml b2ref_raw "beta 2 reference raw"
$PY -W ignore smooth_all_a7.py b2ref_raw 0.05 300 b2ref | tail -1
$PY -W ignore build_alchemy2026_a8.py --public --clean --issa 2000 --tails --tag b2_raw | tail -1; mk_toml b2_raw "beta 2 raw"
$PY -W ignore smooth_all_a7.py b2_raw 0.3 300 b2_s | tail -1
A10_UNBLENDED="$PWD/b2_s_reflectance_xy_tc.npy" A8_TABLE="$PWD/b2ref_reflectance_xy_tc.npy" $PY -W ignore blend_purple.py 0.6 0.2 b2_p | tail -1
$PY -W ignore -c "import numpy as np; np.save('b2_p_reflectance_xy_tc.npy', np.load('$V/b2_p_reflectance_xy_tc.npy'))"
$PY -W ignore rim.py b2_p_reflectance_xy_tc.npy b2_r_reflectance_xy_tc.npy 0.9 0.99 | tail -2
$PY -W ignore fixcolour.py b2_r_reflectance_xy_tc.npy athanor2026beta2_reflectance_xy_tc.npy | tail -1
cp athanor2026beta2_reflectance_xy_tc.npy "$V/"; sed 's/athanor2026beta1/athanor2026beta2/g; s/^title = .*/title = "Athanor 2026 beta 2, Paulo Cunha Martins - Alchemy Color, CC BY-SA 4.0"/' "$V/athanor2026beta1_reflectance_xy_tc.toml" > "$V/athanor2026beta2_reflectance_xy_tc.toml"
echo "beta 2 built"
