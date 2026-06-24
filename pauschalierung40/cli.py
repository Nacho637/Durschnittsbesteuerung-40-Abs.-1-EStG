"""Kommandozeilen-Interface für den Pauschalierungsrechner § 40 Abs. 1 EStG."""

import argparse
import json
from decimal import Decimal

from .core import pauschalierung_40
from .kist import kist_satz_fuer_land


def format_eur(betrag):
    """Formatiert einen Decimal-Betrag im deutschen Format: 1.234.567,89"""
    betrag = Decimal(betrag).quantize(Decimal("0.01"))
    vorzeichen = "-" if betrag < 0 else ""
    ganz, _, nach = abs(betrag).__str__().partition(".")
    nach = (nach + "00")[:2]
    # Tausenderpunkte einfügen
    stellen = []
    while len(ganz) > 3:
        stellen.insert(0, ganz[-3:])
        ganz = ganz[:-3]
    stellen.insert(0, ganz)
    return f"{vorzeichen}{'.'.join(stellen)},{nach}"


def format_prozent(p):
    """Formatiert einen Prozentwert (Decimal) deutsch: 28,50"""
    p = Decimal(p).quantize(Decimal("0.01"))
    ganz, _, nach = str(p).partition(".")
    nach = (nach + "00")[:2]
    return f"{ganz},{nach}"


def _decimal_default(o):
    if isinstance(o, Decimal):
        return str(o)
    raise TypeError(f"Nicht serialisierbar: {type(o)}")


def render_text(r, kist_satz):
    """Erzeugt den lesbaren deutschen Ausgabeblock."""
    def lz(label, wert, einheit="EUR"):
        return f"{label:<44}{format_eur(wert):>14} {einheit}"

    kist_proz = format_prozent(kist_satz * 100)
    lst = r["lohnsteuer"]
    satz = format_prozent(r["pauschalsteuersatz_prozent"])
    lines = [
        lz("Durchschnittlicher Arbeitslohn:", r["durchschnitt_arbeitslohn"]),
        lz("Durchschnittlicher pausch. Bezug (/216):", r["durchschnitt_bezug_aufger"]),
        "Jahreslohnsteuer auf diesen Bezug:",
        lz("  Steuerklasse I:", r["lst_stkl_I"]),
        lz("  Steuerklasse III:", r["lst_stkl_III"]),
        lz("  Steuerklasse V:", r["lst_stkl_V"]),
        f"{'Pauschalsteuersatz:':<44}{satz:>14} %",
        lz(f"Lohnsteuer (Bezug × {satz} %):", lst),
        lz("Solidaritätszuschlag (5,5 %):", r["solidaritaetszuschlag"]),
        lz(f"Kirchensteuer ({kist_proz} %):", r["kirchensteuer"]),
        "─" * 61,
        lz("Steuern zusammen:",
           r["lohnsteuer"] + r["solidaritaetszuschlag"] + r["kirchensteuer"]),
        lz("Arbeitgeber-Gesamtaufwand:", r["ag_gesamtaufwand"]),
    ]
    return "\n".join(lines)


def build_parser():
    p = argparse.ArgumentParser(
        prog="pauschalierung40",
        description="Lohnsteuerpauschalierung sonstiger Bezüge nach § 40 Abs. 1 EStG "
                    "i. V. m. R 40.1 Abs. 3 LStR (z. B. betriebliche Krankenversicherung).",
    )
    p.add_argument("--summe-bezuege", type=Decimal, required=True,
                   help="Summe der pauschal zu versteuernden Bezüge (alle AN), EUR")
    p.add_argument("--n-i-iv", type=int, default=0, help="Anzahl AN Steuerklasse I oder IV")
    p.add_argument("--n-ii", type=int, default=0, help="Anzahl AN Steuerklasse II")
    p.add_argument("--n-iii", type=int, default=0, help="Anzahl AN Steuerklasse III")
    p.add_argument("--n-v-vi", type=int, default=0, help="Anzahl AN Steuerklasse V oder VI")
    p.add_argument("--summe-brutto", type=Decimal, required=True,
                   help="Summe steuerpflichtiges Jahresbrutto aller AN, EUR")
    p.add_argument("--bundesland", default=None,
                   help="Bundesland für den KiSt-Satz (Bayern->7%%, Baden-Württemberg->4,5%%, Default 7%%)")
    p.add_argument("--kist-satz", type=Decimal, default=None,
                   help="KiSt-Satz direkt als Dezimalzahl (z. B. 0.045); hat Vorrang vor --bundesland")
    p.add_argument("--kalibrierung", type=Decimal, default=None,
                   help="Optionaler Glättungsparameter k (HEURISTIK, siehe README §7)")
    p.add_argument("--json", action="store_true", help="Ausgabe als JSON (Decimals als String)")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.kist_satz is not None:
        kist_satz = args.kist_satz
    else:
        kist_satz = kist_satz_fuer_land(args.bundesland)

    r = pauschalierung_40(
        summe_bezuege=args.summe_bezuege,
        n_I_IV=args.n_i_iv,
        n_II=args.n_ii,
        n_III=args.n_iii,
        n_V_VI=args.n_v_vi,
        summe_brutto=args.summe_brutto,
        kist_satz=kist_satz,
        kalibrierung_k=args.kalibrierung,
    )

    if r is None:
        print("Keine Arbeitnehmer angegeben (n = 0) — keine Berechnung möglich.")
        return 1

    if args.json:
        out = dict(r)
        out["kist_satz"] = kist_satz
        print(json.dumps(out, default=_decimal_default, ensure_ascii=False, indent=2))
    else:
        print(render_text(r, kist_satz))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
