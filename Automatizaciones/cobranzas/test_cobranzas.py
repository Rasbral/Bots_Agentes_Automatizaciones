"""Prueba los cálculos: python test_cobranzas.py"""
import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from cobranzas import analizar, reporte

HOY = date(2026, 12, 28)
with open(Path(__file__).parent / "cuentas.csv", encoding="utf-8") as f:
    cuentas = analizar(csv.DictReader(f), HOY)
# No incluye la cuenta pagada ni la que vence dentro de más de 7 días
assert [(c["doc"], c["dias"]) for c in cuentas] == [("F001-062", 89), ("F001-080", 43), ("F001-095", 10), ("F001-101", -3)]
assert cuentas[2]["saldo"] == Decimal("2500.00")  # descuenta el pago parcial
texto = reporte(cuentas, HOY)
assert "| Más de 60 días | US$ 900.00 |" in texto and "| 1 a 30 días | S/ 2,500.00 |" in texto


def tramo(vencimiento):
    fila = {"cliente": "X", "documento": "D", "vencimiento": vencimiento, "moneda": "PEN", "monto": "1", "pagado": ""}
    return [c["tramo"] for c in analizar([fila], HOY)]


# Límites entre tramos: 0, 1, 30, 31, 60 y 61 días de atraso
assert tramo("2026-12-28") == ["Vence en 7 días o menos"] and tramo("2026-12-27") == ["1 a 30 días"]
assert tramo("2026-11-28") == ["1 a 30 días"] and tramo("2026-11-27") == ["31 a 60 días"]
assert tramo("2026-10-29") == ["31 a 60 días"] and tramo("2026-10-28") == ["Más de 60 días"]

try:
    analizar([{"cliente": "X", "documento": "D", "vencimiento": "2026-12-01", "moneda": "PEN", "monto": "1,5O0", "pagado": ""}], HOY)
except SystemExit as e:
    assert "Línea 2" in str(e)
else:
    raise AssertionError("aceptó un monto inválido")
print("OK")
