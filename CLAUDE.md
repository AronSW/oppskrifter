# oppskrifter

## Goal
Aron's recipe site at https://oppskrifter.werkland.no on GitHub Pages. Guests scan a QR code per recipe; later they'll give quick private feedback so Aron can adjust the recipe.

## Context
- Recipes live in `oppskrifter/<any folder name>/oppskrift.md` (optional header + Markdown or plain lines, which the script turns into headings/lists) with photos beside them. Folder names are slugged for the URL. Folders starting with `_` are skipped.
- `scripts/bygg_oppskrifter.py` builds `_site/` (pages, QR codes, A6 cards) in the deploy; it is the one build step. Output is plain static files.
- `site/` holds the static parts (style.css, kort.css, 404.html, CNAME oppskrifter.werkland.no).
- Deployed by `.github/workflows/pages.yml` on pushes to `main`.
- Site text is Norwegian. Keep adding a recipe as easy as copying a folder.
- Feedback: QR -> `<recipe>/smak/` questionnaire (scale "For mye / Mye / Passe / Kjente det ikke" per item in `spør om:`, optional comment/name). Stored by the Cloudflare Worker in `worker/` (D1, deployed by `.github/workflows/worker.yml`); `api.txt` holds its address. Tallies are public on recipe pages, comments only at `/admin` (basic auth, secret ADMIN_PASSORD).

## Conventions
- No frameworks, trackers or external fonts. Relative links only (QR codes use the full oppskrifter.werkland.no URL).
