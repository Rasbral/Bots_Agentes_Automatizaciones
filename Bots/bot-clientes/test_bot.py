"""Prueba el bot sin modelo ni internet: python test_bot.py"""
import csv
import tempfile
from pathlib import Path

from bot_clientes import alertas, atender, buscar_propiedades, guardar


def llamada(nombre, **argumentos):
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": nombre, "arguments": argumentos}}]}


# Búsqueda: ignora tildes y acepta números como texto
assert [p["codigo"] for p in buscar_propiedades("alquiler", "jesus maria", "2")] == ["P-105"]
assert [p["codigo"] for p in buscar_propiedades(distrito="Surco")] == ["P-109"]

# Ciclo del agente: herramienta inexistente, argumento inválido, argumento desconocido y búsqueda correcta
guion = [llamada("borrar_todo"), llamada("buscar_propiedades", dormitorios="dos"),
         llamada("buscar_propiedades", piso=3), llamada("buscar_propiedades", distrito="San Isidro", precio_max=3500),
         {"role": "assistant", "content": "Tenemos P-101 a S/ 3,400.00."}]
vistos = []


def modelo_falso(mensajes, tools):
    vistos.append(mensajes[-1]["content"])
    return guion[len(vistos) - 1]


respuesta, filtros, encontradas = atender("hola", modelo_falso)
assert all("error" in v for v in vistos[1:4]) and "P-101" in vistos[4]
assert filtros == {"distrito": "San Isidro", "precio_max": 3500}
assert alertas(respuesta, filtros, encontradas) == []
assert alertas("P-101 a S/ 3 400 con 2 dormitorios", filtros, encontradas) == []  # miles separados con espacio
assert alertas("P-101 a S/ 3400 100 m2", filtros, encontradas) == []
assert len(alertas("P-999 a S/ 1.", filtros, encontradas)) == 2
assert "asesor" in atender("hola", lambda m, tools: llamada("borrar_todo"))[0]  # límite de pasos

# Si inventa datos se le pide corregir una vez; si insiste, la alerta llega a la persona
inventa = {"role": "assistant", "content": "Le ofrezco P-999"}
guion, vistos = [inventa, llamada("buscar_propiedades", distrito="Surco"), {"role": "assistant", "content": "Tenemos P-109"}], []
assert atender("hola", modelo_falso)[0] == "Tenemos P-109" and "P-999" in vistos[1]
guion, vistos = [inventa, inventa], []
assert alertas(*atender("hola", modelo_falso)) == ["Código que no salió en la búsqueda: P-999"]

# CSV: una sola cabecera y fórmulas neutralizadas
with tempfile.TemporaryDirectory() as carpeta:
    archivo = Path(carpeta) / "contactos.csv"
    for _ in range(2):
        guardar("=1+1", filtros, encontradas, respuesta, "aprobada", archivo)
    filas = list(csv.DictReader(open(archivo, encoding="utf-8")))
    assert len(filas) == 2 and filas[0]["mensaje"] == "'=1+1" and filas[0]["propiedades"] == "P-101"
print("OK")
