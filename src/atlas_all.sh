#!/bin/sh
# Render all atlas sheets into docs/atlas/ and collect header metrics into docs/atlas/metrics.json.
# env: SPEKTRA_LUTS, SPEKTRA_WORK (see atlas.py)
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
echo "{" > docs/atlas/metrics.json; first=1
for t in athanor2026beta1 arctic2026beta04 hanatos2026; do
  for fr in "kodak_portra_400_datasheet D55 portra400_D55" "kodak_portra_400_datasheet A portra400_A" "kodak_gold_200_datasheet D55 gold200_D55" "kodak_vision3_250d_5207 D55 vision3_250d_D55" "kodak_vision3_500t A vision3_500t_A"; do
    set -- $fr
    m=$($PY -W ignore src/atlas.py film $t $1 $2 docs/atlas/film_${3}__${t}.jpg | tail -1)
    [ $first = 1 ] || echo "," >> docs/atlas/metrics.json; first=0
    printf '"%s__%s": %s' "$3" "$t" "$(echo "$m" | sed "s/'/\"/g")" >> docs/atlas/metrics.json
    echo "$3 $t done"
  done
  $PY -W ignore src/atlas.py char $t docs/atlas/char__${t}.jpg > /dev/null; echo "char $t done"
done
echo "}" >> docs/atlas/metrics.json
