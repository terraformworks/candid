#!/bin/bash
# sheet.sh <out.jpg> <cols> <width> <img...>: tile images into one sheet; pads the last row with blank tiles.
out=$1; cols=$2; w=$3; shift 3
n=$#; [ "$n" -lt 1 ] && { echo "need images"; exit 1; }
h=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$1" | awk -F, -v w="$w" '{printf "%d", int(w*$2/$1/2)*2}')
rows=$(( (n + cols - 1) / cols )); total=$(( rows * cols ))
args=""; fl=""; st=""; i=0
for f in "$@"; do args="$args -i $f"; fl="$fl[$i]scale=$w:$h[s$i];"; st="$st[s$i]"; i=$((i+1)); done
while [ $i -lt $total ]; do args="$args -f lavfi -i color=c=0x111111:s=${w}x${h}:d=1"; fl="$fl[$i]null[s$i];"; st="$st[s$i]"; i=$((i+1)); done
if [ $total -eq 1 ]; then ffmpeg -y -loglevel error $args -vf "scale=$w:$h" -frames:v 1 -q:v 3 "$out"; else
ffmpeg -y -loglevel error $args -filter_complex "${fl}${st}xstack=inputs=$total:grid=${cols}x${rows}" -frames:v 1 -q:v 3 "$out"; fi
