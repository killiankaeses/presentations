#!/bin/zsh
# A generated picture (Nano Banana) on a pure white background, cropped to its subject, resized, as JPEG.
#   tools/whiten.sh <in> <out.jpg> <max width> [white point, default 242] [x0 x1 y0 y1]
# The white point is the background grey that becomes pure white (lower it if a faint edge shows);
# the crop is four fractions of the picture from the top left (left right top bottom).
# e.g. tools/whiten.sh ~/Downloads/Gemini_Generated_Image_x.jpeg assets/clients/<deck>/pic.jpg 1100 242 .2 .76 .3 .92
source ${0:A:h}/_common.sh
[[ $# -ge 3 ]] || { sed -n '2,6p' $0; exit 1 }
$(helper whiten) "$@"
