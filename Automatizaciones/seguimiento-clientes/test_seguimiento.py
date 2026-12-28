"""Prueba el seguimiento sin modelo ni internet: python test_seguimiento.py"""
import csv
from datetime import date
from pathlib import Path

from seguimiento import pagina, pendientes, redactar, tarjeta

HOY = date(2026, 12, 28)
with open(Path(__file__).parent / "clientes.csv", encoding="utf-8") as f:
    lista = pendientes(csv.DictReader(f), HOY)
# Quedan fuera quien pidió no ser contactado, el contrato cerrado y quien aún está en plazo
assert [(c["nombre"].split()[0], c["atraso"]) for c in lista] == [("Carla", 8), ("Fabio", 7), ("Bruno", 3), ("Ana", 1)]


def modelo(texto):
    return lambda mensajes: {"content": texto}


ana, fabio = lista[3], lista[1]
assert redactar(ana, modelo("Hola Ana, ¿sigues buscando 2 dormitorios?"))[1] == []
assert len(redactar(ana, modelo("Hola, tenemos 15% de descuento"))[1]) == 3

salida = tarjeta(ana, "Hola Ana, ¿vienes? <b>&", ["cuidado"])
assert "wa.me/51000000001?text=Hola%20Ana" in salida and "&lt;b&gt;&amp;" in salida and "<li>cuidado</li>" in salida
assert "wa.me" not in tarjeta(fabio, "Hola", [])
assert "1 pendiente" in pagina([salida], HOY)
print("OK")
