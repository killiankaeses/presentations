#!/usr/bin/env python3
"""Taste layer for the deck (7 December 2026), from the design-taste-frontend skill.
Rules: .claude/skills/new-deck/taste.md.

    python3 tools/taste.py deal <deck>            pick where the deck's one or two moments go, and which
                                                  (a random pick, kept in .taste/history.json so decks differ)
    python3 tools/taste.py check <deck>           the rhythm (no structure twice in a row, no long run of
                                                  text-only slides, one or two moments) and the copy-lint
                                                  of dist/<deck>.html; exit 1 when something FAILs
    python3 tools/taste.py icons <name> [...]     fetch real product icons, in colour, into assets/icons/
                                                  (openshift, ansible, kubernetes, argo, gitlab, vault...;
                                                  ui:<glyph> for a plain line glyph)
    python3 tools/taste.py find <word>            which icon names exist for a product

deal and check read the deck file only; check also needs a build (python3 build.py decks/<deck>.json).
copy-lint and the icons come from the design-taste-frontend skill and need Node: its folder is
~/.claude/skills/design-taste-frontend, or TASTE_SKILL=<folder>."""
import json, os, random, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.environ.get('TASTE_SKILL') or os.path.expanduser('~/.claude/skills/design-taste-frontend')
HISTORY = os.path.join(ROOT, '.taste', 'history.json')

# where a moment fits, by layout: (the element, the moments that suit it)
MOMENT_SLOTS = {
    'kit-statement': ('the .ks-h sentence', ['words', 'lines']),
    'im-divider': ('the divider title', ['lines', 'words']),
    'kit-divider': ('the divider title', ['lines', 'words']),
    'kit-figures': ('the figures (class "countup" with data-to)', ['count']),
    'kit-quote': ('the quote', ['words']),
}
MOMENT_HOW = {
    'words': 'data-moment="words" on the element (drop its "rise" class): the words light up one by one',
    'lines': 'data-moment="lines" on the element, lines split with <br> (drop its "rise" class): each line rises from its mask',
    'count': 'the figures count up: <span class="countup" data-to="..." data-suf="...">0</span> (theme/engine.js)',
}
# copy-lint ids that judge a web page, not a deck: numbered steps and figure strips are normal on slides
DECK_SKIP = {'copy-numbered', 'copy-stat-strip'}


def load_deck(name):
    path = os.path.join(ROOT, 'decks', name if name.endswith('.json') else f'{name}.json')
    if not os.path.isfile(path):
        sys.exit(f'no {os.path.relpath(path, ROOT)}')
    return json.load(open(path, encoding='utf-8'))


def slides(deck):
    """The modules that are on, in order: (id, layout, html, own) where own = written for this deck."""
    out = []
    for ch in deck['chapters']:
        for ref in ch['modules']:
            mid, on = (ref, True) if isinstance(ref, str) else (ref['id'], ref.get('on', True))
            if not on:
                continue
            p = os.path.join(ROOT, 'modules', f'{mid}.html')
            html = open(p, encoding='utf-8').read() if os.path.isfile(p) else ''
            html = re.sub(r'<!--(?!#).*?-->', '', html, flags=re.S)   # the kit's comments name the attributes too
            lay = (re.search(r'data-layout="([^"]*)"', html) or [None, ''])[1]
            own = mid.startswith(('decks/', 'clients/'))
            out.append((mid, lay, html, own))
    return out


def has_visual(html):
    body = re.sub(r'<aside class="s-notes".*?</aside>', '', html, flags=re.S)
    return bool(re.search(r'<img\b|data-diagram=|class="[^"]*countup|<svg\b|<!--#include|kx-img|cover_img', body))


def moments_in(html):
    return re.findall(r'data-moment="(\w+)"', html) + (['count'] if 'countup' in html else [])


def history():
    try:
        return json.load(open(HISTORY, encoding='utf-8'))
    except (OSError, ValueError):
        return {'decks': {}}


def deal(name):
    deck = load_deck(name)
    ss = slides(deck)
    cands = [(mid, lay) for mid, lay, _, own in ss if own and lay in MOMENT_SLOTS]
    if not cands:
        print('No slide of this deck can carry a moment yet. Add one where the deck turns: a statement '
              '(kit/statement), a divider, the key figures (kit/figures) or a quote; then deal again.')
        return
    n = 2 if len(ss) >= 15 else 1
    have = [(mid, m) for mid, _, html, own in ss if own for m in moments_in(html)]
    if have:   # moments already on the slides (a count-up, an earlier deal) take their share
        print('Already there: ' + ', '.join(f'{m} ({mid})' for mid, m in have))
        cands = [c for c in cands if c[0] not in {mid for mid, _ in have}]
        n -= len({mid for mid, _ in have})
    if n <= 0 or not cands:
        print('No moment to deal: the deck has its share.'); return
    n = min(n, len(cands))
    h = history()
    recent = [m for d, ms in h['decks'].items() if d != deck['id'] for m in ms][-4:]
    rng = random.Random()
    picks = rng.sample(cands, n)
    dealt = []
    for mid, lay in picks:
        where, kinds = MOMENT_SLOTS[lay]
        html = next(h for m2, _, h, _ in ss if m2 == mid)
        if lay in ('im-divider', 'kit-divider') and '<br' not in (re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S) or [None, ''])[1]:
            kinds = [k for k in kinds if k != 'lines'] or kinds
        title = re.sub(r'<[^>]+>', ' ', (re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S) or [None, ''])[1])
        if 'divider' in lay and len(title.split()) < 4:
            kinds = [k for k in kinds if k != 'words'] or kinds
        fresh = [k for k in kinds if k not in recent and k not in dealt] or [k for k in kinds if k not in dealt] or kinds
        dealt.append(rng.choice(fresh))
    print(f'{deck["id"]}: {len(ss)} slides, {n} moment{"s" if n > 1 else ""} dealt')
    for (mid, lay), kind in zip(picks, dealt):
        print(f'  {mid}  ({MOMENT_SLOTS[lay][0]}): {kind}\n      {MOMENT_HOW[kind]}')
    print('Every other slide keeps its plain entrance ("rise"). Write the deal in the outline.')
    h['decks'][deck['id']] = dealt
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    json.dump(h, open(HISTORY, 'w', encoding='utf-8'), indent=1)


def lint(deck):
    out = os.path.join(ROOT, deck.get('output', f'dist/{deck["id"]}.html'))
    lint = os.path.join(SKILL, 'scripts', 'copy-lint.mjs')
    if not os.path.isfile(out):
        print(f'  copy: no {os.path.relpath(out, ROOT)}, build the deck first'); return 0
    if not os.path.isfile(lint):
        print(f'  copy: not checked, the design-taste-frontend skill is not at {SKILL} (TASTE_SKILL=<folder>)'); return 0
    try:
        r = subprocess.run(['node', lint, out, '--kind', 'service'], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f'  copy: not checked ({e})'); return 0
    blocks, cur = [], []
    for line in r.stdout.splitlines():
        if re.match(r'\s{2}(FAIL|WARN|INFO)\s', line):
            if cur: blocks.append(cur)
            cur = [line]
        elif cur:
            cur.append(line)
    if cur: blocks.append(cur)
    keep = [b for b in blocks if b[0].split()[1] not in DECK_SKIP]
    fails = sum(1 for b in keep if b[0].split()[0] == 'FAIL')
    print(f'  copy: {fails} FAIL, {sum(1 for b in keep if b[0].split()[0] == "WARN")} WARN (copy-lint, '
          f'{", ".join(sorted(DECK_SKIP))} left out: normal on slides)')
    for b in keep:
        print('\n'.join('  ' + l for l in b))
    return fails


def check(name):
    deck = load_deck(name)
    ss = slides(deck)
    fails, warns = 0, []
    # 1. no structure twice in a row among the slides written for this deck
    for (a, la, _, oa), (b, lb, _, ob) in zip(ss, ss[1:]):
        if la and la == lb and (oa or ob):
            warns.append(f'same layout twice in a row ({la}): {a} then {b}. Change one for another kit slide or a variant')
    # 2. no run of three slides of words only
    run = []
    for mid, lay, html, own in ss + [('', '', '<img>', True)]:
        if own and not has_visual(html) and 'divider' not in lay:
            run.append(mid)
            continue
        if len(run) >= 3:
            warns.append(f'{len(run)} slides of words only in a row: {", ".join(run)}. Give one a photo, a diagram or figures')
        run = []
    # 3. one or two moments
    ms = [(mid, m) for mid, _, html, own in ss if own for m in moments_in(html)]
    kinds = sorted({m for _, m in ms})
    if not ms:
        warns.append('no moment: python3 tools/taste.py deal ' + deck['id'])
    elif len({mid for mid, _ in ms}) > 2:
        warns.append(f'moments on {len({mid for mid, _ in ms})} slides ({", ".join(kinds)}): two at most, or none stands out')
    # 4. the diagrams' icons are files
    for mid, _, html, _ in ss:
        for icon in re.findall(r'"icon"\s*:\s*"(assets/[^"]+)"', html):
            if not os.path.isfile(os.path.join(ROOT, icon)):
                fails += 1
                print(f'  FAIL {mid}: diagram icon {icon} missing (python3 tools/taste.py icons <name>)')
    print(f'{deck["id"]}: {len(ss)} slides, {sum(1 for s in ss if has_visual(s[2]))} with a visual, '
          f'moments: {", ".join(f"{m} ({mid})" for mid, m in ms) or "none"}')
    for w in warns:
        print('  WARN ' + w)
    fails += lint(deck)
    print('TASTE: ' + ('FAIL' if fails else 'PASS' if not warns else 'PASS with warnings'))
    return 1 if fails else 0


def icons(names, find=False):
    tool = os.path.join(SKILL, 'scripts', 'icons.mjs')
    if not os.path.isfile(tool):
        sys.exit(f'the design-taste-frontend skill is not at {SKILL} (TASTE_SKILL=<folder>)')
    args = ['node', tool, 'find', *names] if find else \
           ['node', tool, 'fetch', *names, '--out', os.path.join(ROOT, 'assets', 'icons'), '--colour']
    r = subprocess.run(args, text=True)
    if not find and r.returncode == 0:
        print('In a diagram: "icon":"assets/icons/<name>.svg" (ui:<glyph> is saved as ui-<glyph>.svg). '
              'Sources and licences: assets/icons/icons-credits.json.')
    return r.returncode


def main(argv):
    if len(argv) < 2 or argv[0] not in ('deal', 'check', 'icons', 'find'):
        print(__doc__); return 1
    cmd, rest = argv[0], argv[1:]
    if cmd == 'deal': return deal(rest[0]) or 0
    if cmd == 'check': return check(rest[0])
    return icons(rest, find=(cmd == 'find'))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
