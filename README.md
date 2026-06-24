# Pauschalierungsrechner § 40 Abs. 1 EStG (betriebliche Krankenversicherung)

Berechnet die **Lohnsteuerpauschalierung sonstiger Bezüge** (typischer Anwendungsfall:
betriebliche Krankenversicherung, bKV) nach **§ 40 Abs. 1 S. 1 Nr. 1 EStG** i. V. m.
**R 40.1 Abs. 3 LStR**. Der Rechner bildet das Verhalten des Haufe-Pauschalierungsrechners
nach (Veranlagungszeitraum **2026**).

Verfügbar als **Bibliothek**, **Kommandozeilen-Tool** und **Web-Frontend**.

---

## Rechtsgrundlage (kurz)

- Pauschaliert wird ein sonstiger Bezug in einer größeren Zahl von Fällen; der Arbeitgeber
  schuldet die Pauschsteuer (§ 40 Abs. 3 EStG).
- Maßgeblich ist die **Grenzbelastung** (Jahres-LSt mit Bezug minus ohne Bezug), nicht die
  Durchschnittsbelastung (BFH BStBl II 1983, 91).
- Der variable Pauschsteuersatz ist ein **Nettosteuersatz** (§ 40 Abs. 1 S. 2 EStG):
  `p = d / (1 − d)`, da die vom AG übernommene Steuer selbst Arbeitslohn ist.
- Verfahren nach R 40.1 Abs. 3 LStR: drei Steuerklassen-Gruppen (A = I/II/IV, B = III,
  C = V/VI); StKl II wird wegen des Entlastungsbetrags für Alleinerziehende (§ 24b EStG)
  separat geführt. Der durchschnittliche Bezug wird auf den nächsten durch **216** teilbaren
  Euro-Betrag aufgerundet (R 40.1 Abs. 3 S. 7).
- Lohnsteuer nach der „Besonderen Lohnsteuertabelle" (gesetzlich versichert, kein
  Kinderlosen-Zuschlag), LStH 2026 Anhang 30a.

> ⚠️ **Kein Ersatz für Steuerberatung.** Schätz- und Plausibilisierungsinstrument. Der
> rechtsverbindliche Pauschsteuersatz ergibt sich aus dem Pauschalierungsbescheid des
> Betriebsstättenfinanzamts.

---

## Installation & Setup

Voraussetzung: Python ≥ 3.10.

```bash
git clone <repo>
cd Durschnittsbesteuerung-40-Abs.-1-EStG
```

Die Lohnsteuer-Engine (`pauschalierung40/lohnsteuer2026.py`) und das PAP-XML
(`data/Lohnsteuer2026.xml`) sind bereits eingecheckt. Zur Laufzeit gibt es **keine
externen Abhängigkeiten**.

### Engine neu generieren (optional, reproduzierbar)

Die Engine wird **nicht von Hand geschrieben**, sondern mit [LstGen](https://pypi.org/project/lstgen/)
aus dem amtlichen BMF-Programmablaufplan (PAP) generiert. Das gesamte Vorgehen steckt in:

```bash
bash scripts/generate_engine.sh
```

Das Skript installiert `lstgen`, lädt das PAP-XML, prüft Header/Größe, generiert
`lohnsteuer2026.py` und führt den Engine-Selbsttest aus. Einzelschritte:

```bash
pip install lstgen
curl -sL "https://raw.githubusercontent.com/MarcelLehmann/Lohnsteuer/master/LohnPapGenerator/src/de/powerproject/lohnpap/xml/Lohnsteuer2026.xml" -o data/Lohnsteuer2026.xml
lstgen -x data/Lohnsteuer2026.xml -l python --class-name Lohnsteuer2026 \
       --outfile pauschalierung40/lohnsteuer2026.py
```

**Quelle und Stand des PAP-XML:** BMF, Lohnsteuer 2026, „2025-10-23 12:40, ITZBund Berlin"
(65.585 Bytes). Primärquelle BMF (`bmf-steuerrechner.de`); die eingecheckte Kopie stammt
aus dem GitHub-Repo `MarcelLehmann/Lohnsteuer`. Die Lohnsteuer-Engine ist damit **amtlich
generiert und nicht handgeschrieben** — der § 32a-Tarif und die Vorsorgepauschale werden
nicht von Hand codiert.

---

## Nutzung

### 1. Web-Frontend (Eingabeformular + Ergebnisanzeige)

```bash
python -m pauschalierung40.webapp           # http://127.0.0.1:8000
python -m pauschalierung40.webapp --port 9000
```

Im Browser öffnen, Parameter eingeben (Bezüge, AN-Zahlen je Steuerklassen-Gruppe,
Jahresbrutto, Bundesland) und „Berechnen" klicken. Das Frontend nutzt nur die
Python-Standardbibliothek (kein Framework) und dieselbe Logik wie CLI/Bibliothek.

### 2. Kommandozeile

```bash
python -m pauschalierung40 \
    --summe-bezuege 1000 --n-i-iv 10 --n-ii 10 --n-iii 5 --n-v-vi 5 \
    --summe-brutto 1200000 --bundesland Bayern
```

```
Durchschnittlicher Arbeitslohn:                  38.580,00 EUR
Durchschnittlicher pausch. Bezug (/216):            216,00 EUR
Jahreslohnsteuer auf diesen Bezug:
  Steuerklasse I:                                    49,00 EUR
  Steuerklasse III:                                  32,00 EUR
  Steuerklasse V:                                    66,00 EUR
Pauschalsteuersatz:                                  28,50 %
Lohnsteuer (Bezug × 28,50 %):                       285,00 EUR
Solidaritätszuschlag (5,5 %):                        15,68 EUR
Kirchensteuer (7,00 %):                              19,95 EUR
─────────────────────────────────────────────────────────────
Steuern zusammen:                                   320,63 EUR
Arbeitgeber-Gesamtaufwand:                        1.320,63 EUR
```

- `--bundesland` mappt auf den KiSt-Satz; `--kist-satz 0.045` setzt ihn direkt (Vorrang).
- `--json` gibt maschinenlesbares JSON aus (Decimals als String).
- `--kalibrierung k` aktiviert die experimentelle Glättungs-Heuristik (siehe §7 unten).

### 3. Als Bibliothek

```python
from pauschalierung40 import pauschalierung_40

r = pauschalierung_40(
    summe_bezuege=1000, n_I_IV=10, n_II=10, n_III=5, n_V_VI=5,
    summe_brutto=1200000, kist_satz=0.07,
)
print(r["pauschalsteuersatz_prozent"], r["lohnsteuer"])
```

---

## Referenzfälle

Alle Fälle: Jahr 2026, `summe_bezuege = 1000`, `summe_brutto = 1.200.000`. Quelle:
Screenshots des Haufe-Rechners.

| Fall | I/IV | II | III | V/VI | KiSt | Ø-Lohn | Ø-Bezug | LSt I/III/V | Satz | LSt | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0 | 0 | 1 | 0 | Bayern 7 % | 1.200.000 | 1.080 | 486/486/486 | 81,80 % | 818,00 | **exakt** |
| B | 0 | 1 | 0 | 0 | BaWü 4,5 % | 1.195.740 | 1.080 | 486/486/486 | 81,80 % | 818,00 | **exakt** |
| C | 1 | 0 | 0 | 1 | BaWü 4,5 % | 600.000 | 648 | 292/292/291 | 81,40 %\* | 814,00\* | LSt exakt; Satz weicht ab |
| D | 10 | 10 | 5 | 5 | Bayern 7 % | 38.580 | 216 | 49/32/66 | 29,10 %\* | 291,00\* | Ø-Lohn & LSt exakt; Satz weicht ab |
| E | 100 | 10 | 5 | 5 | Bayern 7 % | 9.645 | 216 | 0/0/24 | 0,40 % | 4,00 | **exakt** |

\* Haufe-Soll-Werte. Dieser Rechner liefert: Fall C ≈ **81,70 %** / 817,00 €,
Fall D ≈ **28,50 %** / 285,00 € (siehe „Genauigkeit und Grenzen").

Tests ausführen:

```bash
python -m pytest -v
# 13 passed, 2 xfailed  (xfail = bekannte Krümmungsabweichung Fall C/D)
```

---

## Genauigkeit und Grenzen (§7)

**Exakt rekonstruiert** (gegen 5 Screenshots verifiziert):

1. **Lohnsteuer-Engine** = amtlicher BMF-PAP 2026. Engine-Selbsttest exakt
   (38.580 → 4.152, 600.000 → 242.498, 1.200.000 → 512.498); Grenz-LSt Fall A/B = 486,
   Fall C = 292/292/291 — alle aufs Komma.
2. **Durchschnittslohn** inkl. Minderung um den Entlastungsbetrag Alleinerziehende
   (4.260 € × n_StKl-II) — reproduziert alle fünf angezeigten Löhne exakt.
3. **Aufrundung** des Durchschnittsbezugs auf ein Vielfaches von 216.
4. **Nettosatz-Rundung**: floor auf 3 Dezimalstellen (= 1 NK in Prozent), belegt durch
   Fall A (81,80) und Fall E (0,40).
5. **SolZ** 5,5 % und **Kirchensteuer** (länderspezifisch) — exakt.

**Offener Punkt:** Bei **mehreren Arbeitnehmern** liegt der berechnete Satz systematisch
ca. 0,3 % (mittlerer Lohn) bis 0,6 % (sehr niedriger Lohn) **über** dem Haufe-Wert. Bei
genau einem AN bzw. wenn eine Steuerklasse dominiert, stimmt der Satz exakt. Ursache ist
ein **Krümmungseffekt** des progressiven Tarifs über das 216-€-Intervall: Haufe normiert
den Durchschnittsbezug im Nenner offenbar um einen kleinen, lohnabhängigen Faktor anders
(zurückgerechnet: n=1 → exakt n×Bezug; 2 AN → n×649,6 statt n×648; 30 AN → Faktor ~1,0064;
der Faktor wächst mit sinkendem Durchschnittslohn).

Diese Normierung ließ sich aus nur 5 Datenpunkten **nicht eindeutig bestimmen**; der
Haufe-Quellcode ist kompiliertes GWT-JavaScript (`HI5071678.nocache.js`) und nicht lesbar.
Für die Praxis ist der Fehler gering (typisch 20–30 AN, 35–50 k Brutto, 300–600 € Bezug →
Zehntelprozentbereich). Der **rechtsverbindliche Satz** kommt ohnehin aus dem
Pauschalierungsbescheid des Betriebsstättenfinanzamts.

**Architektur dazu:** Die Satzbildung ist hinter `_netto_satz(...)` gekapselt und die
Grenz-LSt hinter `_grenz_lst(..., kalibrierung_k=None)`, sodass die Normierung später leicht
austauschbar ist. Optional aktivierbar ist ein **Kalibrierungsmodus** (`--kalibrierung k`),
der die Grenz-LSt auf einem feineren Raster schätzt (LSt-Differenz über `k × 216` €, geteilt
durch k) — eine **Heuristik** zur Glättung der Krümmung. Mit `k = bezug/216` ist das Ergebnis
identisch zum Standard. **Es wird keine Korrekturformel erfunden, die nicht durch Daten
belegt ist** — die Abweichung wird transparent ausgewiesen. Liegen weitere Screenshots mit
niedrigen/mittleren Löhnen vor, lässt sich der Faktor damit kalibrieren.

---

## Kirchensteuer-Hebesätze

Ermäßigte Pauschsätze nach den gleichlautenden Ländererlassen v. 08.08.2016
(BStBl I 2016, 773), erhoben auf die pauschale Lohnsteuer:

- **Bayern: 7,0 %** — verifiziert (Fall A: 818,00 × 7 % = 57,26).
- **Baden-Württemberg: 4,5 %** — verifiziert (Fall C: 814,00 × 4,5 % = 36,63).
- **Übrige Länder: 7,0 % als Default — zu verifizieren** (nicht aus den Daten belegt).

`--kist-satz` erlaubt jederzeit die direkte Vorgabe des korrekten Satzes.

---

## Projektstruktur

```
pauschalierung40/
├── lohnsteuer2026.py   # GENERIERT aus PAP-XML (nicht von Hand schreiben!)
├── pap_engine.py       # dünner Wrapper: Jahres-Lohnsteuer in EUR
├── core.py             # Pauschalierungslogik (§ 40 Abs. 1 EStG)
├── kist.py             # Bundesland -> KiSt-Satz
├── cli.py              # Kommandozeilen-Interface
└── webapp.py           # Web-Frontend (stdlib http.server)
data/Lohnsteuer2026.xml # amtliches PAP-XML (Beleg/Quelle)
scripts/generate_engine.sh
tests/test_referenzfaelle.py
```
