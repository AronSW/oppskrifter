// Taste feedback for oppskrifter.werkland.no.
//   POST /svar            store one answer (from the questionnaire page)
//   GET  /tall?oppskrift=&versjon=   public tallies, no comments or names
//   GET  /admin           all answers with comments, behind a password (secret ADMIN_PASSORD)

const VALG = ["For mye", "Mye", "Passe", "Kjente det ikke"];
const MAKS_PER_TIME = 20; // answers per sender per hour

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...cors } });

const tekst = (v, maks) => String(v ?? "").trim().slice(0, maks);

async function hash(s) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].slice(0, 12).map((x) => x.toString(16).padStart(2, "0")).join("");
}

async function lagreSvar(request, env) {
  let d;
  try {
    d = await request.json();
  } catch {
    return json({ feil: "Ugyldig svar" }, 400);
  }
  if (d.nettside) return json({ ok: true }); // honeypot field filled in: a bot
  const oppskrift = tekst(d.oppskrift, 80);
  const versjon = tekst(d.versjon, 10) || "1";
  if (!/^[a-z0-9-]+$/.test(oppskrift)) return json({ feil: "Ukjent oppskrift" }, 400);
  const svar = {};
  for (const [k, v] of Object.entries(d.svar || {}).slice(0, 20)) {
    if (VALG.includes(v)) svar[tekst(k, 40)] = v;
  }
  const kommentar = tekst(d.kommentar, 2000);
  if (!Object.keys(svar).length && !kommentar) return json({ feil: "Tomt svar" }, 400);

  const avsender = await hash((request.headers.get("CF-Connecting-IP") || "") + (env.SALT || "oppskrifter"));
  const enTimeSiden = new Date(Date.now() - 3600e3).toISOString();
  const { n } = await env.DB.prepare("SELECT COUNT(*) AS n FROM svar WHERE avsender = ? AND tid > ?")
    .bind(avsender, enTimeSiden).first();
  if (n >= MAKS_PER_TIME) return json({ feil: "For mange svar, prøv igjen senere" }, 429);

  await env.DB.prepare("INSERT INTO svar (tid, oppskrift, versjon, svar, kommentar, navn, avsender) VALUES (?, ?, ?, ?, ?, ?, ?)")
    .bind(new Date().toISOString(), oppskrift, versjon, JSON.stringify(svar), kommentar, tekst(d.navn, 80), avsender)
    .run();
  return json({ ok: true });
}

async function tall(url, env) {
  const oppskrift = url.searchParams.get("oppskrift") || "";
  const versjon = url.searchParams.get("versjon") || "1";
  const { results } = await env.DB.prepare("SELECT svar FROM svar WHERE oppskrift = ? AND versjon = ?")
    .bind(oppskrift, versjon).all();
  const sporsmal = {};
  for (const r of results) {
    for (const [k, v] of Object.entries(JSON.parse(r.svar))) {
      sporsmal[k] ??= Object.fromEntries(VALG.map((x) => [x, 0]));
      sporsmal[k][v] = (sporsmal[k][v] || 0) + 1;
    }
  }
  return json({ antall: results.length, sporsmal });
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function innlogget(request, env) {
  const [type, verdi] = (request.headers.get("Authorization") || "").split(" ");
  if (type !== "Basic" || !verdi || !env.ADMIN_PASSORD) return false;
  const passord = atob(verdi).split(":").slice(1).join(":");
  return passord === env.ADMIN_PASSORD;
}

async function admin(request, env) {
  if (!innlogget(request, env)) {
    return new Response("Logg inn med passordet ditt (brukernavn kan være hva som helst).", {
      status: 401, headers: { "WWW-Authenticate": 'Basic realm="Oppskrifter", charset="UTF-8"' },
    });
  }
  const { results } = await env.DB.prepare("SELECT * FROM svar ORDER BY oppskrift, versjon DESC, tid DESC").all();
  const grupper = new Map();
  for (const r of results) {
    const nokkel = `${r.oppskrift} · versjon ${r.versjon}`;
    if (!grupper.has(nokkel)) grupper.set(nokkel, []);
    grupper.get(nokkel).push(r);
  }
  let html = "";
  for (const [nokkel, rader] of grupper) {
    const telling = {};
    for (const r of rader) for (const [k, v] of Object.entries(JSON.parse(r.svar))) {
      telling[k] ??= Object.fromEntries(VALG.map((x) => [x, 0]));
      telling[k][v]++;
    }
    html += `<section><h2>${esc(nokkel)} <small>(${rader.length} svar)</small></h2><table class="tall"><tr><th></th>${VALG.map((v) => `<th>${v}</th>`).join("")}</tr>`;
    for (const [k, t] of Object.entries(telling)) html += `<tr><th>${esc(k)}</th>${VALG.map((v) => `<td>${t[v] || ""}</td>`).join("")}</tr>`;
    html += "</table><ul>";
    for (const r of rader) {
      const s = Object.entries(JSON.parse(r.svar)).map(([k, v]) => `${esc(k)}: <b>${esc(v)}</b>`).join(" · ");
      html += `<li><span class="dato">${esc(r.tid.slice(0, 16).replace("T", " "))}${r.navn ? " · " + esc(r.navn) : ""}</span><br>${s}${r.kommentar ? `<p>${esc(r.kommentar)}</p>` : ""}</li>`;
    }
    html += "</ul></section>";
  }
  return new Response(`<!DOCTYPE html><html lang="nb"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Tilbakemeldinger</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:0 auto;padding:1rem 1.25rem;color:#1d1d1f;background:#fbfbf9}h2{margin:2rem 0 .5rem;font-size:1.15rem}small{color:#5f6368;font-weight:400}
table{border-collapse:collapse;margin:.5rem 0 1rem;font-size:.9rem}th,td{border:1px solid #e5e5e0;padding:.25rem .6rem;text-align:center}th:first-child{text-align:left}
ul{list-style:none;padding:0}li{background:#fff;border:1px solid #e5e5e0;border-radius:8px;padding:.6rem .8rem;margin:.5rem 0}.dato{color:#5f6368;font-size:.85rem}p{margin:.4rem 0 0}</style></head>
<body><h1>Tilbakemeldinger</h1>${html || "<p>Ingen svar ennå.</p>"}</body></html>`, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });
    try {
      if (url.pathname === "/svar" && request.method === "POST") return await lagreSvar(request, env);
      if (url.pathname === "/tall" && request.method === "GET") return await tall(url, env);
      if (url.pathname === "/admin") return await admin(request, env);
      return json({ ok: true, tjeneste: "oppskrifter-api" });
    } catch (feil) {
      console.error(feil);
      return json({ feil: "Noe gikk galt" }, 500);
    }
  },
};
