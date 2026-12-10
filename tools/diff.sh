#!/bin/zsh
# Compare two sets of pages from tools/pdf.sh, page by page.
#   tools/diff.sh <outdir-before> <outdir-after>
# Prints, per page, the share of pixels that changed and where. 0.00% everywhere: nothing moved.
source ${0:A:h}/_common.sh
[[ -d $1/pages && -d $2/pages ]] || { echo "tools/diff.sh <outdir-before> <outdir-after> (folders written by tools/pdf.sh)"; exit 1 }
diff=$(helper png_diff) || exit 1
$diff $1/pages $2/pages
