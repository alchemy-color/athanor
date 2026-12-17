#!/bin/sh
# Athanor 2027 (2026-12-17): the whole table in one regularised, colour-exact solve (src/athanor2027/), then beta 2.1's
# rim (rim3.py, 0.9 / 0.08) and colour fix (expfix.py). Writes tables/athanor2027_reflectance_xy_tc.{npy,toml}.
# env: PY (spektrafilm's Python), SPEKTRA_WORK (public data in $SPEKTRA_WORK/upsampler/public, see fetch_public_data.py;
# caches in $SPEKTRA_WORK/athanor2027 or $A27), SPEKTRA_LUTS (only for evaluation).
set -e
cd "$(dirname "$0")/athanor2027"; PY=${PY:-python}; A27=${A27:-${SPEKTRA_WORK:-$HOME/SpektraWork}/athanor2027}; export A27
[ -f "$A27/data27.npz" ] || $PY -W ignore data27.py        # training and test sets, as beta 2.1 (HR-1 pooled, tails completed)
$PY -W ignore build.py athanor2027 ../../tables mu=10 beta=550 w_aces=6 w_cie=6 w_morimoto=6 w_issa_train=3 w_nist=3 leafw=1.5
echo "Athanor 2027 built; held-out scores: $PY athanor2027/hold.py check mu=10 beta=550 w_aces=6 w_cie=6 w_morimoto=6 w_issa_train=3 w_nist=3 leafw=1.5"
