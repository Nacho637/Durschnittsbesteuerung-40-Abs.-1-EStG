"""Ermäßigte Kirchensteuer-Hebesätze für die Lohnsteuerpauschalierung.

Grundlage: Gleichlautende Ländererlasse v. 08.08.2016, BStBl I 2016, 773.
Die Kirchensteuer wird auf die pauschale Lohnsteuer erhoben (nicht auf den Bezug).

VERIFIZIERT aus den Referenz-Screenshots:
  - Bayern              7,0 %  (Fall A: 818,00 × 7 %   = 57,26)
  - Baden-Württemberg   4,5 %  (Fall C: 814,00 × 4,5 % = 36,63)

Alle übrigen Länder sind mit 7,0 % als sinnvoller Standard hinterlegt und im README
als "zu verifizieren" markiert.
"""

from decimal import Decimal

DEFAULT_KIST_SATZ = Decimal("0.07")

# Schlüssel kleingeschrieben, ohne Umlaut-Sonderbehandlung beim Lookup (s. u.)
KIST_SAETZE = {
    "baden-württemberg": Decimal("0.045"),  # verifiziert
    "bayern": Decimal("0.07"),              # verifiziert
    "berlin": Decimal("0.07"),
    "brandenburg": Decimal("0.07"),
    "bremen": Decimal("0.07"),
    "hamburg": Decimal("0.07"),
    "hessen": Decimal("0.07"),
    "mecklenburg-vorpommern": Decimal("0.07"),
    "niedersachsen": Decimal("0.07"),
    "nordrhein-westfalen": Decimal("0.07"),
    "rheinland-pfalz": Decimal("0.07"),
    "saarland": Decimal("0.07"),
    "sachsen": Decimal("0.07"),
    "sachsen-anhalt": Decimal("0.07"),
    "schleswig-holstein": Decimal("0.07"),
    "thüringen": Decimal("0.07"),
}


def kist_satz_fuer_land(bundesland):
    """Liefert den ermäßigten KiSt-Satz für ein Bundesland (case-insensitive).

    Unbekanntes/leeres Land -> Default 7,0 %.
    """
    if not bundesland:
        return DEFAULT_KIST_SATZ
    return KIST_SAETZE.get(bundesland.strip().lower(), DEFAULT_KIST_SATZ)
