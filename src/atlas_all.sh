#!/bin/sh
# Render all atlas sheets for one Athanor version (with Arctic 2026 and Hanatos 2026 beside it) into docs/atlas/<dir>/,
# 600-px thumbnails into docs/atlas/<dir>/thumbs/, and the header metrics into docs/atlas/<dir>/metrics.json.
# usage: atlas_all.sh <athanor table id> <dir>     e.g. atlas_all.sh athanor2026beta2 beta2
# env: SPEKTRA_LUTS, SPEKTRA_WORK (see atlas.py)
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}; A=$1; D=docs/atlas/$2; mkdir -p $D/thumbs
echo "{" > $D/metrics.json; first=1
for t in $A arctic2026beta04 hanatos2026; do
  for fr in "kodak_portra_400_datasheet D55 portra400_D55" "kodak_portra_400_datasheet A portra400_A" "kodak_ultra_max_400_datasheet D55 ultramax400_D55" "kodak_gold_200_datasheet D55 gold200_D55" "kodak_vision3_250d_5207 D55 vision3_250d_D55" "kodak_vision3_500t A vision3_500t_A"; do
    set -- $fr
    m=$($PY -W ignore src/atlas.py film $t $1 $2 $D/film_${3}__${t}.jpg | tail -1)
    [ $first = 1 ] || echo "," >> $D/metrics.json; first=0
    printf '"%s__%s": %s' "$3" "$t" "$(echo "$m" | sed "s/'/\"/g")" >> $D/metrics.json
    echo "$3 $t done"
  done
  $PY -W ignore src/atlas.py char $t $D/char__${t}.jpg > /dev/null; echo "char $t done"
done
echo "}" >> $D/metrics.json
$PY -c "
import glob, os; from PIL import Image
for f in glob.glob('$D/*.jpg'):
    im = Image.open(f); im.thumbnail((600, 600)); im.save('$D/thumbs/' + os.path.basename(f), quality=85)"
