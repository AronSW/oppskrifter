# oppskrifter.werkland.no

Aron's recipes, at https://oppskrifter.werkland.no. Each recipe has its own page, a QR code and a printable A6 card.
Guest feedback (quick choices per ingredient, private comments) is planned but not built yet.

## Add or change a recipe

1. Copy the folder `oppskrifter/_mal/` and give it a short name without spaces, e.g. `oppskrifter/lasagne/`.
   The folder name becomes the address: oppskrifter.werkland.no/lasagne/.
2. Fill in `oppskrift.md`: the header between the `---` lines, then the recipe in Markdown.
3. Drop photos into the same folder (iPhone HEIC works). Name them by date, e.g. `2027-01-10.jpg`, so the newest shows first.
4. Commit to `main`. The site rebuilds in a minute or two.

When you change a recipe after feedback, raise `versjon:` in the header and add a line under `## Versjoner`.
`spør om:` lists what guests will be asked about once feedback is added.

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
