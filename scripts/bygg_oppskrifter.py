#!/usr/bin/env python3
"""Build the recipe pages from the oppskrifter/ folder.

Usage: python3 scripts/bygg_oppskrifter.py OPPSKRIFTER_DIR OUT_DIR [BASE_URL]
  OPPSKRIFTER_DIR  one folder per recipe, e.g. oppskrifter/kyllingcurry/
  OUT_DIR          the built site (e.g. _site), already holding style.css
  BASE_URL         address the QR codes point to (default https://oppskrifter.werkland.no)

Each recipe folder holds:
  oppskrift.md   the recipe: an optional header between --- lines, then the text, either in
                 Markdown or as plain lines (headings, sub-headings and lists are recognised)
  pictures       .jpg .jpeg .png .webp .heic .heif, any names (resized for the web)

Writes OUT_DIR/index.html and, per recipe, OUT_DIR/<folder>/index.html (the recipe),
kort.html (an A6 card to print), qr.svg and qr.png.
Needs: markdown, segno, Pillow (and pillow-heif for iPhone pictures).
"""
import html
import re
import shutil
import json
import sys
import unicodedata
from datetime import date
from pathlib import Path

import markdown
import segno
from PIL import Image, ImageOps

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

BILDE = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
STOR, LITEN = 1800, 700
e = html.escape


def les_tekst(fil):
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return fil.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return ""


def les_oppskrift(fil):
    """Split oppskrift.md into the header (a dict) and the Markdown body."""
    tekst = les_tekst(fil)
    meta = {}
    m = re.match(r"\s*---\s*\n(.*?)\n---\s*\n?(.*)", tekst, re.S)
    if m:
        for linje in m.group(1).splitlines():
            if ":" in linje and not linje.lstrip().startswith("#"):
                k, v = linje.split(":", 1)
                meta[k.strip().lower()] = v.strip()
        tekst = m.group(2)
    # Header fields may also be typed as plain lines in the text, e.g. "Spør om: søtt, sjokolade"
    def hent(treff):
        meta.setdefault(treff.group(1).lower(), treff.group(2).strip())
        return ""
    tekst = re.sub(r"(?im)^\s*(spør om|versjon|porsjoner|tid)\s*:\s*(.+?)\s*$\n?", hent, tekst)
    return meta, tekst


def lagre_bilde(kilde, mal, maks):
    with Image.open(kilde) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((maks, maks))
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        im.save(mal, "JPEG", quality=82, optimize=True, progressive=True)


def side(tittel, innhold, rot="../", ekstra_head=""):
    return f"""<!DOCTYPE html>
<html lang="nb">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(tittel)}</title>
  <link rel="stylesheet" href="{rot}style.css">{ekstra_head}
</head>
<body>
{innhold}
</body>
</html>
"""


VALG = ["For mye", "Mye", "Passe", "Kjente det ikke"]
STANDARD_SPORSMAL = ["Søtt", "Salt"]

SEKSJONER = {"ingredienser", "ingrediens", "du trenger", "slik gjør du", "fremgangsmåte", "framgangsmåte",
             "tips", "tips og triks", "versjoner", "servering", "pynt"}


def slug(tekst):
    t = tekst.lower().replace("æ", "ae").replace("ø", "o").replace("å", "a")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "oppskrift"


def er_markdown(tekst):
    return bool(re.search(r"^\s*(#|[-*+] |\d+[.)] )", tekst, re.M))


def enkel_til_markdown(tekst):
    """Turn a recipe typed as plain lines into Markdown.

    "Ingredienser", "Slik gjør du" etc. alone on a line become headings, a short line ending in ":"
    becomes a subheading ("Mandelbunn:"), runs of short lines become a list, long lines stay text.
    """
    ut, liste = [], []
    seksjon = ""  # current section, so prose under the ingredients can get its own heading

    def tom_liste():
        if liste:
            ut.append("\n".join(f"- {l}" for l in liste))
            liste.clear()

    for linje in (l.strip() for l in tekst.splitlines()):
        ren = linje.rstrip(":").strip()
        if not linje:
            tom_liste()
        elif ren.lower() in SEKSJONER:
            tom_liste()
            seksjon = ren.lower()
            ut.append(f"## {ren}")
        elif linje.endswith(":") and len(linje) <= 40:
            tom_liste()
            ut.append(f"### {ren}")
        elif len(linje) <= 60 and not linje.endswith("."):
            liste.append(linje)
        else:
            tom_liste()
            if seksjon in ("ingredienser", "ingrediens", "du trenger"):
                seksjon = "slik gjør du"
                ut.append("## Slik gjør du")
            ut.append(linje)
    tom_liste()
    return "\n\n".join(ut)


def del_i_seksjoner(kropp):
    """Wrap each <h2> and what follows it in <section class="del del-<name>">."""
    deler = re.split(r"(?=<h2>)", kropp)
    ut = []
    for d in deler:
        m = re.match(r"<h2>(.*?)</h2>", d)
        if m:
            ut.append(f'<section class="del del-{slug(html.unescape(re.sub("<[^>]+>", "", m.group(1))))}">{d}</section>')
        elif d.strip():
            ut.append(f'<div class="del del-intro">{d}</div>')
    return "\n".join(ut)


KRYSS_AV = """<script>
// Tap an ingredient or a step to cross it off while cooking.
document.querySelectorAll('.del-ingredienser li, .del-du-trenger li, .del-slik-gjor-du li, .del-fremgangsmate li, .del-framgangsmate li')
  .forEach(li => li.addEventListener('click', () => li.classList.toggle('ferdig')));
</script>"""


def bygg_en(mappe, ut_dir, base_url, api=""):
    fil = next(f for f in sorted(mappe.iterdir()) if f.is_file() and f.name.lower() in ("oppskrift.md", "oppskrift.txt"))
    meta, tekst = les_oppskrift(fil)
    if not meta:
        print(f"  ! {mappe.name}: ingen topptekst (--- tittel: ... ---), bruker mappenavnet som tittel", file=sys.stderr)
    navn = slug(mappe.name)
    tittel = meta.get("tittel") or mappe.name.replace("-", " ").strip()
    versjon = meta.get("versjon", "1")
    mal = ut_dir / navn
    if mal.exists():
        shutil.rmtree(mal)
    mal.mkdir(parents=True)

    # Pictures: sorted by file name, newest first (camera names like 20261223_195149.jpg sort by date)
    bilder = []
    for fil in sorted((p for p in mappe.iterdir() if p.suffix.lower() in BILDE), key=lambda p: p.name.lower(), reverse=True):
        stamme = slug(fil.stem) if fil.stem else "bilde"
        try:
            lagre_bilde(fil, mal / f"{stamme}.jpg", STOR)
            lagre_bilde(fil, mal / f"{stamme}-liten.jpg", LITEN)
        except Exception as feil:  # a broken picture must not stop the deploy
            print(f"  ! hoppet over {fil}: {feil}", file=sys.stderr)
            continue
        bilder.append(stamme)

    sporsmal = [q.strip()[:1].upper() + q.strip()[1:] for q in meta.get("spør om", "").split(",") if q.strip()] or STANDARD_SPORSMAL

    # QR code to the taste questionnaire
    url = f"{base_url.rstrip('/')}/{navn}/smak/"
    qr = segno.make(url, error="m")
    qr.save(mal / "qr.svg", scale=10, border=2, dark="#1d1d1f")
    qr.save(mal / "qr.png", scale=12, border=2)

    fakta = []
    if meta.get("porsjoner"):  # "4" -> "4 porsjoner", "20 boller" stays as written
        p = meta["porsjoner"]
        fakta.append(e(p) + (" porsjoner" if p.isdigit() else ""))
    if meta.get("tid"):
        fakta.append(e(meta["tid"]))
    if "versjon" in meta:
        fakta.append(f"versjon {e(versjon)}")
    if not er_markdown(tekst):
        tekst = enkel_til_markdown(tekst)
    kropp = del_i_seksjoner(markdown.markdown(tekst, extensions=["sane_lists"]))

    topp = f'<a class="toppbilde" href="{bilder[0]}.jpg"><img src="{bilder[0]}-liten.jpg" alt="{e(tittel)}"></a>' if bilder else ""
    galleri = ""
    if len(bilder) > 1:
        galleri = '<h2>Bilder</h2><div class="galleri">' + "".join(
            f'<a href="{b}.jpg"><img src="{b}-liten.jpg" alt="{e(tittel)}" loading="lazy"></a>' for b in bilder[1:]) + "</div>"
    # Ingredients beside the steps only when there is something to put beside them
    seksjoner = re.findall(r'class="del del-([a-z0-9-]+)"', kropp)
    har_ingr = any(x in ("ingredienser", "du-trenger") for x in seksjoner)
    har_annet = any(x not in ("ingredienser", "du-trenger", "versjoner") for x in seksjoner)
    to_kol = " to-kolonner" if har_ingr and har_annet else ""
    piller = "".join(f"<li>{f}</li>" for f in fakta)
    innhold = f"""<main class="wrap{' bred' if to_kol else ''}">
  <header><a class="brand" href="../">← Alle oppskrifter</a><a class="knapp" href="kort.html">QR-kort</a></header>
  <article class="oppskrift">
    <div class="topp{' med-bilde' if bilder else ''}">
      <div>
        <h1>{e(tittel)}</h1>
        {f'<ul class="fakta">{piller}</ul>' if piller else ""}
      </div>
      {topp}
    </div>
    <div class="tekst{to_kol}">{kropp}</div>
    {galleri}
    {f'<section class="smakstall" data-api="{e(api)}" data-oppskrift="{navn}" data-versjon="{e(versjon)}" hidden></section>' if api else ""}
  </article>
</main>
{KRYSS_AV}
{'<script src="../smak.js"></script>' if api else ""}"""
    (mal / "index.html").write_text(side(tittel, innhold), encoding="utf-8")

    forsidebilde = f'<img class="kortbilde" src="{bilder[0]}-liten.jpg" alt="">' if bilder else ""
    kort = f"""<main class="kort">
  {forsidebilde}
  <h1>{e(tittel)}</h1>
  <img class="qr" src="qr.svg" alt="QR-kode til {e(url)}">
  <p>Skann og si hva du synes</p>
  <p class="url">{e(url.split('://', 1)[-1])}</p>
</main>
<p class="skjul-utskrift"><button onclick="print()">Skriv ut</button> <a href="./">Tilbake</a></p>"""
    (mal / "kort.html").write_text(side(f"Kort: {tittel}", kort, ekstra_head='\n  <link rel="stylesheet" href="../kort.css">'), encoding="utf-8")

    (mal / "smak").mkdir()
    sporsmal_html = "".join(
        f'<fieldset class="sporsmal"><legend>{e(q)}</legend><div class="valg">'
        + "".join(f'<label><input type="radio" name="q{i}" value="{v}"><span>{v}</span></label>' for v in VALG)
        + "</div></fieldset>" for i, q in enumerate(sporsmal))
    bilde_smak = f'<img class="smakbilde" src="../{bilder[0]}-liten.jpg" alt="">' if bilder else ""
    skjema = f"""<main class="wrap smak">
  {bilde_smak}
  <p class="overtittel">Hva synes du om</p>
  <h1>{e(tittel)}</h1>
  <form id="smak" data-api="{e(api)}" data-oppskrift="{navn}" data-versjon="{e(versjon)}"
        data-sporsmal="{e(json.dumps(sporsmal, ensure_ascii=False))}">
    {sporsmal_html}
    <label class="felt">Kommentar <span>(valgfritt)</span><textarea name="kommentar" rows="3" maxlength="2000"></textarea></label>
    <label class="felt">Navn <span>(valgfritt)</span><input name="navn" maxlength="80" autocomplete="given-name"></label>
    <label class="felle" aria-hidden="true">Nettside<input name="nettside" tabindex="-1" autocomplete="off"></label>
    <button type="submit">Send</button>
    <p class="status" role="status"></p>
  </form>
  <div class="takk" hidden><h2>Takk!</h2><p>Jeg bruker svarene til å gjøre oppskriften bedre.</p></div>
  <p class="lenke"><a href="../">Se oppskriften</a></p>
</main>
<script src="../../smak.js"></script>"""
    (mal / "smak" / "index.html").write_text(side(f"Hva synes du om {tittel}?", skjema, rot="../../"), encoding="utf-8")

    print(f"{mappe.name} -> /{navn}/: {len(bilder)} bilder")
    return {"navn": navn, "tittel": tittel, "fakta": " · ".join(fakta), "bilde": bilder[0] if bilder else ""}


def main(kilde_dir, ut_dir, base_url="https://oppskrifter.werkland.no"):
    kilde_dir, ut_dir = Path(kilde_dir), Path(ut_dir)
    api_fil = kilde_dir.resolve().parent / "api.txt"  # address of the feedback API (the Cloudflare Worker)
    api = les_tekst(api_fil).strip().rstrip("/") if api_fil.exists() else ""
    if not api:
        print("  ! api.txt mangler: spørreskjemaet kan ikke sende svar ennå", file=sys.stderr)
    oppskrifter = []
    for mappe in sorted(p for p in kilde_dir.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
        filer = [f for f in mappe.iterdir() if f.is_file() and f.name.lower() in ("oppskrift.md", "oppskrift.txt")]
        if not filer:
            print(f"  ! {mappe.name}: mangler oppskrift.md, hoppet over", file=sys.stderr)
            continue
        oppskrifter.append(bygg_en(mappe, ut_dir, base_url, api))
    oppskrifter.sort(key=lambda o: o["tittel"].lower())
    kort = "".join(
        f'<li><a href="{o["navn"]}/">'
        + (f'<img src="{o["navn"]}/{o["bilde"]}-liten.jpg" alt="" loading="lazy">' if o["bilde"] else '<div class="ingen-bilde"></div>')
        + f'<h3>{e(o["tittel"])}</h3>' + (f'<p>{o["fakta"]}</p>' if o["fakta"] else "") + '</a></li>' for o in oppskrifter)
    innhold = f"""<main class="wrap">
  <section class="hero">
    <h1>Oppskrifter</h1>
    <p class="lead">Mat jeg lager, justert etter hva dere sier.</p>
  </section>
  <ul class="cards">{kort or "<li><p>Ingen oppskrifter ennå.</p></li>"}</ul>
  <footer>Oppdatert {date.today().isoformat()}</footer>
</main>"""
    (ut_dir / "index.html").write_text(side("Oppskrifter", innhold, rot=""), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
