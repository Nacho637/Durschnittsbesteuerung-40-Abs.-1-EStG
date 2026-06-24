"""Leichtgewichtiges Web-Frontend für den Pauschalierungsrechner.

Nutzt ausschließlich die Python-Standardbibliothek (http.server) — keine externen
Abhängigkeiten. Startet einen lokalen Server mit einem Eingabeformular und einer
Ergebnisanzeige, die dieselbe Logik wie CLI/Bibliothek verwendet.

Start:
    python -m pauschalierung40.webapp            # http://127.0.0.1:8000
    python -m pauschalierung40.webapp --port 9000
"""

import argparse
import json
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .core import pauschalierung_40
from .kist import KIST_SAETZE, kist_satz_fuer_land
from .cli import format_eur, format_prozent

PAGE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pauschalierungsrechner § 40 Abs. 1 EStG</title>
<style>
  :root {{ --bg:#f4f6f9; --card:#fff; --accent:#1e5aa8; --line:#dde3ea; --text:#1c2733; }}
  * {{ box-sizing:border-box; }}
  body {{ font-family:system-ui,Segoe UI,Roboto,Arial,sans-serif; margin:0;
         background:var(--bg); color:var(--text); line-height:1.5; }}
  .wrap {{ max-width:920px; margin:0 auto; padding:24px 16px 64px; }}
  h1 {{ font-size:1.4rem; margin:0 0 4px; }}
  .sub {{ color:#5a6b7b; font-size:.9rem; margin-bottom:24px; }}
  .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:24px; }}
  @media (max-width:760px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px;
          padding:20px 22px; box-shadow:0 1px 2px rgba(0,0,0,.04); }}
  label {{ display:block; font-size:.82rem; font-weight:600; margin:12px 0 4px; }}
  input, select {{ width:100%; padding:9px 10px; border:1px solid var(--line);
          border-radius:8px; font-size:1rem; background:#fff; }}
  .row {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
  button {{ margin-top:20px; width:100%; padding:12px; border:0; border-radius:8px;
          background:var(--accent); color:#fff; font-size:1rem; font-weight:600;
          cursor:pointer; }}
  button:hover {{ background:#17498a; }}
  .res-line {{ display:flex; justify-content:space-between; padding:7px 0;
          border-bottom:1px solid var(--line); font-variant-numeric:tabular-nums; }}
  .res-line span:last-child {{ font-weight:600; }}
  .res-head {{ font-weight:700; margin:14px 0 2px; color:var(--accent); }}
  .total {{ font-size:1.1rem; }}
  .placeholder {{ color:#8a99a8; text-align:center; padding:40px 0; }}
  .err {{ color:#b00020; background:#fde8ea; padding:10px 12px; border-radius:8px; }}
  .note {{ font-size:.78rem; color:#5a6b7b; margin-top:16px; }}
  fieldset {{ border:1px solid var(--line); border-radius:8px; padding:8px 14px 14px; margin:0; }}
  legend {{ font-size:.8rem; font-weight:600; padding:0 6px; color:var(--accent); }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Pauschalierungsrechner § 40 Abs. 1 EStG</h1>
  <div class="sub">Lohnsteuerpauschalierung sonstiger Bezüge (z. B. betriebliche
    Krankenversicherung) · R 40.1 Abs. 3 LStR · Veranlagung 2026</div>
  <div class="grid">
    <div class="card">
      <form id="f">
        <label>Summe der pauschal zu versteuernden Bezüge (EUR)</label>
        <input name="summe_bezuege" type="number" step="0.01" min="0" value="1000" required>

        <label>Summe steuerpflichtiges Jahresbrutto aller AN (EUR)</label>
        <input name="summe_brutto" type="number" step="0.01" min="0" value="1200000" required>

        <fieldset style="margin-top:14px">
          <legend>Arbeitnehmer je Steuerklassen-Gruppe</legend>
          <div class="row">
            <div><label>StKl I / IV</label>
              <input name="n_I_IV" type="number" min="0" value="10"></div>
            <div><label>StKl II (Alleinerziehend)</label>
              <input name="n_II" type="number" min="0" value="10"></div>
          </div>
          <div class="row">
            <div><label>StKl III</label>
              <input name="n_III" type="number" min="0" value="5"></div>
            <div><label>StKl V / VI</label>
              <input name="n_V_VI" type="number" min="0" value="5"></div>
          </div>
        </fieldset>

        <label>Bundesland (Kirchensteuersatz)</label>
        <select name="bundesland">{land_options}</select>

        <label>Kalibrierung k (optional, Heuristik – leer lassen)</label>
        <input name="kalibrierung" type="number" step="0.01" min="0.01" placeholder="(aus)">

        <button type="submit">Berechnen</button>
      </form>
    </div>
    <div class="card">
      <div id="out"><div class="placeholder">Parameter eingeben und „Berechnen“ klicken.</div></div>
      <div class="note">Schätz-/Plausibilisierungsinstrument. Der rechtsverbindliche
        Pauschsteuersatz ergibt sich aus dem Bescheid des Betriebsstättenfinanzamts.
        Bei mehreren AN kann der Satz geringfügig vom Haufe-Rechner abweichen
        (Progressions-Krümmung, siehe README §7).</div>
    </div>
  </div>
</div>
<script>
const f = document.getElementById('f'), out = document.getElementById('out');
f.addEventListener('submit', async (e) => {{
  e.preventDefault();
  out.innerHTML = '<div class="placeholder">Berechne…</div>';
  const params = new URLSearchParams(new FormData(f));
  const r = await fetch('/api/calc?' + params.toString());
  const d = await r.json();
  if (!r.ok || d.error) {{
    out.innerHTML = '<div class="err">' + (d.error || 'Fehler') + '</div>';
    return;
  }}
  const L = (label, val, cls='') =>
    `<div class="res-line ${{cls}}"><span>${{label}}</span><span>${{val}}</span></div>`;
  out.innerHTML =
    L('Anzahl Arbeitnehmer', d.anzahl_an) +
    L('Durchschnittlicher Arbeitslohn', d.durchschnitt_arbeitslohn + ' €') +
    L('Durchschnittl. pausch. Bezug (/216)', d.durchschnitt_bezug_aufger + ' €') +
    '<div class="res-head">Jahreslohnsteuer auf diesen Bezug</div>' +
    L('Steuerklasse I', d.lst_stkl_I + ' €') +
    L('Steuerklasse III', d.lst_stkl_III + ' €') +
    L('Steuerklasse V', d.lst_stkl_V + ' €') +
    '<div class="res-head">Ergebnis</div>' +
    L('Pauschalsteuersatz', d.pauschalsteuersatz_prozent + ' %') +
    L('Lohnsteuer', d.lohnsteuer + ' €') +
    L('Solidaritätszuschlag (5,5 %)', d.solidaritaetszuschlag + ' €') +
    L('Kirchensteuer (' + d.kist_satz_prozent + ' %)', d.kirchensteuer + ' €') +
    L('Steuern zusammen', d.steuern_zusammen + ' €', 'total') +
    L('Arbeitgeber-Gesamtaufwand', d.ag_gesamtaufwand + ' €', 'total');
}});
</script>
</body>
</html>
"""


def _land_options():
    opts = ['<option value="">— Default 7,0 % —</option>']
    for land in sorted(KIST_SAETZE):
        anzeige = land.title().replace("Württemberg", "Württemberg")
        satz = format_prozent(KIST_SAETZE[land] * 100)
        sel = ' selected' if land == "bayern" else ""
        opts.append(f'<option value="{land}"{sel}>{anzeige} ({satz} %)</option>')
    return "".join(opts)


def _berechne(qs):
    def dec(name, default="0"):
        val = qs.get(name, [default])[0].strip() or default
        return Decimal(val)

    def integer(name):
        val = qs.get(name, ["0"])[0].strip() or "0"
        return int(val)

    bundesland = qs.get("bundesland", [""])[0].strip()
    kist_satz = kist_satz_fuer_land(bundesland)

    kal = qs.get("kalibrierung", [""])[0].strip()
    kalibrierung_k = Decimal(kal) if kal else None

    r = pauschalierung_40(
        summe_bezuege=dec("summe_bezuege"),
        n_I_IV=integer("n_I_IV"),
        n_II=integer("n_II"),
        n_III=integer("n_III"),
        n_V_VI=integer("n_V_VI"),
        summe_brutto=dec("summe_brutto"),
        kist_satz=kist_satz,
        kalibrierung_k=kalibrierung_k,
    )
    if r is None:
        return {"error": "Keine Arbeitnehmer angegeben (n = 0)."}

    steuern = r["lohnsteuer"] + r["solidaritaetszuschlag"] + r["kirchensteuer"]
    return {
        "anzahl_an": r["anzahl_an"],
        "durchschnitt_arbeitslohn": format_eur(r["durchschnitt_arbeitslohn"]),
        "durchschnitt_bezug_aufger": format_eur(r["durchschnitt_bezug_aufger"]),
        "lst_stkl_I": format_eur(r["lst_stkl_I"]),
        "lst_stkl_III": format_eur(r["lst_stkl_III"]),
        "lst_stkl_V": format_eur(r["lst_stkl_V"]),
        "pauschalsteuersatz_prozent": format_prozent(r["pauschalsteuersatz_prozent"]),
        "lohnsteuer": format_eur(r["lohnsteuer"]),
        "solidaritaetszuschlag": format_eur(r["solidaritaetszuschlag"]),
        "kirchensteuer": format_eur(r["kirchensteuer"]),
        "kist_satz_prozent": format_prozent(kist_satz * 100),
        "steuern_zusammen": format_eur(steuern),
        "ag_gesamtaufwand": format_eur(r["ag_gesamtaufwand"]),
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send(200, PAGE.format(land_options=_land_options()))
            return
        if parsed.path == "/api/calc":
            qs = parse_qs(parsed.query)
            try:
                result = _berechne(qs)
            except (InvalidOperation, ValueError) as exc:
                self._send(400, json.dumps({"error": f"Ungültige Eingabe: {exc}"}),
                           "application/json; charset=utf-8")
                return
            code = 400 if "error" in result else 200
            self._send(code, json.dumps(result, ensure_ascii=False),
                       "application/json; charset=utf-8")
            return
        self._send(404, json.dumps({"error": "not found"}),
                   "application/json; charset=utf-8")

    def log_message(self, *args):  # ruhige Konsole
        pass


def main(argv=None):
    p = argparse.ArgumentParser(prog="pauschalierung40.webapp",
                                description="Web-Frontend für den Pauschalierungsrechner.")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    url = f"http://{args.host}:{args.port}"
    print(f"Pauschalierungsrechner läuft auf {url}  (Strg+C zum Beenden)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")
        server.server_close()


if __name__ == "__main__":
    main()
