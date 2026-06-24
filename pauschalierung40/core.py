"""Pauschalierungslogik nach § 40 Abs. 1 S. 1 Nr. 1 EStG i. V. m. R 40.1 Abs. 3 LStR.

Dies ist der fachliche Eigenanteil ("dünner Aufsatz") über der amtlich generierten
Lohnsteuer-Engine. Alle Geldrechnungen mit ``decimal.Decimal``.
"""

import math
from decimal import Decimal

from .pap_engine import jahres_lohnsteuer

# § 24b EStG Grundbetrag Entlastung Alleinerziehende 2026
ENTLASTUNG_ALLEINERZIEHEND_2026 = Decimal("4260")
SOLZ_SATZ = Decimal("0.055")
BEZUG_TEILER = 216  # R 40.1 Abs. 3 S. 7 LStR


def _grenz_lst(durchschnitt, bezug, stkl, kalibrierung_k=None):
    """Grenz-Jahreslohnsteuer (LSt mit Bezug minus LSt ohne Bezug) für eine Steuerklasse.

    Standard (``kalibrierung_k is None``): exakt die Differenz über den vollen,
    aufgerundeten Bezug — so wie für die verifizierten Referenzfälle belegt.

    Kalibrierungsmodus (``kalibrierung_k`` = k): die Grenz-LSt wird auf einem
    feineren Raster geschätzt: LSt-Differenz über ``k × 216`` €, geteilt durch k
    (= durchschnittliche Grenzsteuer je 216-€-Block), skaliert auf die Zahl der
    216-€-Blöcke im aufgerundeten Bezug. Mit ``k = bezug/216`` ist das Ergebnis
    identisch zum Standard. Dies ist eine HEURISTIK zur Glättung des
    Progressions-Krümmungseffekts (siehe README §7) und nicht durch Daten belegt.
    """
    if kalibrierung_k is None:
        return (jahres_lohnsteuer(durchschnitt + bezug, stkl)
                - jahres_lohnsteuer(durchschnitt, stkl))

    k = Decimal(str(kalibrierung_k))
    if k <= 0:
        raise ValueError("kalibrierung_k muss > 0 sein")
    blocks = bezug / Decimal(BEZUG_TEILER)  # Anzahl 216-€-Blöcke im Bezug
    per_block = (jahres_lohnsteuer(durchschnitt + k * BEZUG_TEILER, stkl)
                 - jahres_lohnsteuer(durchschnitt, stkl)) / k
    return per_block * blocks


def _netto_satz(summe_lst, n, bezug):
    """Nettopauschsteuersatz p = d/(1-d), abgerundet (floor) auf 3 Dezimalstellen
    (= 1 Nachkommastelle in Prozent — die verifizierte Haufe-Rundung).

    Gekapselt, damit die Normierung des Nenners (offener Punkt, siehe README §7)
    später leicht austauschbar bleibt.
    """
    d = summe_lst / (n * bezug)
    if d >= 1:
        raise ValueError("Durchschnittssteuersatz >= 100 %, Pauschsatz nicht definiert")
    return Decimal(math.floor(d / (1 - d) * 1000)) / 1000


def pauschalierung_40(summe_bezuege, n_I_IV, n_II, n_III, n_V_VI,
                      summe_brutto, kist_satz, kalibrierung_k=None):
    """Berechnet die Lohnsteuerpauschalierung sonstiger Bezüge nach § 40 Abs. 1 EStG.

    Parameter:
        summe_bezuege : Summe der pauschal zu versteuernden Bezüge (alle AN), €
        n_I_IV        : Anzahl AN Steuerklasse I oder IV
        n_II          : Anzahl AN Steuerklasse II
        n_III         : Anzahl AN Steuerklasse III
        n_V_VI        : Anzahl AN Steuerklasse V oder VI
        summe_brutto  : Summe steuerpflichtiges Jahresbrutto aller AN, €
        kist_satz     : ermäßigter Kirchensteuer-Hebesatz (z. B. 0.07; BaWü 0.045)
        kalibrierung_k: optionaler Glättungsparameter (HEURISTIK, siehe README §7)

    Rückgabe: dict mit allen Ergebnisgrößen, oder ``None`` falls n == 0.
    """
    n = n_I_IV + n_II + n_III + n_V_VI
    if n == 0:
        return None

    summe_brutto = Decimal(str(summe_brutto))
    summe_bezuege = Decimal(str(summe_bezuege))
    kist_satz = Decimal(str(kist_satz))

    # Durchschnittslohn: Summe Brutto um Entlastungsbetrag der StKl-II-AN gemindert
    summe_brutto_gemindert = summe_brutto - ENTLASTUNG_ALLEINERZIEHEND_2026 * n_II
    durchschnitt = summe_brutto_gemindert / n

    # Aufgerundeter Durchschnittsbezug (R 40.1 Abs. 3 S. 7): Vielfaches von 216
    bezug = Decimal(math.ceil((summe_bezuege / n) / BEZUG_TEILER) * BEZUG_TEILER)

    # Grenz-Jahreslohnsteuer je Repräsentant-Steuerklasse (A->1, B->3, C->5; II->2)
    lst_I = _grenz_lst(durchschnitt, bezug, 1, kalibrierung_k)
    lst_II = _grenz_lst(durchschnitt, bezug, 2, kalibrierung_k)
    lst_III = _grenz_lst(durchschnitt, bezug, 3, kalibrierung_k)
    lst_V = _grenz_lst(durchschnitt, bezug, 5, kalibrierung_k)

    summe_lst = n_I_IV * lst_I + n_II * lst_II + n_III * lst_III + n_V_VI * lst_V

    p = _netto_satz(summe_lst, n, bezug)

    # Steuerbeträge auf die TATSÄCHLICHE Beitragssumme (nicht den aufgerundeten Bezug)
    lohnsteuer = (summe_bezuege * p).quantize(Decimal("0.01"))
    solz = (lohnsteuer * SOLZ_SATZ).quantize(Decimal("0.01"))
    kist = (lohnsteuer * kist_satz).quantize(Decimal("0.01"))

    return {
        "anzahl_an": n,
        "durchschnitt_arbeitslohn": durchschnitt.quantize(Decimal("0.01")),
        "durchschnitt_bezug_aufger": bezug,
        "lst_stkl_I": lst_I,
        "lst_stkl_II": lst_II,
        "lst_stkl_III": lst_III,
        "lst_stkl_V": lst_V,
        "pauschalsteuersatz_prozent": (p * 100).quantize(Decimal("0.01")),
        "lohnsteuer": lohnsteuer,
        "solidaritaetszuschlag": solz,
        "kirchensteuer": kist,
        "ag_gesamtaufwand": (summe_bezuege + lohnsteuer + solz + kist).quantize(Decimal("0.01")),
    }
