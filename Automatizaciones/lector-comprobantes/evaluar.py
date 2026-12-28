"""Compara la extracción del modelo real con los datos correctos: python evaluar.py"""
import time
from decimal import Decimal
from pathlib import Path

from ia import MODELO, ejecutar
from lector import procesar

# numero, fecha, ruc_emisor, moneda, subtotal, igv, total y el motivo de revisión esperado
ESPERADO = [
    ("F001-00000231", "2026-12-03", "20000000001", "PEN", "1200", "216", "1416", ""),
    ("B002-4510", "2026-12-10", "20000000028", "PEN", "100", "18", "118", ""),
    ("F003-88", "2026-12-15", "20000000036", "PEN", "400", "72", "492", "subtotal + IGV no coincide con el total"),
    ("F001-00000231", "2026-12-03", "20000000001", "PEN", "1200", "216", "1416", "duplicado de 01_factura_limpieza.txt"),
    ("E001-77", "2026-12-20", "20000000002", "USD", "100", "18", "118", "RUC no válido"),
    ("F010-5", "2026-12-22", "20000000028", "PEN", "2000", "360", "2360", ""),
    ("B001-00000912", "2026-11-05", "20000000001", "PEN", "60", "0", "60", "IGV distinto de 18%"),
]
CAMPOS = ("numero", "fecha", "ruc_emisor", "moneda", "subtotal", "igv", "total", "motivos")


def igual(campo, a, b):
    return Decimal(a or 0) == Decimal(b) if campo in ("subtotal", "igv", "total") else a.replace(" ", "") == b.replace(" ", "")


def principal():
    inicio, aciertos = time.time(), 0
    filas = procesar(Path(__file__).parent / "ejemplos")
    for fila, correcto in zip(filas, ESPERADO):
        errores = [f"{c}: {fila[c]!r} en vez de {v!r}" for c, v in zip(CAMPOS, correcto) if not igual(c, fila[c], v)]
        aciertos += len(CAMPOS) - len(errores)
        print(f"{'FALLA' if errores else 'OK   '} {fila['archivo']} {errores or ''}")
    # La guía de remisión no es un comprobante: solo importa que quede marcada
    aciertos += filas[-1]["estado"] == "revisar"
    print(f"{filas[-1]['archivo']}: {filas[-1]['estado']} ({filas[-1]['motivos']})")
    print(f"{MODELO}: {aciertos}/{len(ESPERADO) * len(CAMPOS) + 1} datos correctos en {time.time() - inicio:.0f} s")


if __name__ == "__main__":
    ejecutar(principal)
