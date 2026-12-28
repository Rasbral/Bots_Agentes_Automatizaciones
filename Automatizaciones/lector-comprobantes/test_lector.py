"""Prueba el lector sin modelo ni internet: python test_lector.py"""
import json
import tempfile
from datetime import date
from pathlib import Path

from lector import celda, convertir_fecha, procesar, revisar, ruc_valido

assert ruc_valido("20000000001") and ruc_valido("20000000010")
assert not ruc_valido("20000000002") and not ruc_valido("30000000001") and not ruc_valido("")

for texto in ("10-12-2026", "10/12/26", "2026-12-10", "10 de Diciembre de 2026", "10 de diciembre del 2026"):
    assert convertir_fecha(texto) == date(2026, 12, 10), texto

TEXTO = "RUC 20000000001 F001-9 del 01/12/2026: 1,000.00 + 180.00 = 1,180.00"
BUENO = {"tipo": "factura", "numero": "F001-9", "fecha": "01/12/2026", "ruc_emisor": "20000000001", "emisor": "X",
         "moneda": "PEN", "subtotal": "1000.00", "igv": "180.00", "total": "1180.00"}
HOY = date(2026, 12, 28)
assert revisar(BUENO, TEXTO, HOY) == []
for cambio, motivo in (({"total": "1190.00"}, "no coincide"), ({"total": "1190.00"}, "total no aparece"),
                       ({"igv": "100.00", "subtotal": "1080.00"}, "18%"), ({"fecha": "01/01/2027"}, "futura"),
                       ({"fecha": "ayer"}, "fecha no válida"), ({"fecha": "31/02/2026"}, "fecha no válida"),
                       ({"fecha": "02/12/2026"}, "fecha no aparece"), ({"ruc_emisor": ""}, "RUC"), ({"igv": ""}, "falta un monto"),
                       ({"numero": "F001-8"}, "numero no aparece"), ({"tipo": "otro"}, "no parece")):
    assert motivo in "; ".join(revisar({**BUENO, **cambio}, TEXTO, HOY)), motivo

with tempfile.TemporaryDirectory() as carpeta:
    for nombre, texto in (("a.txt", TEXTO), ("b.txt", TEXTO), ("c.txt", " "), ("d.pdf", "dañado"), ("e.jpg", "")):
        (Path(carpeta) / nombre).write_text(texto, encoding="utf-8")
    filas = procesar(carpeta, lambda mensajes, format: {"content": json.dumps(BUENO)})
    assert [f["estado"] for f in filas] == ["listo", "revisar", "revisar", "revisar"]
    assert filas[0]["fecha"] == "2026-12-01"
    assert filas[1]["motivos"] == "duplicado de a.txt" and "escaneado" in filas[2]["motivos"]
assert celda("=1+1") == "'=1+1"
print("OK")
