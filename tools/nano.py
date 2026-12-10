#!/usr/bin/env python3
"""Nano Banana (Gemini image models) through the Gemini API, with an API key: no browser, no sign-in.

    python3 tools/nano.py "<prompt>" <out.jpg|out.png> [--aspect 16:9] [--ref <image>]... [--model <id>] [--size 2K]
    python3 tools/nano.py --list            image models this key can use
    python3 tools/nano.py --check           is a key in place, does it answer

The key is never in the project (the folder is shared): it comes from $GEMINI_API_KEY, else from
~/.config/devoteam-deck/gemini-api-key (one line, chmod 600). Killian puts it there himself, see README.

--ref adds a picture the model sees with the prompt: an edit ("same picture, the sweaters in #F8485E"),
or a style to keep across a set ("same style, now: a shield"). Several --ref are allowed.
--aspect is one of 1:1, 3:4, 4:3, 9:16, 16:9, 21:9 (16:9 for covers and dividers, 1:1 for icons).
--model picks the model; by default the first of MODELS that this key can call. $NANO_MODEL overrides it.

Every picture made is logged in PROMPTS.md next to it (date, model, prompt, references), so the module
comment can say where an image comes from and the same picture can be asked again.
No dependency beyond Python 3; a PNG answer saved under a .jpg name is converted with sips (macOS).
"""
import base64, datetime, json, os, subprocess, sys, tempfile, urllib.error, urllib.request

API = 'https://generativelanguage.googleapis.com/v1beta'
# Nano Banana Pro first (better at people and following a layout), then Nano Banana
MODELS = ['gemini-3-pro-image-preview', 'gemini-2.5-flash-image']
KEY_FILE = os.path.expanduser('~/.config/devoteam-deck/gemini-api-key')
MIME = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}


def key():
    k = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')
    if not k and os.path.isfile(KEY_FILE):
        with open(KEY_FILE) as f:
            k = f.read().strip()
    if not k:
        sys.exit('No Gemini API key: set GEMINI_API_KEY or put the key in ' + KEY_FILE + ' (see the README, "Images").')
    return k


def call(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'x-goog-api-key': key(), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return 200, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        return e.code, {'error': msg}


def image_models():
    code, out = call('/models?pageSize=1000')
    if code != 200:
        sys.exit(f'The API answered {code}: {out.get("error")}')
    return [m['name'].split('/', 1)[1] for m in out.get('models', [])
            if 'image' in m['name'] and 'generateContent' in m.get('supportedGenerationMethods', [])]


def generate(prompt, out, aspect='16:9', refs=(), model=None, size=None):
    parts = [{'text': prompt}]
    for r in refs:
        with open(r, 'rb') as f:
            parts.append({'inline_data': {'mime_type': MIME.get(os.path.splitext(r)[1].lower(), 'image/jpeg'),
                                          'data': base64.b64encode(f.read()).decode()}})
    tries = [model] if model else ([os.environ['NANO_MODEL']] if os.environ.get('NANO_MODEL') else MODELS)
    for m in tries:
        cfg = {'aspectRatio': aspect}
        if size or 'pro' in m:
            cfg['imageSize'] = size or '2K'
        body = {'contents': [{'parts': parts}],
                'generationConfig': {'responseModalities': ['TEXT', 'IMAGE'], 'imageConfig': cfg}}
        code, res = call(f'/models/{m}:generateContent', body)
        if code == 400 and 'imageSize' in cfg and not size:
            cfg.pop('imageSize')
            code, res = call(f'/models/{m}:generateContent', body)
        if code == 404 and not model:
            print(f'{m}: not available with this key, trying the next model', file=sys.stderr)
            continue
        if code != 200:
            sys.exit(f'{m}: the API answered {code}: {res.get("error")}')
        cand = (res.get('candidates') or [{}])[0]
        imgs = [p['inlineData'] for p in cand.get('content', {}).get('parts', []) if 'inlineData' in p]
        if not imgs:
            text = ' '.join(p.get('text', '') for p in cand.get('content', {}).get('parts', []))
            sys.exit(f'{m}: no image in the answer ({cand.get("finishReason", "?")}). {text}'.strip())
        save(imgs[0], out)
        log(out, m, prompt, refs, aspect)
        print(f'{out}  ({m}, {aspect})')
        return out
    sys.exit('None of the models answered: python3 tools/nano.py --list shows the ones this key can use.')


def save(img, out):
    data = base64.b64decode(img['data'])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    want_jpg = out.lower().endswith(('.jpg', '.jpeg'))
    if want_jpg and img.get('mimeType') != 'image/jpeg' or out.lower().endswith('.png') and img.get('mimeType') != 'image/png':
        with tempfile.NamedTemporaryFile(suffix='.img', delete=False) as t:
            t.write(data)
        fmt = 'jpeg' if want_jpg else 'png'
        subprocess.run(['sips', '-s', 'format', fmt, '-s', 'formatOptions', '90', t.name, '--out', out],
                       check=True, capture_output=True)
        os.unlink(t.name)
    else:
        with open(out, 'wb') as f:
            f.write(data)


def log(out, model, prompt, refs, aspect):
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), 'PROMPTS.md'), 'a', encoding='utf-8') as f:
        f.write(f'\n## {os.path.basename(out)}\n{datetime.date.today().isoformat()} · {model} · {aspect}'
                + (' · references: ' + ', '.join(os.path.basename(r) for r in refs) if refs else '')
                + f'\n\n{prompt}\n')


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    if argv[0] == '--list':
        print('\n'.join(image_models()))
        return 0
    if argv[0] == '--check':
        ms = image_models()
        ok = [m for m in MODELS if m in ms]
        print('Key OK. Image models: ' + ', '.join(ms) + '\nUsed by default: ' + (ok[0] if ok else 'none of ' + ', '.join(MODELS)))
        return 0
    prompt, out, rest = argv[0], argv[1], argv[2:]
    opt = {'--aspect': '16:9', '--model': None, '--size': None}
    refs, i = [], 0
    while i < len(rest):
        if rest[i] == '--ref':
            refs.append(rest[i + 1])
        elif rest[i] in opt:
            opt[rest[i]] = rest[i + 1]
        else:
            sys.exit(f'unknown option {rest[i]}')
        i += 2
    generate(prompt, out, opt['--aspect'], refs, opt['--model'], opt['--size'])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
