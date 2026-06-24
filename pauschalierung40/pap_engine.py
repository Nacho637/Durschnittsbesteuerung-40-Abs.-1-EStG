"""Dünner Wrapper um die amtlich generierte Lohnsteuer-Engine (lohnsteuer2026.py).

Die Engine ist aus dem amtlichen BMF-Programmablaufplan (PAP) 2026 mit `lstgen`
generiert. Hier wird nur die für die Pauschalierung benötigte Konstellation gesetzt:
gesetzlich kranken-/pflege-/rentenversichert, keine Frei- und Kinderfreibeträge
(= "Besondere Lohnsteuertabelle", LStH 2026 Anhang 30a). Kinderfreibeträge sind bei
der Pauschalierung ohnehin nicht zu berücksichtigen (BFH VI R 48/03).
"""

from decimal import Decimal

from .lohnsteuer2026 import Lohnsteuer2026


def jahres_lohnsteuer(jahresbrutto, stkl):
    """Jahres-Lohnsteuer in EUR (Decimal) für Jahresbrutto (EUR) und Steuerklasse 1..6.

    Modus: gesetzlich kranken-/pflege-/rentenversichert, keine Freibeträge,
    keine Kinderfreibeträge ("Besondere Lohnsteuertabelle").
    """
    l = Lohnsteuer2026()
    l.setLzz(1)  # 1 = Jahr (Lohnzahlungszeitraum)
    brutto = max(Decimal(0), Decimal(str(jahresbrutto)))
    l.setRe4(int(round(float(brutto) * 100)))  # laufender Arbeitslohn in Cent
    l.setStkl(stkl)
    l.setKrv(0)                 # gesetzlich rentenversichert (allg. RV)
    l.setKvz(Decimal("2.9"))    # kassenindiv. Zusatzbeitragssatz (Durchschnitt 2026)
    l.setPkv(0)                 # gesetzlich kranken-/pflegeversichert
    l.setPvz(0)                 # kein Zuschlag für Kinderlose
    l.setPvs(0)                 # nicht Sachsen
    l.setZkf(Decimal("0"))      # Kinderfreibeträge: 0
    l.setR(0)
    l.setAf(0)
    l.setF(1)
    l.setAjahr(0)
    l.setAlter1(0)
    l.setJfreib(0)
    l.setJhinzu(0)
    l.setLzzfreib(0)
    l.setLzzhinzu(0)
    l.setVbez(0)
    l.setVbezm(0)
    l.setVbezs(0)
    l.setVbs(0)
    l.setVjahr(0)
    l.setSonstb(0)
    l.setSonstent(0)
    l.setSterbe(0)
    l.setMbv(0)
    l.setJre4(0)
    l.setJre4ent(0)
    l.setJvbez(0)
    l.setZmvb(0)
    l.setPkpv(0)
    l.setPkpvagz(0)
    l.setPva(0)
    l.setAlv(0)
    l.MAIN()
    return Decimal(l.getLstlzz()) / 100  # Cent -> EUR
