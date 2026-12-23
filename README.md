# oppskrifter.werkland.no

Aron's recipes, at https://oppskrifter.werkland.no. Each recipe has its own page, a QR code and a printable A6 card.
Guest feedback (quick choices per ingredient, private comments) is planned but not built yet.

## Add or change a recipe

1. On GitHub: **Add file → Create new file**, and name it `oppskrifter/<name>/oppskrift.md`.
   Any folder name works (spaces and capitals too); the address becomes e.g. oppskrifter.werkland.no/sarah-bernhardt/.
2. Write the recipe. The top part between the `---` lines is optional (see `oppskrifter/_mal/`).
   Plain lines are fine:
   - `Ingredienser`, `Slik gjør du`, `Tips`, `Versjoner` alone on a line become headings.
   - A short line ending in `:` (e.g. `Mandelbunn:`) becomes a sub-heading.
   - Short lines become a list; steps numbered `1.`, `2.` become a numbered list.
   - Long sentences stay as normal text.
3. Upload photos to the same folder (**Add file → Upload files**). Phone photos work; the newest file name is the main picture.
4. Commit. The site rebuilds in a minute or two.

When you change a recipe after feedback, raise `versjon:` in the header and add a line under `Versjoner`.
`spør om:` lists what guests will be asked about once feedback is added.
On the recipe page, tapping an ingredient or a step crosses it off while you cook.

Folders starting with `_` are not published.

## Print a QR card

Open a recipe, click "Skriv ut kort", and print on A6 (or A4 and cut). The QR code is also at `<recipe>/qr.svg` and `qr.png`.

## Run locally

    pip install markdown segno pillow pillow-heif
    rm -rf _site && cp -r site _site && python3 scripts/bygg_oppskrifter.py oppskrifter _site
    python3 -m http.server -d _site 8000

## Status

- Recipe pages, photos, versions, QR codes and print cards: done. Two example recipes to replace.
- Feedback form and public tallies: waiting on the choice of backend (plan: Cloudflare Worker + D1).
