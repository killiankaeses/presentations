#!/bin/zsh
# Screenshots of slides at 1920x1080, as they look on screen at rest (reduced motion: the end state,
# never a frame of an entrance animation).
#   tools/shot.sh <deck-id> <outdir> <slide numbers...>      e.g. tools/shot.sh red-hat-nl /tmp/shots 1 2 6
# Writes <outdir>/s<N>.png. A slide number counts the modules that are on, as the deck does.
# SCALE=0.5 tools/shot.sh ... writes half-size images (960x540), enough to check a layout.
source ${0:A:h}/_common.sh
id=$1; out=$2; shift 2
[[ -n $id && -n $out && $# -gt 0 ]] || { echo "tools/shot.sh <deck-id> <outdir> <slide numbers...>"; exit 1 }
[[ -f $root/dist/$id.html ]] || { echo "no dist/$id.html: run python3 build.py decks/$id.json first"; exit 1 }
mkdir -p $out
for n in "$@"; do
  "$chrome" --headless=new --user-data-dir=$profile --hide-scrollbars --window-size=1920,1080 --force-device-scale-factor=${SCALE:-1} --force-prefers-reduced-motion \
    --virtual-time-budget=6000 --screenshot=$out/s$n.png "file://$root/dist/$id.html#$n" 2>/dev/null
done
ls $out
