"""Lohnsteuerpauschalierung sonstiger Bezüge nach § 40 Abs. 1 S. 1 Nr. 1 EStG
i. V. m. R 40.1 Abs. 3 LStR (typischer Anwendungsfall: betriebliche Krankenversicherung).
"""

from .core import pauschalierung_40
from .kist import KIST_SAETZE, kist_satz_fuer_land
from .pap_engine import jahres_lohnsteuer

__all__ = ["pauschalierung_40", "jahres_lohnsteuer", "KIST_SAETZE", "kist_satz_fuer_land"]
