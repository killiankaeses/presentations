# Deck system: instructions for Claude

This folder is a git repository shared with Devoteam colleagues. Its `.gitignore` is an allowlist:
read `.github/README.md` and `CONTRIBUTING.md` before changing a shared file.

- Never put a client name, client logo, figure, person (contact details or photo), meeting note or Drive
  content into a tracked file, comments and speaker notes included. Shared modules keep sample content;
  real content for one person's decks goes in `local/modules/<same id>.html`, which the build prefers and
  git never shares. Decks, client modules (`modules/clients/`, `modules/decks/`), `people.json`,
  `assets/people/`, `assets/refs/`, `assets/clients/` and `dist/` stay local.
- Before changing anything shared (`build.py`, `theme/`, `layouts/`, `modules/kit|core|base|devoteam/`),
  print the decks with `tools/pdf.sh` before and after and compare with `tools/diff.sh`: only the intended
  pages may move.
- Before staging, run `git status` and read every file it lists as new or changed; never force-add an
  ignored file (`git add -f`).
- Slides and notes in British English, in the Devoteam voice, on the Devoteam 2026 brand.
