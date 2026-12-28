"""Prueba el generador sin modelo ni internet: python test_generador.py"""
import json

from generador_sop import generar


def modelo_json(**datos):
    return lambda mensajes, format: {"content": json.dumps(datos)}


# SOP: siempre sale marcado como borrador
sop = generar("notas", modelo_json(titulo="T", objetivo="O", herramientas=[], controles=["C"], dudas=["¿D?"],
                                   pasos=[{"accion": "Hacer", "responsable": "Ana"}]))
assert "BORRADOR" in sop and "1. Hacer (**Ana**)" in sop and "- ¿D?" in sop
print("OK")
