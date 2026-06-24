#!/usr/bin/env bash
# Reproduzierbare Generierung der amtlichen Lohnsteuer-Engine 2026.
#
# Die Datei pauschalierung40/lohnsteuer2026.py wird NICHT von Hand geschrieben,
# sondern mit LstGen aus dem amtlichen BMF-Programmablaufplan (PAP) erzeugt.
set -euo pipefail
cd "$(dirname "$0")/.."

XML="data/Lohnsteuer2026.xml"
OUT="pauschalierung40/lohnsteuer2026.py"
URL="https://raw.githubusercontent.com/MarcelLehmann/Lohnsteuer/master/LohnPapGenerator/src/de/powerproject/lohnpap/xml/Lohnsteuer2026.xml"

echo "==> LstGen installieren (falls nötig)"
pip install --quiet lstgen

echo "==> Amtliches PAP-XML beschaffen"
mkdir -p data
if [ ! -f "$XML" ]; then
    curl -sL "$URL" -o "$XML"
fi

# Plausibilitätsprüfung: muss mit <PAP name="Lohnsteuer2026" beginnen und ~65 KB groß sein.
head -c 32 "$XML" | grep -q 'PAP name="Lohnsteuer2026"' \
    || { echo "FEHLER: $XML hat nicht den erwarteten Header."; exit 1; }
GROESSE=$(wc -c < "$XML")
echo "    OK: $XML ($GROESSE Bytes)"

echo "==> Python-Klasse generieren"
lstgen -x "$XML" -l python --class-name Lohnsteuer2026 --outfile "$OUT"
echo "    OK: $OUT erzeugt"

echo "==> Engine-Selbsttest"
python3 -c "
from pauschalierung40.pap_engine import jahres_lohnsteuer
faelle = [(38580, 4152), (600000, 242498), (1200000, 512498)]
ok = all(jahres_lohnsteuer(b, 1) == e for b, e in faelle)
for b, e in faelle:
    print(f'  {b:>10} EUR -> {jahres_lohnsteuer(b, 1)} (erwartet {e})')
assert ok, 'Engine-Selbsttest FEHLGESCHLAGEN — falsches XML oder falsche Setter!'
print('  Engine-Selbsttest 3/3 exakt.')
"
echo "==> Fertig."
