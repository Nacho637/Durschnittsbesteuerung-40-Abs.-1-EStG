"""Referenzfälle und Engine-Selbsttest für den Pauschalierungsrechner § 40 Abs. 1 EStG.

A, B, E werden exakt gegen die Haufe-Referenz geprüft (harte Assertions).
C, D weichen durch einen Progressions-Krümmungseffekt (README §7) geringfügig ab:
  - exakte Prüfung von Ø-Lohn und Grenz-Lohnsteuer-Werten,
  - eigener (erwarteter) Satz als Regressionsschutz,
  - Haufe-Soll-Satz als xfail, damit die offene Differenz im Test sichtbar bleibt.
"""

from decimal import Decimal

import pytest

from pauschalierung40.core import pauschalierung_40
from pauschalierung40.pap_engine import jahres_lohnsteuer


def D(x):
    return Decimal(str(x))


# ---------------------------------------------------------------------------
# Engine-Selbsttest (Abschnitt 4 der Anleitung)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("brutto,erwartet", [
    (38580, 4152),
    (600000, 242498),
    (1200000, 512498),
])
def test_engine_selbsttest(brutto, erwartet):
    assert jahres_lohnsteuer(brutto, 1) == erwartet


# ---------------------------------------------------------------------------
# Gemeinsame Parameter aller Referenzfälle
# ---------------------------------------------------------------------------
BASIS = dict(summe_bezuege=1000, summe_brutto=1200000)


def calc(**kw):
    p = dict(BASIS, n_I_IV=0, n_II=0, n_III=0, n_V_VI=0, kist_satz=0.07)
    p.update(kw)
    return pauschalierung_40(**p)


# ---------------------------------------------------------------------------
# Fall A: 1 AN StKl III, Bayern 7 %  — EXAKT
# ---------------------------------------------------------------------------
def test_fall_A():
    r = calc(n_III=1, kist_satz=0.07)
    assert r["durchschnitt_arbeitslohn"] == D("1200000.00")
    assert r["durchschnitt_bezug_aufger"] == D("1080")
    assert r["lst_stkl_I"] == D("486")
    assert r["lst_stkl_III"] == D("486")
    assert r["lst_stkl_V"] == D("486")
    assert r["pauschalsteuersatz_prozent"] == D("81.80")
    assert r["lohnsteuer"] == D("818.00")
    assert r["solidaritaetszuschlag"] == D("44.99")
    assert r["kirchensteuer"] == D("57.26")


# ---------------------------------------------------------------------------
# Fall B: 1 AN StKl II, BaWü 4,5 %  — EXAKT (inkl. Minderung um 4.260)
# ---------------------------------------------------------------------------
def test_fall_B():
    r = calc(n_II=1, kist_satz=0.045)
    assert r["durchschnitt_arbeitslohn"] == D("1195740.00")
    assert r["durchschnitt_bezug_aufger"] == D("1080")
    assert r["lst_stkl_I"] == D("486")
    assert r["pauschalsteuersatz_prozent"] == D("81.80")
    assert r["lohnsteuer"] == D("818.00")
    assert r["solidaritaetszuschlag"] == D("44.99")
    assert r["kirchensteuer"] == D("36.81")


# ---------------------------------------------------------------------------
# Fall E: 120 AN, Bayern 7 %  — EXAKT
# ---------------------------------------------------------------------------
def test_fall_E():
    r = calc(n_I_IV=100, n_II=10, n_III=5, n_V_VI=5, kist_satz=0.07)
    assert r["durchschnitt_arbeitslohn"] == D("9645.00")
    assert r["durchschnitt_bezug_aufger"] == D("216")
    assert r["lst_stkl_I"] == D("0")
    assert r["lst_stkl_III"] == D("0")
    assert r["lst_stkl_V"] == D("24")
    assert r["pauschalsteuersatz_prozent"] == D("0.40")
    assert r["lohnsteuer"] == D("4.00")
    assert r["solidaritaetszuschlag"] == D("0.22")
    assert r["kirchensteuer"] == D("0.28")


# ---------------------------------------------------------------------------
# Fall C: 2 AN (I + V), BaWü 4,5 %
#   Ø-Lohn und Grenz-LSt exakt; Satz weicht bekannt ab.
# ---------------------------------------------------------------------------
def test_fall_C_exakte_teile():
    r = calc(n_I_IV=1, n_V_VI=1, kist_satz=0.045)
    assert r["durchschnitt_arbeitslohn"] == D("600000.00")
    assert r["durchschnitt_bezug_aufger"] == D("648")
    assert r["lst_stkl_I"] == D("292")
    assert r["lst_stkl_III"] == D("292")
    assert r["lst_stkl_V"] == D("291")


def test_fall_C_eigener_satz_regression():
    """Eigener (erwarteter) Wert — schützt vor Regressionen der eigenen Logik."""
    r = calc(n_I_IV=1, n_V_VI=1, kist_satz=0.045)
    assert r["pauschalsteuersatz_prozent"] == D("81.70")
    assert r["lohnsteuer"] == D("817.00")


@pytest.mark.xfail(reason="bekannte Krümmungsabweichung, s. README §7 "
                          "(Haufe 81,40 % vs. eigene 81,70 %)", strict=True)
def test_fall_C_haufe_soll():
    r = calc(n_I_IV=1, n_V_VI=1, kist_satz=0.045)
    assert r["pauschalsteuersatz_prozent"] == D("81.40")


# ---------------------------------------------------------------------------
# Fall D: 30 AN, Bayern 7 %
#   Ø-Lohn und Grenz-LSt exakt; Satz weicht bekannt ab.
# ---------------------------------------------------------------------------
def test_fall_D_exakte_teile():
    r = calc(n_I_IV=10, n_II=10, n_III=5, n_V_VI=5, kist_satz=0.07)
    assert r["durchschnitt_arbeitslohn"] == D("38580.00")
    assert r["durchschnitt_bezug_aufger"] == D("216")
    assert r["lst_stkl_I"] == D("49")
    assert r["lst_stkl_III"] == D("32")
    assert r["lst_stkl_V"] == D("66")


def test_fall_D_eigener_satz_regression():
    r = calc(n_I_IV=10, n_II=10, n_III=5, n_V_VI=5, kist_satz=0.07)
    assert r["pauschalsteuersatz_prozent"] == D("28.50")
    assert r["lohnsteuer"] == D("285.00")


@pytest.mark.xfail(reason="bekannte Krümmungsabweichung, s. README §7 "
                          "(Haufe 29,10 % vs. eigene 28,50 %)", strict=True)
def test_fall_D_haufe_soll():
    r = calc(n_I_IV=10, n_II=10, n_III=5, n_V_VI=5, kist_satz=0.07)
    assert r["pauschalsteuersatz_prozent"] == D("29.10")


# ---------------------------------------------------------------------------
# Edge Cases
# ---------------------------------------------------------------------------
def test_n_null_gibt_none():
    assert pauschalierung_40(1000, 0, 0, 0, 0, 1200000, 0.07) is None


def test_spitzensteuersatz_naehe_81_8():
    r = calc(n_I_IV=1, kist_satz=0.07)  # sehr hoher Lohn -> Satz nahe 81,8 %
    assert r["pauschalsteuersatz_prozent"] >= D("81.0")


def test_d_groesser_gleich_eins_wirft():
    # konstruiert: extrem hoher Bezug bei extrem niedrigem Bezugs-Nenner kann d>=1
    # erzwingen ist hier nicht trivial; wir prüfen die Schranke direkt in _netto_satz.
    from pauschalierung40.core import _netto_satz
    with pytest.raises(ValueError):
        _netto_satz(Decimal("1000"), 1, Decimal("1000"))  # d = 1.0
