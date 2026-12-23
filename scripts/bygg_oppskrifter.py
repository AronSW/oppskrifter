#!/usr/bin/env python3
"""Build the recipe pages from the oppskrifter/ folder.

Usage: python3 scripts/bygg_oppskrifter.py OPPSKRIFTER_DIR OUT_DIR [BASE_URL]
  OPPSKRIFTER_DIR  one folder per recipe, e.g. oppskrifter/kyllingcurry/
  OUT_DIR          the built site (e.g. _site), already holding style.css
  BASE_URL         address the QR codes point to (default https://oppskrifter.werkland.no)

Each recipe folder holds:
  oppskrift.md   the recipe: a short header between --- lines, then the text in Markdown
  pictures       .jpg .jpeg .png .webp .heic .heif, any names (resized for the web)

Writes OUT_DIR/index.html and, per recipe, OUT_DIR/<folder>/index.html (the recipe),
kort.html (an A6 card to print), qr.svg and qr.png.
Needs: markdown, segno, Pillow (and pillow-heif for iPhone pictures).
"""
import html
import re
import shutil
import sys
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


def bygg_en(mappe, ut_dir, base_url):
    meta, tekst = les_oppskrift(mappe / "oppskrift.md")
    navn = mappe.name
    tittel = meta.get("tittel") or navn.replace("-", " ").capitalize()
    versjon = meta.get("versjon", "1")
    mal = ut_dir / navn
    mal.mkdir(parents=True, exist_ok=True)

    # Pictures, newest file name last in the folder = shown first (name them 2027-01-10 etc.)
    bilder = []
    for fil in sorted((p for p in mappe.iterdir() if p.suffix.lower() in BILDE), key=lambda p: p.name.lower(), reverse=True):
        stamme = re.sub(r"[^a-z0-9]+", "-", fil.stem.lower()).strip("-") or "bilde"
        try:
            lagre_bilde(fil, mal / f"{stamme}.jpg", STOR)
            lagre_bilde(fil, mal / f"{stamme}-liten.jpg", LITEN)
        except Exception as feil:  # a broken picture must not stop the deploy
            print(f"  ! hoppet over {fil}: {feil}", file=sys.stderr)
            continue
        bilder.append(stamme)

    # QR code to the recipe page
    url = f"{base_url.rstrip('/')}/{navn}/"
    qr = segno.make(url, error="m")
    qr.save(mal / "qr.svg", scale=10, border=2, dark="#1d1d1f")
    qr.save(mal / "qr.png", scale=12, border=2)

    fakta = []
    if meta.get("porsjoner"):  # "4" -> "4 porsjoner", "20 boller" stays as written
        p = meta["porsjoner"]
        fakta.append(e(p) + (" porsjoner" if p.isdigit() else ""))
    if meta.get("tid"):
        fakta.append(e(meta["tid"]))
    fakta.append(f"versjon {e(versjon)}")
    kropp = markdown.markdown(tekst, extensions=["sane_lists"])
    galleri = ""
    if bilder:
        galleri = '<div class="galleri">' + "".join(
            f'<a href="{b}.jpg"><img src="{b}-liten.jpg" alt="{e(tittel)}" loading="lazy"></a>' for b in bilder) + "</div>"
    innhold = f"""<main class="wrap">
  <header><a class="brand" href="../">oppskrifter.werkland.no</a><a href="kort.html">Skriv ut kort</a></header>
  <article class="oppskrift">
    <h1>{e(tittel)}</h1>
    <p class="fakta">{" · ".join(fakta)}</p>
    {galleri}
    {kropp}
  </article>
</main>"""
    (mal / "index.html").write_text(side(tittel, innhold), encoding="utf-8")

    forsidebilde = f'<img class="kortbilde" src="{bilder[0]}-liten.jpg" alt="">' if bilder else ""
    kort = f"""<main class="kort">
  {forsidebilde}
  <h1>{e(tittel)}</h1>
  <img class="qr" src="qr.svg" alt="QR-kode til {e(url)}">
  <p>Skann for oppskriften</p>
  <p class="url">{e(url.split('://', 1)[-1])}</p>
</main>
<p class="skjul-utskrift"><button onclick="print()">Skriv ut</button> <a href="./">Tilbake</a></p>"""
    (mal / "kort.html").write_text(side(f"Kort: {tittel}", kort, ekstra_head='\n  <link rel="stylesheet" href="../kort.css">'), encoding="utf-8")

    print(f"{navn}: versjon {versjon}, {len(bilder)} bilder")
    return {"navn": navn, "tittel": tittel, "fakta": " · ".join(fakta), "bilde": bilder[0] if bilder else ""}


def main(kilde_dir, ut_dir, base_url="https://oppskrifter.werkland.no"):
    kilde_dir, ut_dir = Path(kilde_dir), Path(ut_dir)
    oppskrifter = []
    for mappe in sorted(p for p in kilde_dir.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
        if not (mappe / "oppskrift.md").exists():
            print(f"  ! {mappe.name}: mangler oppskrift.md, hoppet over", file=sys.stderr)
            continue
        if (ut_dir / mappe.name).exists():
            shutil.rmtree(ut_dir / mappe.name)
        oppskrifter.append(bygg_en(mappe, ut_dir, base_url))
    oppskrifter.sort(key=lambda o: o["tittel"].lower())
    kort = "".join(
        f'<li><a href="{o["navn"]}/">'
        + (f'<img src="{o["navn"]}/{o["bilde"]}-liten.jpg" alt="" loading="lazy">' if o["bilde"] else "")
        + f'<h3>{e(o["tittel"])}</h3><p>{o["fakta"]}</p></a></li>' for o in oppskrifter)
    innhold = f"""<main class="wrap">
  <section class="hero">
    <h1>Mat</h1>
    <p class="lead">Oppskriftene mine, justert etter hva dere sier.</p>
  </section>
  <ul class="cards">{kort or "<li><p>Ingen oppskrifter ennå.</p></li>"}</ul>
  <footer>Oppdatert {date.today().isoformat()}</footer>
</main>"""
    (ut_dir / "index.html").write_text(side("Mat", innhold, rot=""), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
