# Devoteam Innovative Tech · Animated deck system

A library of slides (**modules**) and **decks** that assemble them. Each deck builds into **one
self-contained HTML file**: fonts, images, styles and scripts are inlined, it opens offline,
animates on screen and prints to a clean PDF. Devoteam 2026 brand, Montserrat, Red Poppy.

This repository is private and shared with Devoteam colleagues who help improve the system.
It holds the engine, the theme, the layouts, the generic kit, the shared Innovative Tech
modules (with sample content in place of clients) and a demo deck. Real decks, clients,
people and figures never live here: see [Your own content stays yours](#your-own-content-stays-yours).

## Quick start

Python 3 is all the build needs (standard library only).

```bash
python3 build.py decks/demo.json     # -> dist/demo.html
python3 build.py --catalogue         # every slide in one deck, its id on each slide -> dist/catalogue.html
```

Open `dist/demo.html` in Chrome or Edge.

| Key | Does |
|---|---|
| ← → or Space | Previous or next step / slide |
| **M** | Module selector: show, hide, reorder slides; presets |
| **N** | Speaker notes in a separate window, with a timer |
| **F** | Full screen |
| **PDF** button (or Cmd+P) | Export at 1920×1080, only the modules that are on |

## What is in here

```
build.py            assembles a deck -> dist/<deck>.html (also --new, --add, --check, --list, --catalogue)
decks/demo.json     the demo deck; your other decks/*.json stay on your machine
modules/
  kit/              generic slides to copy into a deck and rewrite (text, figures, table, roadmap, chart, quote, team…)
  core/             Innovative Tech: crafts, service map, offers, ways of working, plays, sample case and references
  base/             the client-deck base: who we are, domains, offers, managed OpenShift, five moments, next step
  devoteam/         group context: Devoteam figures, Benelux, the eight domains
layouts/            one CSS file per layout, scoped .l-<layout>
theme/              tokens and 2026 brand, components, the presentation engine and the module selector
assets/             fonts, Devoteam 3D icons, brand photos, partner logos, flags, maps
tools/              checks: screenshots, PDF export, before/after comparison, image helpers
people.example.json the people file format, with two sample people
```

## Make a deck

```bash
python3 build.py --new q4-review "Q4 Review"                      # an internal deck
python3 build.py --new acme-kickoff "ACME Kick-off" --client "ACME" # a deck for a client or partner
python3 build.py --add q4-review kit/roadmap --chapter "The plan"   # copy a kit slide into the deck, to rewrite
python3 build.py --add q4-review core/service-map                   # share any other module as it is
python3 build.py decks/q4-review.json
python3 build.py --check                                            # TODOs, missing files, sample slides
```

A copied kit slide keeps `data-sample` and shows a yellow TODO until its text is rewritten and the
attribute removed, so sample text can never be presented by accident. Comments in modules, layouts,
the theme and scripts are notes for the authors: the build strips them, so they never travel inside a
deck. Speaker notes do travel (the N window): write them for the presenter, not about the client. The cover and the closing are
filled from `vars` in the deck file. See `CONTRIBUTING.md` for how a module is written.

## Your own content stays yours

The `.gitignore` is an allowlist: everything is ignored unless it is named there. Your decks
(`decks/*.json` except the demo), client modules (`modules/clients/`, `modules/decks/`), builds
(`dist/`), people (`people.json`, `assets/people/`), client logos and pictures (`assets/refs/`,
`assets/clients/`, `assets/events/`) stay on your machine whatever you `git add`.

When a shared module needs real content for your decks (customer names, logos, figures), keep your
version in **`local/modules/<same id>.html`**: the build reads it in place of the shared one, for
every deck, and git never shares `local/`. The shared version keeps sample content.

`people.json` (copy `people.example.json`) lists the people who appear on team and next-step
slides; a deck names them under `"people"`.

## Check a deck

The tools run on macOS with Google Chrome (headless, own profile: your Chrome is left alone).

```bash
SCALE=0.5 tools/shot.sh demo /tmp/shots 1 2 3   # screenshots of slides 1, 2, 3, at rest
tools/pdf.sh demo /tmp/pdf                       # the PDF as the PDF button makes it, every page as PNG
tools/diff.sh /tmp/before /tmp/after             # share of pixels changed, page by page
```

`pdf.sh` and `whiten.sh` compile small Swift helpers on first use (Xcode command line tools).

## Images

Brand photos are in `assets/img/`, 3D icons in `assets/icons3d/`. New illustrations are made with
Nano Banana through the Gemini API: `python3 tools/nano.py "<prompt>" <out.jpg>`, with your own key
in `~/.config/devoteam-deck/gemini-api-key`, outside the repository. Never commit a key.

## Contributing

Read [`CONTRIBUTING.md`](../CONTRIBUTING.md): one branch per change, a pull request with before/after
screenshots, and no client, figure or person in any tracked file.
