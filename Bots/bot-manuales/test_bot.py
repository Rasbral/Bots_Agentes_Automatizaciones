"""Prueba el bot sin modelo ni internet: python test_bot.py"""
import json

from bot_manuales import NO_SE, buscar, responder


# Manuales: cita la fuente, admite que no sabe y no llama al modelo si no hay material
def modelo_json(**datos):
    return lambda mensajes, format: {"content": json.dumps(datos)}


fuente = "alquileres.md > Garantía y adelanto"
assert next(iter(buscar("¿Cuántos meses de garantía se piden?"))) == fuente
assert fuente in responder("¿garantía?", modelo_json(fuente=fuente, respuesta="Dos meses"))
assert responder("¿garantía?", modelo_json(fuente="ninguna", respuesta="inventado")) == NO_SE
assert responder("xyz", None) == NO_SE
print("OK")
