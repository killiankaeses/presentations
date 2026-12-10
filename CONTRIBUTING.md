# Contributing

Thanks for helping improve the deck system. It is used for real client and partner meetings, so
two things matter more than anything else: **nothing confidential gets in**, and **a shared change
never breaks someone else's deck**.

## The rule that comes first

No client name, client logo, figure (revenue, pipeline, budget, margin), person (name with contact
details, photo), meeting note or document from Drive goes into a tracked file. That includes HTML
comments and speaker notes. Use sample content in shared modules ("A global logistics group",
"Customer logo", "$xM") and keep the real thing in your own `local/modules/<id>.html`, which the
build prefers and git never shares.

The `.gitignore` is an allowlist. To share a new file, add a `!` line for it, and check the file first.

## How to propose a change

1. Branch from `main`: `git switch -c layout/scorecard-meter` (a short, descriptive name).
2. Make the change. Keep a pull request to one idea: a layout fix, a new kit slide, an engine feature.
3. Build the demo and the catalogue: `python3 build.py decks/demo.json` and `python3 build.py --catalogue`.
   Both must finish with no `ERROR`.
4. If you touched anything shared (`build.py`, `theme/`, a layout, a `kit/`, `core/`, `base/` or
   `devoteam/` module), print the decks before and after and compare:

   ```bash
   tools/pdf.sh demo /tmp/before            # on main
   tools/pdf.sh demo /tmp/after             # on your branch
   tools/diff.sh /tmp/before /tmp/after
   ```

   Only the pages you meant to change may move. Do the same with the catalogue if the change can
   reach slides the demo does not use.
5. Open a pull request with the template filled in: what changed, why, and before/after screenshots.
   Killian reviews and merges.

## Writing a module

A module is `modules/<group>/<name>.html` holding one `<section class="slide">`. Its id is its path
(`core/red-hat`).

```html
<!-- What this slide is for, where its content comes from. Stripped at build. -->
<section class="slide" data-name="Red Hat partnership" data-layout="it-redhat"
         data-min="2" data-says="The slide's message in one sentence.">
  <div class="im-head">
    <div class="im-eyebrow rise" style="--d:0s">Our Red Hat partnership</div>
    <h1 class="im-title rise" style="--d:.08s">Your Trusted <span class="gr">Red Hat</span> Partner</h1>
  </div>
  …
  <aside class="s-notes" hidden><p>Speaker notes: the minutes, what to say, what to ask.</p></aside>
</section>
```

- `data-layout` loads `layouts/<layout>.css` (scoped `.l-<layout>`); `data-min` feeds the agenda and the
  selector; `data-says` is shown in the notes window.
- Entrance: `rise` (or `fade`) with a delay `--d`. Step by step: `frag` on each element, revealed by → or
  a click. An interactive slide calls `Deck.frag(n)` so the arrow keys stay in step with clicks.
- Variables: `{{client}}`, `{{date}}` or any key of the deck's `vars`; `{{key|default}}` gives a fallback.
- `<!--#include assets/maps/x.svg -->` inlines a file as markup.
- `<span class="todo"><span>what is missing</span></span>` shows a yellow TODO and is listed by `--check`.

## Words

Slides and notes in British English, in the Devoteam voice: "we" for Devoteam, "you" for the
audience, confident and plain, no emoji. Titles of two to seven words in Title Case, Light, with the
key words in Medium Red Poppy (`<span class="gr">`). Three to five points a slide.

## Brand

Montserrat only. Red Poppy for key words, numbers and the line a slide ends on. No pure black, no
drop shadows, no gradients. Portraits as rounded squares in colour, never circles or black and white.
Partner logos exactly as supplied, from an official source: never redrawn, recoloured or stretched.
States in tables and scorecards always carry a word (`kt-st done|now|risk`), never colour alone. One
series per chart, never two axes, every value in the notes.

## PDF rules for a new layout

Printing puts the page in `body.print-mode`, one slide per 1920×1080 page, and resets `opacity` and
`transform` on every element. So:

- anything hidden at rest (a step text, a panel) is `display:none` in `body.print-mode`;
- an element centred with `transform` gets its `transform` back with `!important` in print mode;
- CSS masks print with hard edges: replace them in print mode with a white veil of the same shape;
- backgrounds print even when "Background graphics" is off.

## Commit messages

Imperative and specific: `Fix the scorecard meter in print`, `Add a two-series kit chart (one axis)`.
