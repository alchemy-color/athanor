#!/bin/zsh
# Render every image sample and comparator frame (README section 5.3, docs/compare.html): Kodak UltraMax 400 (datasheet
# build) on Kodak Portra Endura, three upsamplers side by side into figures/samples/<id>.jpg and one unlabelled tile per
# upsampler into docs/img/<id>__<upsampler>.jpg.
# usage: render_samples_all.sh [athanor table id] [samples dir] [3-up dir] [tiles dir] [upsamplers]
# Pre-adjustment: S-Log3 video frames are auto-exposed to 18 % grey, then --ev; DaVinci Intermediate frames (graded video
# frames and raw stills developed to DaVinci Wide Gamut) get a plain -1.5 EV; the synthetic chart is untouched, with input
# gamut compression strength 1. Portraits 5 and 6 are 2:3 crops of landscape stills.
# env: PY, SPEKTRA_PROJECT (tools/ and samples/)
cd "$(dirname "$0")/.."; R=$PWD; PY=${PY:-python}
A=${1:-athanor2027}; S=${2:-$SPEKTRA_PROJECT/samples}; F=${3:-$R/figures/samples}; T=${4:-$R/docs/img}; U=${5:-hanatos2026vkdt,arctic,$A}
mkdir -p "$F" "$T"
r(){ $PY -W ignore src/render_photos.py "$F/$1.jpg" "$S/$2" --input $3 --wb 0 ${=4} --width ${5:-960} --film kodak_ultra_max_400_datasheet --paper kodak_portra_endura --ups $U --tiles "$T/$1" 2>&1 | tail -1; }
r various_greens_sky "various greens + sky.tif" slog3 "--ev 0.5"
r orchard "hanatos and arctic greens turn to yellow.tif" slog3 "--ev 0.2"
r quince "Quince.tif" slog3 "--ev -0.5"
r goat_green_hand "goat+green+hand.tif" slog3 "--ev -1"
r phacelia "greens and flowers.tif" slog3 "--ev -0.5"
r poppy "Deep red.tif" slog3 "--ev -0.5"
r raspberries "Deep red and green.tif" slog3 "--ev -0.5"
r goat "Goat.tif" slog3 "--ev -0.5"
r hand_blue_cloth "Skintone and blues.tif" slog3 "--ev -0.5"
r sky "Sky.tif" slog3 "--ev 0.8"
r sky_greens_dark_neutral "Sky, greens, dark neutral.tif" slog3 "--ev -0.15"
r bicycle_sky_green "bicycle + sky + green.tif" slog3 "--ev -0.15"
r deep_blue_sky_pastel_yellow "Deep blue sky + pastel yellow.tif" di "--ev -1.5"
r red_jacket "red jacket.tif" di "--ev -1.5"
r fruits_vegetables "Fruits and vegetables.tif" di "--ev -1.5"
r portrait_1 "Photo Album 5 - 01.tif" di "--ev -1.5" 640
r portrait_2 "Photo Album 5 - 02.tif" di "--ev -1.5" 691
r portrait_3 "Photo Album 5 - 03.tif" di "--ev -1.5" 748
r portrait_4 "Photo Album 5 - 04.tif" di "--ev -1.5" 729
r portrait_5 "Photo Album 5 - 05.tif" di "--ev -1.5 --crop ${P5:-1689,0,4121,3648}" 810
r portrait_6 "Photo Album 5 - 06.tif" di "--ev -1.5 --crop ${P6:-1440,0,3744,3456}" 768
r portrait_7 "Photo Album 5 - 07.tif" di "--ev -1.5" 729
r portrait_8 "Photo Album 5 - 08.tif" di "--ev -1.5" 729
r synthetic "Synthetic DWG:DI 100 nits.tif" di "--igs 1"
