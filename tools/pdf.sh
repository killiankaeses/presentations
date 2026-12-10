#!/bin/zsh
# Print a built deck to PDF as the PDF button does, without the print dialog,
# then render every page to PNG with the engine Preview uses.
#   tools/pdf.sh <deck-id> [<outdir>]
# Writes <outdir>/<deck-id>.pdf and <outdir>/pages/p01.png ... (half size, 960x540).
# Without <outdir>, a new folder under $TMPDIR. Build the deck first: python3 build.py decks/<deck-id>.json
source ${0:A:h}/_common.sh
id=$1
[[ -n $id ]] || { echo "tools/pdf.sh <deck-id> [<outdir>]"; exit 1 }
[[ -f $root/dist/$id.html ]] || { echo "no dist/$id.html: run python3 build.py decks/$id.json first"; exit 1 }
out=${2:-$(mktemp -d ${TMPDIR:-/tmp}/deck-pdf.XXXXXX)}
mkdir -p $out/pages
render=$(helper render_pdf) || exit 1
python3 -I $here/print_copy.py $root/dist/$id.html $out/$id.print.html
"$chrome" --headless=new --disable-gpu --no-first-run --no-default-browser-check --user-data-dir=$profile \
  --no-pdf-header-footer --virtual-time-budget=15000 --print-to-pdf=$out/$id.pdf "file://$out/$id.print.html" >/dev/null 2>&1
$render $out/$id.pdf $out/pages 0.5
echo "$out/$id.pdf"
