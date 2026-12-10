#!/usr/bin/env python3
"""Make the 3D icons a client deck still lacks, in the client's colour, with Nano Banana through the API.

    python3 tools/icons.py <deck>            every icon the build lists as missing for decks/<deck>.json
    python3 tools/icons.py <deck> pin shield only these
    python3 tools/icons.py <deck> --redo pin redo one even if it exists (it drifted)

Killian's rule (2 November 2026): in a client or partner deck every 3D illustration has its accent in the
client's logo colour. The colour is client.color in the deck file, its name client.color_name ("deep blue").
Each icon is asked with the default Red Poppy icon of the same name as a reference, so the object, the framing
and the light stay those of the family; the objects are listed in .claude/skills/new-deck/icons.md.
Saved as 256 x 256 PNG in the deck's "icons3d" folder; the full-size answers and PROMPTS.md go to its src/.
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import nano  # noqa: E402
from build import Build  # noqa: E402

ICONS_MD = os.path.join(os.path.dirname(ROOT), '.claude', 'skills', 'new-deck', 'icons.md')
PROMPT = ('Redraw this 3D icon exactly: same object, same soft matte clay style, same framing, light and light grey '
          'background with its soft circular vignette. Change only the accent colour: the parts in coral red become '
          '{name} ({hex}). The object is {obj}. White and very light grey stay as they are. '
          'No text, no letters, no logo, no other colours.')


def objects():
    rows = re.findall(r'^\| ([\w-]+)\.png \| (.+?) \|$', open(ICONS_MD, encoding='utf-8').read(), re.M)
    return dict(rows)


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    slug, rest = argv[0], argv[1:]
    redo = '--redo' in rest
    names = [a for a in rest if a != '--redo']
    deck_path = os.path.join(ROOT, 'decks', f'{slug}.json')
    deck = json.load(open(deck_path, encoding='utf-8'))
    own, client = deck.get('icons3d'), deck.get('client') or {}
    if not own:
        sys.exit(f'decks/{slug}.json has no "icons3d" folder: an internal deck keeps the Red Poppy set')
    hexc = client.get('color')
    if not hexc or hexc.upper() == '#3C3C3A':
        sys.exit('Set client.color (the logo\'s main colour) and client.color_name in the deck file first')
    cname = client.get('color_name', 'the colour')
    if not names:
        b = Build(deck_path)
        b.run(write=False)
        names = sorted(n[:-4] for n in b.missing_icons)
    objs = objects()
    os.makedirs(os.path.join(ROOT, own), exist_ok=True)
    made = 0
    for n in names:
        out = os.path.join(ROOT, own, f'{n}.png')
        if os.path.exists(out) and not redo:
            continue
        ref = os.path.join(ROOT, 'assets', 'icons3d', f'{n}.png')
        if not os.path.isfile(ref):
            print(f'{n}: no default icon to start from; make it in Red Poppy first (icons.md)')
            continue
        src = os.path.join(ROOT, own, 'src', f'{n}.png')  # the full-size answer, kept with PROMPTS.md
        nano.generate(PROMPT.format(name=cname, hex=hexc, obj=objs.get(n, n.replace('-', ' '))), src, '1:1', [ref])
        subprocess.run(['sips', '-Z', '256', '-s', 'format', 'png', src, '--out', out], check=True, capture_output=True)
        made += 1
    print(f'{made} icon(s) made in {own}. Put them beside the default set and redo any that drifted: --redo <name>')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
