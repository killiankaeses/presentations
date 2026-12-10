#!/usr/bin/env python3
"""Assemble a deck from its modules.

    python3 build.py                        build every deck in decks/
    python3 build.py decks/demo.json        build one deck
    python3 build.py --check                report TODOs, missing files and unused modules, write nothing
    python3 build.py --list                 list every module in modules/ with its name and layout
    python3 build.py --new-client acme "ACME" [--heard]   start a client deck on Killian's base (decks/client-base.json)
    python3 build.py --new q4-review "Q4 Review" [--client "Red Hat"]
                                            start any deck, internal or external: decks/q4-review.json,
                                            modules/decks/q4-review/, the kit cover and closing
    python3 build.py --add q4-review kit/roadmap [--as plan] [--chapter "The plan"]
                                            add a slide to a deck: a kit slide is copied into the deck's
                                            own folder to be rewritten, any other module is shared as is
    python3 build.py --catalogue            every module in one deck, its id on each slide: dist/catalogue.html

A deck file (decks/<deck>.json) lists its chapters, the modules in each chapter
(on by default, or {"id": ..., "on": false} to ship it switched off) and its
presets. The output is one self-contained HTML file in dist/: fonts, images,
styles and scripts are inlined, so it opens offline and can be mailed as is.

A module (modules/<group>/<name>.html) is one <section class="slide"> with
data-name, data-layout, data-says and data-min (minutes). The build adds the
logos, the footer, data-id and data-chapter, and pulls in layouts/<layout>.css.
A module with data-sample still holds the kit's sample text: in a deck it shows
a TODO marker until the text is rewritten and the attribute removed.

What is yours stays in local/, which git never shares: local/modules/<id>.html
replaces modules/<id>.html in every build, so a shared module can carry sample
content while your own decks keep the real one. people.json (your colleagues and
their contacts) adds to and overrides people.example.json.
Python 3 standard library only.
"""
import base64, datetime, glob, json, mimetypes, os, re, shutil, sys
from html import escape as html_escape

ROOT = os.path.dirname(os.path.abspath(__file__))
MIME = {'.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
        '.webp': 'image/webp', '.gif': 'image/gif', '.woff2': 'font/woff2'}
TASTE_JS_SLOT = '<!--taste-js-->'
THEME = ['theme/base.css', 'theme/brand-2026.css', 'theme/components.css', 'theme/modular.css']

BAR = '''<div id="bar">
  <button class="bbtn" id="prev" type="button" title="Previous (left arrow)" aria-label="Previous slide"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M15 6l-6 6 6 6"/></svg></button>
  <span class="pnum"><span id="cur">1</span> / <span id="tot">1</span></span>
  <button class="bbtn" id="next" type="button" title="Next (right arrow)" aria-label="Next slide"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg></button>
  <span class="sep"></span>
  <div id="dots"></div>
  <span class="sep"></span>
  <button class="bbtn" id="mods" type="button" title="Modules (M)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="7" height="7" rx="1.5"/><rect x="14" y="4" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 17.5h7M17.5 14v7"/></svg><span>Modules</span></button>
  <button class="bbtn" id="present" type="button" title="Present (F)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 9V5a1 1 0 0 1 1-1h4M20 9V5a1 1 0 0 0-1-1h-4M4 15v4a1 1 0 0 0 1 1h4M20 15v4a1 1 0 0 1-1 1h-4"/></svg><span>Present</span></button>
  <button class="bbtn" id="pdf" type="button" title="Print to PDF"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9V2h12v7M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2M6 14h12v8H6z"/></svg><span>PDF</span></button>
</div>'''

SELECTOR = '''<aside id="modsel" aria-hidden="true" aria-label="Modules">
  <div class="ms-head">
    <div class="ms-title"><b>Modules</b> of this deck<span class="ms-deck">{title}</span></div>
    <button type="button" class="ms-x" aria-label="Close">&times;</button>
  </div>
  <div class="ms-sum"><b id="ms-count">0</b> of <span id="ms-total">0</span> modules on &middot; about <b id="ms-min">0</b> min<span class="ms-warn"></span></div>
  <div class="ms-presets"><span class="ms-pl">Presets</span><div class="ms-pp"></div></div>
  <div class="ms-tools">
    <button type="button" class="ms-tool" data-tool="all">Show all</button>
    <button type="button" class="ms-tool" data-tool="none">Hide all</button>
    <button type="button" class="ms-tool" data-tool="reset">Reset to default</button>
  </div>
  <ol class="ms-list"></ol>
  <div class="ms-foot">Tick to show, drag or use the arrows to reorder, click a name to go there.
    Saved in this browser. <kbd>M</kbd> opens and closes this panel, <kbd>N</kbd> the speaker notes.</div>
</aside>
<div id="toast" role="status" aria-live="polite"></div>'''


LOCAL = 'local'


def module_rel(mid):
    """The file a module id reads: your own copy in local/modules/ when there is one, else modules/."""
    own = f'{LOCAL}/modules/{mid}.html'
    return own if os.path.isfile(os.path.join(ROOT, own)) else f'modules/{mid}.html'


def module_ids():
    """Every module id, shared (modules/) and your own (local/modules/)."""
    ids = set()
    for base in ('modules', f'{LOCAL}/modules'):
        top = os.path.join(ROOT, base)
        ids.update(os.path.relpath(p, top)[:-5] for p in glob.glob(os.path.join(top, '**', '*.html'), recursive=True))
    return sorted(ids)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


# ---------- comments: notes for the authors, never shipped inside a deck ----------
JS_REGEX_AFTER = set('(,=:[!&|?{};+-*%<>~^')
JS_REGEX_WORDS = {'return', 'typeof', 'case', 'in', 'of', 'void', 'delete', 'throw', 'new', 'else', 'do', 'yield', 'await', 'instanceof'}


def strip_css_comments(src):
    """CSS without its /* comments */; strings are kept as they are."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in '"\'':
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == '\\' else 1
            out.append(src[i:j + 1]); i = j + 1
        elif src.startswith('/*', i):
            j = src.find('*/', i + 2)
            i = n if j < 0 else j + 2
            out.append(' ')
        else:
            out.append(c); i += 1
    return ''.join(out)


def strip_js_comments(src):
    """JavaScript without its // and /* comments */. Strings, template literals and regular expression
    literals are copied as they are; a block comment that spans lines becomes a line break, so automatic
    semicolon insertion reads the code as before."""
    out, i, n, last = [], 0, len(src), ''

    def prev_word():
        m = re.search(r'([A-Za-z_$][\w$]*)\s*$', ''.join(out[-40:]))
        return m.group(1) if m else ''

    while i < n:
        c = src[i]
        if c in '"\'`':
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == '\\' else 1
            out.append(src[i:j + 1]); i = j + 1; last = c
        elif src.startswith('//', i):
            j = src.find('\n', i)
            i = n if j < 0 else j
        elif src.startswith('/*', i):
            j = src.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append('\n' if '\n' in src[i:j] else ' '); i = j
        elif c == '/' and (last == '' or last in JS_REGEX_AFTER or prev_word() in JS_REGEX_WORDS):
            j, in_class = i + 1, False
            while j < n and src[j] != '\n':
                if src[j] == '\\':
                    j += 2; continue
                if src[j] == '[':
                    in_class = True
                elif src[j] == ']':
                    in_class = False
                elif src[j] == '/' and not in_class:
                    j += 1; break
                j += 1
            while j < n and (src[j].isalpha()):
                j += 1
            out.append(src[i:j]); i = j; last = '/'
        else:
            out.append(c)
            if not c.isspace():
                last = c
            i += 1
    return ''.join(out)


def strip_markup_comments(html):
    """Module markup without <!-- comments --> (not <!--#include, already resolved); the <style> and
    <script> blocks inside it lose their own comments. A JSON script is left untouched."""
    parts = re.split(r'(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>)', html, flags=re.S | re.I)
    for k, part in enumerate(parts):
        if k % 2 == 0:
            parts[k] = re.sub(r'<!--(?!#).*?-->', '', part, flags=re.S)
            continue
        m = re.match(r'(<(script|style)\b[^>]*>)(.*)(</\2>)$', part, flags=re.S | re.I)
        if not m or 'application/json' in m.group(1):
            continue
        body = strip_css_comments(m.group(3)) if m.group(2).lower() == 'style' else strip_js_comments(m.group(3))
        parts[k] = m.group(1) + body + m.group(4)
    return ''.join(parts)


class Build:
    def __init__(self, deck_path, deck=None, catalogue=False):
        self.uses_taste, self.uses_diagram, self.diagram_icons = False, False, {}
        self.deck_path = deck_path
        self.deck = deck or json.loads(read(deck_path))
        # the catalogue shows every module as it is, its id on the slide, and no sample marker
        self.catalogue = catalogue
        self.warnings, self.errors = [], []
        self.cache = {}
        self.missing_icons = set()

    # ---------- assets ----------
    def data_uri(self, rel, where):
        if rel in self.cache:
            return self.cache[rel]
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            self.errors.append(f'{where}: missing file {rel}')
            self.cache[rel] = rel
            return rel
        ext = os.path.splitext(rel)[1].lower()
        mime = MIME.get(ext) or mimetypes.guess_type(rel)[0] or 'application/octet-stream'
        with open(path, 'rb') as f:
            uri = f'data:{mime};base64,' + base64.b64encode(f.read()).decode('ascii')
        self.cache[rel] = uri
        return uri

    def asset(self, rel):
        """A deck with "icons3d" in its file has its own set of 3D icons, made with Nano Banana in the
        client's colour: its icon replaces the default (Red Poppy) one of the same name. An icon the
        set does not have yet stays the default and is listed after the build, to be made."""
        own = (self.deck.get('icons3d') or '').rstrip('/')
        if own and rel.startswith('assets/icons3d/'):
            name = rel[len('assets/icons3d/'):]
            if os.path.isfile(os.path.join(ROOT, own, name)):
                return f'{own}/{name}'
            self.missing_icons.add(name)
        return rel

    def inline(self, text, where):
        text = re.sub(r'((?:src|href)=")(assets/[^"]+)(")', lambda m: m.group(1) + self.data_uri(self.asset(m.group(2)), where) + m.group(3), text)
        text = re.sub(r"url\((['\"]?)(assets/[^'\")]+)\1\)", lambda m: "url('" + self.data_uri(self.asset(m.group(2)), where) + "')", text)
        return text

    # ---------- variables ----------
    def vars(self):
        d = self.deck
        client = d.get('client') or {}
        v = {'title': d.get('title', ''), 'entity': d.get('entity', ''), 'client': client.get('name', ''),
             'footer': d.get('footer', 'Devoteam · Building Agents of Change')}
        v.update(d.get('vars', {}))
        # the cover line: "Client × Devoteam Innovative Tech · October 2026", or the entity line without a client
        brand = 'Devoteam' + (' ' + v['entity'] if v['entity'] else '')
        who = (v['client'] + ' &times; ' + brand) if v['client'] else brand + (' &middot; ' + v['region'] if v.get('region') else '')
        v.setdefault('cover_meta', who + (' <span class="sep">&middot;</span> ' + v['date'] if v.get('date') else ''))
        v.setdefault('your', v['client'] or 'your')
        v.setdefault('Your', v['client'] or 'Your')
        # the kit cover's title: vars.cover_title, else the deck's title (core/cover keeps its own default)
        v.setdefault('cover_heading', v.get('cover_title') or v['title'])
        # the kit closing shows the cover's photo unless the deck names another
        if v.get('cover_img'):
            v.setdefault('closing_img', v['cover_img'])
        if d.get('people'):
            for k, val in self.people_vars().items():
                v.setdefault(k, val)
        return v

    # ---------- people: one list in the deck file, the team slide and the next step built from it ----------
    def people(self):
        """The deck's "people", each an id in people.json or {"id": ..., <fields to override>}."""
        reg = {}
        for src in ('people.example.json', 'people.json'):  # your own people.json wins over the example
            if os.path.isfile(os.path.join(ROOT, src)):
                reg.update(json.loads(read(src)))
        out = []
        for ref in self.deck.get('people', []):
            pid, over = (ref, {}) if isinstance(ref, str) else (ref.get('id', ''), ref)
            if pid and pid not in reg and not over.get('name'):
                self.errors.append(f'{self.deck_path}: person {pid} is not in people.json')
                continue
            p = dict(reg.get(pid, {}))
            p.update({k: val for k, val in over.items() if k != 'id'})
            out.append(p)
        return out

    def people_vars(self):
        ps, esc = self.people(), html_escape
        todo = lambda what: f'<span class="todo"><span>{what}</span></span>'
        words = {1: 'One of us', 2: 'Two of us', 3: 'Three of us', 4: 'Four of us'}
        if not 1 <= len(ps) <= 4:
            self.errors.append(f'{self.deck_path}: the team slide holds one to four people, not {len(ps)}')
        cards, leads, nxt = [], [], []
        for i, p in enumerate(ps, 1):
            name = p.get('name', '')
            initials = ''.join(w[0] for w in name.split()[:2])
            ph = (f'<span class="pp-ph{" cut" if p.get("cut") else ""}"><img src="{p["photo"]}" alt="{esc(name)}"></span>'
                  if p.get('photo') else f'<span class="pp-ph">{initials}</span>')
            pts = ''.join(f'<span>{esc(x)}</span>' for x in p.get('for', [])) or todo('three points: what to call them for')
            cards.append(f'<div class="pp-card rise" data-p="{i}" style="--d:{.18 + .12 * i:.2f}s">'
                         f'<span class="pp-k">{esc(p.get("k", ""))}</span>{ph}<b class="pp-name">{esc(name)}</b>'
                         f'<span class="pp-role">{esc(p.get("role", ""))}</span><span class="pp-org">{esc(p.get("org", ""))}</span>'
                         f'<div class="pp-for"><div class="c-k">Your contact for</div><div class="pp-pts">{pts}</div></div></div>')
            leads.append(f'<p class="im-lead pp-l" data-p="{i}">{esc(p.get("line", ""))}</p>')
            nph = (f'<span class="nx-cut"><img src="{p["photo"]}" alt=""></span>' if p.get('cut') else f'<img src="{p["photo"]}" alt="">') \
                if p.get('photo') else f'<span class="nx-ini">{initials}</span>'
            mail = f'<a href="mailto:{esc(p["email"])}">{esc(p["email"])}</a>' if p.get('email') else todo('email in people.json')
            tel = esc(p['phone']) if p.get('phone') else todo('phone in people.json')
            nxt.append(f'<div class="nx-p">{nph}<div><b>{esc(name)}</b><span>{esc(p.get("role", ""))}, {esc(p.get("org", ""))}</span>'
                       f'<span class="nx-c">{mail}<i>&middot;</i>{tel}</span></div></div>')
        names = [p.get('name', '') for p in ps]
        return {
            'people_cards': ''.join(cards),
            'people_leads': ''.join(leads),
            'people_steps': ''.join(f'<span class="frag pp-step" data-fo="{i}"></span>' for i in range(1, len(ps) + 1)),
            'people_next': f'<div class="nx-people sq{" many" if len(ps) > 2 else ""}">' + ''.join(nxt) + '</div>',
            'people_count': words.get(len(ps), f'{len(ps)} of us'),
            'people_names': ' &middot; '.join(esc(n) for n in names),
            'people_notes': ' '.join(f'{esc(p.get("name", ""))}, {esc(p.get("role", ""))} ({esc(p.get("org", ""))}): {esc(p.get("line", ""))}' for p in ps),
            'presenters': ' &middot; '.join(esc(n) for n in names),
        }

    def fill(self, text, where, v):
        """{{key}} takes vars.key from the deck file; {{key|default}} falls back to the default.
        A key with neither renders as a visible TODO marker, so it cannot be presented by accident."""
        def r(m):
            key, default = m.group(1).strip(), m.group(2)
            if key in v and v[key] != '':
                return str(v[key])
            if default is not None:
                return default
            self.warnings.append(f'{where}: no value for {{{{{key}}}}} (decks: vars.{key})')
            return f'<span class="todo"><span>{key}</span></span>'
        return re.sub(r'\{\{\s*([A-Za-z_][\w-]*)\s*(?:\|(.*?))?\}\}', r, text, flags=re.S)

    def include(self, text, where):
        """<!--#include assets/maps/x.svg --> inlines a file as markup, so an SVG can take the deck's CSS."""
        def r(m):
            rel = m.group(1).strip()
            if not os.path.isfile(os.path.join(ROOT, rel)):
                self.errors.append(f'{where}: missing include {rel}')
                return ''
            return read(rel).strip()
        return re.sub(r'<!--#include\s+(\S+)\s*-->', r, text)

    # ---------- chrome injected into every module ----------
    def logos(self):
        d, client = self.deck, self.deck.get('client') or {}
        # "logo_entity": false in the deck file keeps the Devoteam logo alone in the corner (the entity stays in the cover line)
        ent = d.get('entity', '') if d.get('logo_entity', True) else ''
        dev = '<img class="l-dev" src="assets/logos/devoteam.svg" alt="Devoteam">'
        if ent:
            dev = f'<span class="l-dev-wrap">{dev}<span class="l-ent">{ent}</span></span>'
        cli, logo = '', client.get('logo')
        if logo:
            cli = f'<span class="l-sep"></span><img class="l-cli" src="{logo}" alt="{client.get("name", "")}">'
        elif logo is not False and client.get('name'):
            # no logo file yet: a labelled placeholder, never a broken image and never one we drew.
            # "logo": false in the deck file means no client logo, by choice.
            cli = f'<span class="l-sep"></span><span class="logo-placeholder">{client["name"]} logo</span>'
        return f'<div class="s-logos-tr">{dev}{cli}</div>'

    # ---------- taste layer (7 December 2026, see .claude/skills/new-deck/taste.md) ----------
    def taste(self, html, where):
        """data-moment="words" / "lines" on an element: its words or its <br>-separated lines are wrapped
        at build time, so the moment is CSS only. data-diagram='{...}': every "assets/..." icon in the spec
        becomes a data URI, so the deck stays one offline file. Either part brings theme/taste.css."""
        def words(inner):
            n = [0]
            def wrap(text):
                def w(m):
                    n[0] += 1
                    return f'<span class="mw" style="--i:{n[0] - 1}">{m.group(0)}</span>'
                return re.sub(r'[^\s<>]+', w, text)
            return ''.join(part if part.startswith('<') else wrap(part) for part in re.split(r'(<[^>]+>)', inner))
        def lines(inner):
            parts = re.split(r'<br\s*/?>', inner)
            return ''.join(f'<span class="ml"><span style="--i:{k}">{p.strip()}</span></span>' for k, p in enumerate(parts))
        def moment(m):
            self.uses_taste = True
            kind = re.search(r'data-moment="(\w+)"', m.group(2)).group(1)
            if kind not in ('words', 'lines'):
                self.errors.append(f'{where}: data-moment="{kind}" is not a moment (words, lines)')
                return m.group(0)
            body = words(m.group(3)) if kind == 'words' else lines(m.group(3))
            return f'<{m.group(1)}{m.group(2)}>{body}</{m.group(1)}>'
        html = re.sub(r'<(h1|h2|h3|p|div)(\b[^>]*\bdata-moment="\w+"[^>]*)>(.*?)</\1>', moment, html, flags=re.S)
        def diagram(m):
            self.uses_taste = self.uses_diagram = True
            for a in re.finditer(r'"(assets/[^"]+)"', m.group(2)):
                rel = a.group(1)
                if not rel.endswith('.svg'):
                    self.errors.append(f'{where}: diagram icon {rel} is not an SVG (tools/taste.py icons fetches SVGs)')
                elif not os.path.isfile(os.path.join(ROOT, rel)):
                    self.errors.append(f'{where}: diagram icon {rel} not found (tools/taste.py icons <name>)')
                else:
                    self.diagram_icons[rel] = read(rel)
            return m.group(0)
        html = re.sub(r"(data-diagram=')([^']*)(')", diagram, html)
        return html

    def module(self, mid, on, chapter, v):
        rel = module_rel(mid)
        if not os.path.isfile(os.path.join(ROOT, rel)):
            self.errors.append(f'{self.deck_path}: module {mid} not found ({rel})')
            return None, None
        html = re.sub(r'^\s*(<!--(?!#).*?-->\s*)+', '', read(rel), flags=re.S).strip()
        html = self.include(html, rel)
        html = self.taste(html, rel)
        m = re.match(r'<section\b([^>]*)>', html)
        if not m or not html.endswith('</section>'):
            self.errors.append(f'{rel}: a module is one <section class="slide"> ... </section>')
            return None, None
        attrs = m.group(1)
        get = lambda a: (re.search(rf'\b{a}="([^"]*)"', attrs) or [None, ''])[1]
        layout, name = get('data-layout'), get('data-name') or mid
        classes = get('class').split()
        for c in ['slide', f'l-{layout}'] + (['mod-off'] if not on else []):
            if c and c not in classes:
                classes.append(c)
        attrs = re.sub(r'\s*\bclass="[^"]*"', '', attrs)
        attrs = re.sub(r'\s*\bdata-(id|chapter)="[^"]*"', '', attrs)
        open_tag = (f'<section class="{" ".join(classes)}" data-id="{mid}" data-chapter="{chapter}"' + attrs + '>')
        body = html[m.end():-len('</section>')]
        if 's-logos-tr' not in body and 'data-logos="none"' not in attrs:
            body = '\n' + self.logos() + body
        if self.catalogue:
            body = f'\n<div class="cat-id">{mid}</div>' + body
        elif re.search(r'\bdata-sample\b', attrs):
            # copied from the kit and not rewritten yet: never presented by accident
            body = ('\n<div class="kt-sample"><span class="todo"><span>sample text from the kit: rewrite this slide, '
                    'then remove data-sample</span></span></div>' + body)
        if 's-foot' not in body and 'data-foot="none"' not in attrs:
            foot = f'<div class="s-foot"><span class="ft">{v["footer"]}</span><span class="strap"></span><span class="num"></span></div>'
            k = body.find('<aside class="s-notes"')
            body = (body[:k] + foot + '\n' + body[k:]) if k >= 0 else (body.rstrip() + '\n' + foot + '\n')
        out = self.fill(open_tag + body + '</section>', rel, v)
        todo = len(re.findall(r'class="todo"', out))
        info = {'id': mid, 'name': name, 'chapter': chapter, 'on': bool(on), 'layout': layout,
                'min': float(get('data-min') or 0), 'says': get('data-says'), 'todo': todo}
        if not get('data-min'):
            self.warnings.append(f'{rel}: no data-min, the selector counts it as 0 minutes')
        return out, info

    # ---------- the deck ----------
    def run(self, write=True):
        d, v = self.deck, self.vars()
        sections, infos, layouts, seen = [], [], [], set()
        for ch in d['chapters']:
            for ref in ch['modules']:
                mid, on = (ref, True) if isinstance(ref, str) else (ref['id'], ref.get('on', True))
                if mid in seen:
                    self.errors.append(f'{self.deck_path}: module {mid} is listed twice')
                    continue
                seen.add(mid)
                html, info = self.module(mid, on, ch['name'], v)
                if html is None:
                    continue
                sections.append(html)
                infos.append(info)
                if info['layout'] and info['layout'] not in layouts:
                    layouts.append(info['layout'])
        for p in d.get('presets', []):
            for mid in p['modules']:
                if mid not in seen:
                    self.errors.append(f'{self.deck_path}: preset "{p["name"]}" names {mid}, which is not in the deck')
        css_layouts = []  # comments go at build (strip_css_comments): they are notes, never shipped
        for lay in layouts:
            rel = f'layouts/{lay}.css'
            if os.path.isfile(os.path.join(ROOT, rel)):
                css_layouts.append(f'/* ---------- layout: {lay} ---------- */\n' + read(rel))
            else:
                self.warnings.append(f'no layouts/{lay}.css (used by a module); the module brings its own style')
        client = d.get('client') or {}
        cvars = ''
        if client.get('color'):
            c = client['color']
            cvars = (':root{' + f'--cli:{c};--cli-2:{c};--cli-line:{client.get("color_line", c)};'
                     f'--cli-text:{client.get("color_text", c)};--cli-soft:{client.get("color_soft", "#F7F7F6")}' + '}')
        # "logo_height": the client logo's height on content slides (3.2rem by default, for a square
        # client logo); the cover and the closing scale it by the same ratio
        if client.get('logo_height'):
            cvars += ':root{--cli-h:' + client['logo_height'] + '}'
        if self.catalogue:
            cvars += ('.cat-id{position:absolute;left:6rem;top:2.3rem;z-index:20;padding:.3rem .8rem;border-radius:999px;'
                      'background:var(--ink);color:#fff;font-size:.8rem;font-weight:var(--fw-semi);letter-spacing:.01em}')
        config = {'id': d['id'], 'title': d.get('title', ''), 'modules': infos, 'steps': d.get('steps', 'click'),
                  'presets': [{'name': p['name'], 'note': p.get('note', ''), 'modules': p['modules']} for p in d.get('presets', [])]}
        theme_css = strip_css_comments('\n'.join(read(t) for t in THEME)) + '\n' + cvars
        config_json = json.dumps(config, ensure_ascii=False).replace('</', '<\\/')
        joined_sections = strip_markup_comments('\n\n'.join(sections))
        joined_layouts = strip_css_comments('\n'.join(css_layouts))
        taste_css, taste_js = '', ''
        if self.uses_taste:
            taste_css = '\n<style>\n' + strip_css_comments(read('theme/taste.css') + ('\n' + read('theme/vendor/diagram.css') if self.uses_diagram else '')) + '\n</style>'
        if self.uses_diagram:
            dg = strip_js_comments(re.sub(r'^export .*$', '', read('theme/vendor/diagram.js'), flags=re.M)).replace('</script', '<\\/script')
            icons = json.dumps(self.diagram_icons, ensure_ascii=False).replace('</', '<\\/')
            taste_js = '\n<script type="module">\n' + dg + '\nwindow.TASTE_ICONS = ' + icons + ';\n' + strip_js_comments(read('theme/taste.js')) + '\n</script>'
        page = f'''<!DOCTYPE html>
<html lang="{d.get('lang', 'en')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{d.get('title', d['id'])}</title>
<!-- Built by build.py. Do not hand-edit: change the deck file or its modules, then build again. -->
<style>
{strip_css_comments(read('theme/fonts.css'))}
</style>
<style>
{theme_css}
</style>
<style>
{joined_layouts}
</style>{taste_css}
</head>
<body class="{'' if client.get('name') and client.get('logo') is not False and client.get('bar') is not False else 'no-client'}">
<div id="stage">

{joined_sections}

</div>

{BAR}

{SELECTOR.format(title=d.get('title', ''))}

<script type="application/json" id="deck-config">{config_json}</script>
<script>
{strip_js_comments(read('theme/selector.js'))}
</script>
<script>
{strip_js_comments(read('theme/engine.js'))}
</script>{TASTE_JS_SLOT if taste_js else ''}
</body>
</html>
'''
        page = self.inline(page, self.deck_path)
        if taste_js:  # after inline(): the vendor file's comments name assets/ paths that are not files
            page = page.replace(TASTE_JS_SLOT, taste_js, 1)
        if self.missing_icons:
            self.warnings.append(f'{len(self.missing_icons)} 3D icon(s) not yet in {d["icons3d"]} (Nano Banana, in the client\'s '
                                 f'colour), the default one is used: ' + ', '.join(sorted(self.missing_icons)))
        on = [i for i in infos if i['on']]
        summary = (f'{d["id"]}: {len(infos)} modules ({len(on)} on, about {round(sum(i["min"] for i in on))} min), '
                   f'{len(layouts)} layouts')
        if write and not self.errors:
            out = os.path.join(ROOT, d.get('output', f'dist/{d["id"]}.html'))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, 'w', encoding='utf-8') as f:
                f.write(page)
            summary += f' -> {os.path.relpath(out, ROOT)} ({os.path.getsize(out) / 1e6:.1f} MB)'
        return summary, infos


def new_client(slug, name, heard=False):
    """Start a client deck from Killian's base (decks/client-base.json, 16 November 2026): a cover photo made for
    this client, who you meet today, Meet Devoteam, what we do, managed services, how we work, the next step with
    contacts. With heard=True the kit slide "What we already heard from you" is copied in after the team slide."""
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', slug):
        print('the short name is lower case letters, digits and dashes, e.g. acme or acme-2026')
        return 1
    deck_out = os.path.join(ROOT, 'decks', f'{slug}.json')
    mod_dir = os.path.join(ROOT, 'modules', 'clients', slug)
    if os.path.exists(deck_out) or os.path.exists(mod_dir):
        print(f'decks/{slug}.json or modules/clients/{slug}/ already exists; nothing changed')
        return 1
    if not os.path.isfile(os.path.join(ROOT, 'decks', 'client-base.json')):
        print('--new-client starts from decks/client-base.json, which is not here: use --new instead')
        return 1
    os.makedirs(mod_dir)
    os.makedirs(os.path.join(ROOT, 'assets', 'clients', slug, 'icons3d'), exist_ok=True)
    deck = json.loads(read('decks/client-base.json'))
    deck.update({'id': slug, 'title': f'{name} × Devoteam Innovative Tech', 'output': f'dist/{slug}.html'})
    deck['client']['name'] = name
    deck['icons3d'] = f'assets/clients/{slug}/icons3d'
    deck['vars'].update({'date': datetime.date.today().strftime('%-d %B %Y'),
                         'cover_title': f'{name}<br><span class="gr">× Devoteam</span>',
                         'cover_img': f'assets/clients/{slug}/cover.jpg'})
    if heard:
        shutil.copyfile(os.path.join(ROOT, 'modules', 'kit', 'heard.html'), os.path.join(mod_dir, 'heard.html'))
        opening = deck['chapters'][0]['modules']
        opening.insert(opening.index('base/team') + 1, f'clients/{slug}/heard')
        for p in deck.get('presets', []):
            p['modules'].insert(p['modules'].index('base/team') + 1, f'clients/{slug}/heard')
    write_deck(deck_out, deck)
    print(f'Created decks/{slug}.json, modules/clients/{slug}/ and assets/clients/{slug}/. Next:')
    print(f'  1. the logo in assets/clients/{slug}/, then "client" in the deck file: logo, color (the logo\'s main colour)')
    print(f'  2. the cover: python3 tools/nano.py "<prompt>" assets/clients/{slug}/cover.jpg --aspect 16:9')
    print(f'  3. "people": who comes besides Killian (ids in people.json); vars: date, cover_sub')
    if heard:
        print(f'  4. modules/clients/{slug}/heard.html: what we already heard, then remove data-sample')
    print(f'  5. python3 tools/icons.py {slug}   (the 3D icons in the client colour), then python3 build.py decks/{slug}.json')
    return 0


def option(argv, name):
    """The value after --name in argv, or None."""
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None


def write_deck(path, deck):
    with open(path, 'w', encoding='utf-8') as o:
        json.dump(deck, o, ensure_ascii=False, indent=2)
        o.write('\n')


def deck_dir(slug):
    """Where a deck's own modules live: modules/clients/<slug>/ for a client pack, else modules/decks/<slug>/."""
    return f'clients/{slug}' if os.path.isdir(os.path.join(ROOT, 'modules', 'clients', slug)) else f'decks/{slug}'


def copy_kit(slug, kit_id, name=None):
    """Copy modules/kit/<x>.html into the deck's own folder, under a name not taken yet. Returns the new id."""
    group = deck_dir(slug)
    base = name or kit_id.split('/', 1)[1]
    os.makedirs(os.path.join(ROOT, 'modules', group), exist_ok=True)
    stem, k = base, 2
    while os.path.exists(os.path.join(ROOT, 'modules', group, f'{stem}.html')):
        stem, k = f'{base}-{k}', k + 1
    shutil.copyfile(os.path.join(ROOT, 'modules', f'{kit_id}.html'), os.path.join(ROOT, 'modules', group, f'{stem}.html'))
    return f'{group}/{stem}'


def new_deck(slug, title, client=None):
    """Start any deck, internal or external: the kit cover and closing, the agenda, and one part
    with a divider and a text slide copied from the kit, to rewrite."""
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', slug):
        print('the short name is lower case letters, digits and dashes, e.g. q4-review or red-hat-kickoff')
        return 1
    deck_out = os.path.join(ROOT, 'decks', f'{slug}.json')
    if os.path.exists(deck_out) or os.path.exists(os.path.join(ROOT, 'modules', 'decks', slug)):
        print(f'decks/{slug}.json or modules/decks/{slug}/ already exists; nothing changed')
        return 1
    part = [copy_kit(slug, 'kit/divider'), copy_kit(slug, 'kit/text')]
    deck = {
        'id': slug, 'title': title, 'output': f'dist/{slug}.html',
        'entity': 'Innovative Tech', 'footer': 'Devoteam Innovative Tech · Building Agents of Change',
        'client': {'name': client, 'logo': '', 'color': '#3C3C3A'} if client else None,
        # a client deck gets its own 3D icons, in the client's colour: the build lists the ones to make
        **({'icons3d': f'assets/clients/{slug}/icons3d'} if client else {}),
        'vars': {'date': datetime.date.today().strftime('%B %Y'), 'cover_title': title, 'cover_kicker': '',
                 'cover_sub': '', 'presenters': '', 'cover_img': 'assets/img/light-trail-dusk.jpg', 'closing_sub': ''},
        'chapters': [
            {'name': 'Opening', 'modules': ['kit/cover', 'core/agenda']},
            {'name': 'Part one', 'modules': part},
            {'name': 'Closing', 'modules': ['kit/closing']},
        ],
        'presets': [],
    }
    write_deck(deck_out, deck)
    print(f'Created decks/{slug}.json and modules/decks/{slug}/. Next:')
    print(f'  1. decks/{slug}.json: the cover lines under "vars", the chapters'
          + (f', {client}\'s logo under "client" (the file in assets/clients/{slug}/)' if client else ''))
    print(f'  2. add slides: python3 build.py --add {slug} kit/<slide>  (see them all: python3 build.py --catalogue)')
    print(f'  3. rewrite each slide in modules/decks/{slug}/ and remove its data-sample')
    print(f'  4. python3 build.py decks/{slug}.json  ->  dist/{slug}.html')
    return 0


def add_module(slug, mid, name=None, chapter=None):
    """Add a module to a deck. A kit slide is copied into the deck's folder (it holds sample text to
    rewrite); any other module is shared as is, so a fix to it reaches every deck that uses it."""
    deck_path = os.path.join(ROOT, 'decks', f'{slug}.json')
    if not os.path.isfile(deck_path):
        print(f'no decks/{slug}.json')
        return 1
    if not os.path.isfile(os.path.join(ROOT, module_rel(mid))):
        print(f'no module {mid} (python3 build.py --list shows them all)')
        return 1
    deck = json.loads(read(f'decks/{slug}.json'))
    ids = [m if isinstance(m, str) else m['id'] for ch in deck['chapters'] for m in ch['modules']]
    if not mid.startswith('kit/') and mid in ids:
        print(f'{mid} is already in the deck')
        return 1
    new_id = copy_kit(slug, mid, name) if mid.startswith('kit/') else mid
    chs = deck['chapters']
    closing = len(chs) if not chs or chs[-1]['name'] != 'Closing' else len(chs) - 1
    target = next((ch for ch in chs if ch['name'] == chapter), None) if chapter else None
    if chapter and target is None:
        target = {'name': chapter, 'modules': []}
        chs.insert(closing, target)
    if target is None:
        target = chs[closing - 1] if closing > 0 else chs[0]
    target['modules'].append(new_id)
    write_deck(deck_path, deck)
    print(f'Added {new_id} to "{target["name"]}" in decks/{slug}.json'
          + (f'; rewrite modules/{new_id}.html, then remove its data-sample' if mid.startswith('kit/') else ''))
    return 0


# the kit in the catalogue: from the cover to the closing, as a deck would use it
KIT_ORDER = ['cover', 'divider', 'text', 'text-wide', 'statement', 'columns', 'joint-offer', 'figures', 'scorecard',
             'roadmap', 'steps', 'table', 'actions', 'programme', 'chart', 'quote', 'team', 'closing']


def catalogue():
    """Every module in one deck, by folder, its id on each slide: dist/catalogue.html."""
    mods = module_ids()
    # modules in the order the decks use them, the kit in KIT_ORDER, the rest by name
    seen = [f'kit/{k}' for k in KIT_ORDER]
    for path in sorted(glob.glob(os.path.join(ROOT, 'decks', '*.json'))):
        for ch in json.loads(read(os.path.relpath(path, ROOT)))['chapters']:
            seen += [m if isinstance(m, str) else m['id'] for m in ch['modules']]
    rank = {m: i for i, m in reversed(list(enumerate(seen)))}
    mods.sort(key=lambda m: (rank.get(m, len(seen)), m))
    names = {'kit': 'Kit · generic slides', 'core': 'Innovative Tech', 'devoteam': 'Devoteam group', 'base': "Killian's base (client decks)"}
    groups = {}
    for m in mods:
        g = m.rsplit('/', 1)[0]
        groups.setdefault(g, []).append(m)
    order = sorted(groups, key=lambda g: (['kit', 'core', 'devoteam'].index(g) if g in ('kit', 'core', 'devoteam') else 3, g))
    label = lambda g: names.get(g) or ('Client · ' if g.startswith('clients/') else 'Deck · ') + g.split('/', 1)[1]
    deck = {
        'id': 'catalogue', 'title': 'Slide catalogue', 'output': 'dist/catalogue.html', 'entity': 'Innovative Tech',
        'footer': 'Devoteam Innovative Tech · Building Agents of Change', 'client': None,
        'vars': {'date': datetime.date.today().strftime('%B %Y'), 'region': 'Benelux',
                 'cover_heading': 'Your Title,<br><span class="gr">Your Key Words</span>', 'cover_kicker': 'The kit cover',
                 'cover_sub': 'A subtitle line, from the deck file', 'presenters': 'Who presents, from the deck file'},
        'chapters': [{'name': label(g), 'modules': groups[g]} for g in order],
        'presets': [{'name': label(g), 'note': f'Only {label(g)}', 'modules': groups[g]} for g in order],
    }
    b = Build(os.path.join(ROOT, 'decks', 'catalogue (built by build.py --catalogue)'), deck=deck, catalogue=True)
    summary, infos = b.run()
    print(summary)
    for e in b.errors:
        print('  ERROR ' + e)
    return 1 if b.errors else 0


def main(argv):
    if argv[:1] == ['--new-client']:
        if len(argv) < 3:
            print('python3 build.py --new-client <short-name> "<Client name>" [--heard]')
            return 1
        return new_client(argv[1], argv[2], '--heard' in argv)
    if argv[:1] == ['--new']:
        if len(argv) < 3:
            print('python3 build.py --new <short-name> "<Title>" [--client "<Client or partner name>"]')
            return 1
        return new_deck(argv[1], argv[2], option(argv, '--client'))
    if argv[:1] == ['--add']:
        if len(argv) < 3:
            print('python3 build.py --add <deck> <module, e.g. kit/roadmap or core/red-hat> [--as <name>] [--chapter "<Chapter>"]')
            return 1
        return add_module(argv[1], argv[2], option(argv, '--as'), option(argv, '--chapter'))
    if argv[:1] == ['--catalogue']:
        return catalogue()
    check = '--check' in argv
    if '--list' in argv:
        for mid in module_ids():
            head = read(module_rel(mid))[:3000]
            name = (re.search(r'data-name="([^"]*)"', head) or [0, '?'])[1]
            lay = (re.search(r'data-layout="([^"]*)"', head) or [0, '?'])[1]
            mins = (re.search(r'data-min="([^"]*)"', head) or [0, '?'])[1]
            print(f'{mid:34} {mins:>4} min  {lay:14} {name}')
        return 0
    decks = [a for a in argv if a.endswith('.json')] or sorted(glob.glob(os.path.join(ROOT, 'decks', '*.json')))
    failed, used = False, set()
    for deck in decks:
        # a deck path works from the project folder or from anywhere else
        if not os.path.isfile(deck) and os.path.isfile(os.path.join(ROOT, deck)):
            deck = os.path.join(ROOT, deck)
        b = Build(os.path.abspath(deck))
        summary, infos = b.run(write=not check)
        used.update(i['id'] for i in infos)
        print(summary)
        for i in infos:
            if i['todo'] and check:
                print(f'  TODO  {i["id"]}: {i["todo"]} marker(s)' + ('' if i['on'] else ' (module is off by default)'))
        for w in b.warnings:
            print('  warn  ' + w)
        for e in b.errors:
            print('  ERROR ' + e)
        failed = failed or bool(b.errors)
    if check:
        mods = set(module_ids())
        # the kit is a set of templates, used through copies
        for mid in sorted(m for m in mods - used if not m.startswith('kit/')):
            print(f'  note  module {mid} is in no deck')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
