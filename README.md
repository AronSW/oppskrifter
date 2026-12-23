# oppskrifter.werkland.no

Aron's recipes, at https://oppskrifter.werkland.no. Each recipe has its own page, a QR code and a printable A6 card.
The QR code opens a short taste questionnaire; answers are stored in Cloudflare and only Aron reads the comments.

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

## Taste feedback

The QR code on each card opens `<recipe>/smak/`: one question per item in `spør om:` (default: Søtt, Salt), each with
"For mye · Mye · Passe · Kjente det ikke", plus an optional comment and name. You can also write `Spør om: søtt, sjokolade`
as a plain line in the recipe instead of in the header.

- Answers are tied to the recipe's `versjon`, so after a change you get fresh numbers.
- The recipe page shows the tallies for the current version. Comments and names are only on your private page.
- Read everything at `<API address>/admin` (log in with any user name and the `ADMIN_PASSORD` password).

### One-time Cloudflare setup

1. Create a free account at https://dash.cloudflare.com/sign-up.
2. Open **Workers & Pages** once and pick a workers.dev subdomain when asked. Copy the **Account ID** shown there.
3. **My Profile → API Tokens → Create Token**, use the template **Edit Cloudflare Workers**, add the permission
   **Account · D1 · Edit**, and create it. Copy the token.
4. In this repo on GitHub: **Settings → Secrets and variables → Actions → New repository secret**, add
   `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` and `ADMIN_PASSORD` (a password you choose for reading answers).
5. **Actions → Feedback API - deploy to Cloudflare → Run workflow.** The "Deploy" step prints the address,
   e.g. `https://oppskrifter-api.<subdomain>.workers.dev`.
6. Put that address in `api.txt` in the repo root and commit. The questionnaire starts sending answers.

## Print a QR card

Open a recipe, click "QR-kort", and print on A6 (or A4 and cut). The QR code is also at `<recipe>/qr.svg` and `qr.png`.

## Run locally

    pip install markdown segno pillow pillow-heif
    rm -rf _site && cp -r site _site && python3 scripts/bygg_oppskrifter.py oppskrifter _site
    python3 -m http.server -d _site 8000

## Status

- Recipe pages, photos, versions, QR codes and print cards: done. Two example recipes to replace.
- Feedback questionnaire, tallies and private answer page: built; needs the one-time Cloudflare setup above.
