"""Copy a built deck so that it opens straight into its PDF layout.
   python3 -I tools/print_copy.py <dist/deck.html> <out.html>
The copy fires beforeprint on load, as the PDF button does, so the engine
prepares the page itself (print-mode, rings at 1920x1080, count-ups filled)."""
import sys
src, out = sys.argv[1], sys.argv[2]
with open(src, encoding='utf-8') as f:
    s = f.read()
js = "window.addEventListener('load',function(){window.dispatchEvent(new Event('beforeprint'));});"
i = s.rfind('</body>')
with open(out, 'w', encoding='utf-8') as f:
    f.write(s[:i] + '<script>' + js + '</script>' + s[i:])
