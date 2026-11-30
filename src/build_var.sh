#!/bin/sh
# Test variant of beta 2; knobs via env (A8_POOL, A8_POOL_NAT, A8_BW). usage: build_var.sh <tag>
set -e
cd "$(dirname "$0")"; PY=${PY:-python}; V=${SPEKTRA_LUTS}; T=$1
mk_toml(){ sed "s/alchemy2026a4/$1/g; s/(alpha 4)/($2)/" "$V/alchemy2026a4_reflectance_xy_tc.toml" > "$V/$1_reflectance_xy_tc.toml"; cp "$1_reflectance_xy_tc.npy" "$V/"; }
$PY -W ignore build_alchemy2026_a8.py --tails --tag ${T}ref_raw | tail -1; mk_toml ${T}ref_raw "$T ref raw"
$PY -W ignore smooth_all_a7.py ${T}ref_raw 0.05 300 ${T}ref | tail -1
$PY -W ignore build_alchemy2026_a8.py --public --clean --issa 2000 --tails --tag ${T}_raw | tail -1; mk_toml ${T}_raw "$T raw"
$PY -W ignore smooth_all_a7.py ${T}_raw 0.3 300 ${T}_s | tail -1
A10_UNBLENDED="$PWD/${T}_s_reflectance_xy_tc.npy" A8_TABLE="$PWD/${T}ref_reflectance_xy_tc.npy" $PY -W ignore blend_purple.py 0.6 0.2 ${T}_p | tail -1
$PY -W ignore -c "import numpy as np; np.save('${T}_p_reflectance_xy_tc.npy', np.load('$V/${T}_p_reflectance_xy_tc.npy'))"
$PY -W ignore rim.py ${T}_p_reflectance_xy_tc.npy ${T}_r_reflectance_xy_tc.npy 0.9 0.99 | tail -2
$PY -W ignore fixcolour.py ${T}_r_reflectance_xy_tc.npy v_${T}_reflectance_xy_tc.npy | tail -1
cp v_${T}_reflectance_xy_tc.npy "$V/"; sed "s/athanor2026beta1/v_${T}/g" "$V/athanor2026beta1_reflectance_xy_tc.toml" > "$V/v_${T}_reflectance_xy_tc.toml"
echo "$T built"
