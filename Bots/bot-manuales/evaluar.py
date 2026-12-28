"""Mide el bot con el modelo real: python evaluar.py"""
import time

from bot_manuales import NO_SE, responder
from ia import MODELO, ejecutar, normalizar

# pregunta -> texto que debe aparecer en la respuesta
MANUALES = {
    "¿Cuántos meses de garantía se piden en un alquiler?": "dos",
    "¿Qué presenta un inquilino independiente?": "honorarios",
    "¿Con cuánta anticipación se confirma una visita?": "24",
    "¿Qué pasa si el cliente cancela dos veces?": "jefa comercial",
    "¿Cuál es la comisión del asesor por un alquiler?": NO_SE,
    "¿Se aceptan mascotas en las visitas?": NO_SE,
}


def principal():
    print(f"Modelo: {MODELO}")
    aciertos, inicio = 0, time.time()
    for pregunta, esperado in MANUALES.items():
        respuesta = responder(pregunta)
        bien = normalizar(esperado) in normalizar(respuesta)
        aciertos += bien
        print(f"{'OK   ' if bien else 'FALLA'} {pregunta}\n      {' '.join(respuesta.split())}")
    print(f"Aciertos: {aciertos}/{len(MANUALES)} en {time.time() - inicio:.0f} s")


if __name__ == "__main__":
    ejecutar(principal)
