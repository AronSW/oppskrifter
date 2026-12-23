// Taste questionnaire (the page the QR code opens) and the public tallies on recipe pages.
(function () {
  const VALG = ["For mye", "Mye", "Passe", "Kjente det ikke"];

  const skjema = document.getElementById("smak");
  if (skjema) {
    const { api, oppskrift, versjon } = skjema.dataset;
    const sporsmal = JSON.parse(skjema.dataset.sporsmal);
    const status = skjema.querySelector(".status");
    const takk = document.querySelector(".takk");
    const nokkel = `smak:${oppskrift}:${versjon}`;
    const vis = () => { skjema.hidden = true; takk.hidden = false; };
    if (localStorage.getItem(nokkel)) {
      vis();
      takk.querySelector("p").textContent = "Du har allerede svart på denne versjonen. Takk!";
    }
    if (!api) {
      status.textContent = "Svarene kan ikke sendes ennå.";
      skjema.querySelector("button").disabled = true;
    }
    skjema.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const data = new FormData(skjema);
      const svar = {};
      sporsmal.forEach((q, i) => { const v = data.get("q" + i); if (v) svar[q] = v; });
      const kommentar = (data.get("kommentar") || "").trim();
      if (!Object.keys(svar).length && !kommentar) {
        status.textContent = "Velg minst ett svar eller skriv en kommentar.";
        return;
      }
      const knapp = skjema.querySelector("button");
      knapp.disabled = true;
      status.textContent = "Sender …";
      try {
        const r = await fetch(api + "/svar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ oppskrift, versjon, svar, kommentar, navn: data.get("navn"), nettside: data.get("nettside") }),
        });
        const res = await r.json();
        if (!r.ok) throw new Error(res.feil || "Feil");
        localStorage.setItem(nokkel, "1");
        vis();
      } catch (feil) {
        status.textContent = "Kunne ikke sende: " + feil.message + ". Prøv igjen.";
        knapp.disabled = false;
      }
    });
  }

  const boks = document.querySelector(".smakstall");
  if (boks) {
    const { api, oppskrift, versjon } = boks.dataset;
    fetch(`${api}/tall?oppskrift=${encodeURIComponent(oppskrift)}&versjon=${encodeURIComponent(versjon)}`)
      .then((r) => r.json())
      .then(({ antall, sporsmal }) => {
        if (!antall || !sporsmal || !Object.keys(sporsmal).length) return;
        const h2 = document.createElement("h2");
        h2.textContent = `Hva smakerne syntes (${antall} svar)`;
        boks.append(h2);
        for (const [q, tall] of Object.entries(sporsmal)) {
          const sum = VALG.reduce((s, v) => s + (tall[v] || 0), 0) || 1;
          const rad = document.createElement("div");
          rad.className = "tallrad";
          const navn = document.createElement("span");
          navn.className = "q";
          navn.textContent = q;
          const stolpe = document.createElement("div");
          stolpe.className = "stolpe";
          VALG.forEach((v, i) => {
            if (!tall[v]) return;
            const del = document.createElement("span");
            del.className = "v" + i;
            del.style.flexGrow = tall[v];
            del.title = `${v}: ${tall[v]}`;
            del.textContent = `${v} ${tall[v]}`;
            stolpe.append(del);
          });
          rad.append(navn, stolpe);
          boks.append(rad);
        }
        boks.hidden = false;
      })
      .catch(() => {});
  }
})();
