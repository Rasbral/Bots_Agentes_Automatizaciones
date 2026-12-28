#!/usr/bin/env python3
"""Responde preguntas del equipo usando solo los manuales internos y cita la fuente.
Uso: python bot_manuales.py "¿Cuánto se pide de garantía en un alquiler?" """
import json
import re
import sys
from pathlib import Path

from ia import ejecutar, normalizar, preguntar_ollama

MANUALES = Path(__file__).parent / "manuales"
NO_SE = "No está en los manuales. Consulta con una persona del equipo."
VACIAS = set("como para cual cuando donde quien que cuanto cuanta cuantos cuantas debe hacer hago tiene tengo "
             "esta este una unos los las del con por hay son sus".split())


def palabras(texto):
    # shortcut: compara las 5 primeras letras (visita = visitas), pasar a embeddings si hay sinónimos o muchos manuales
    return {p[:5] for p in re.findall(r"\w+", normalizar(texto)) if len(p) > 2 and p not in VACIAS}


def buscar(pregunta, cantidad=3):
    """Devuelve {fuente: texto} con las secciones que más palabras comparten con la pregunta."""
    secciones = {}
    for archivo in sorted(MANUALES.glob("*.md")):
        for seccion in re.split(r"^## ", archivo.read_text(encoding="utf-8"), flags=re.M)[1:]:
            titulo = seccion.split("\n", 1)[0].strip()
            secciones[f"{archivo.name} > {titulo}"] = seccion
    puntos = {fuente: len(palabras(pregunta) & palabras(fuente + " " + texto)) for fuente, texto in secciones.items()}
    mejores = sorted((f for f in puntos if puntos[f]), key=puntos.get, reverse=True)[:cantidad]
    return {f: secciones[f] for f in mejores}


def responder(pregunta, preguntar=preguntar_ollama):
    secciones = buscar(pregunta)
    if not secciones:
        return NO_SE  # sin material no se llama al modelo: así no puede inventar
    esquema = {"type": "object", "required": ["fuente", "respuesta"], "properties": {
        "fuente": {"type": "string", "enum": [*secciones, "ninguna"]}, "respuesta": {"type": "string"}}}
    contexto = "\n\n".join(f"[{f}]\n{t}" for f, t in secciones.items())
    salida = json.loads(preguntar([
        {"role": "system", "content": "Respondes preguntas del equipo de una inmobiliaria usando SOLO las secciones "
         "entregadas. Si no contienen el dato pedido, usa la fuente 'ninguna'. No completes con conocimiento general. "
         "Responde en español, en una o dos frases y en formato JSON."},
        {"role": "user", "content": f"Secciones:\n{contexto}\n\nPregunta: {pregunta}"}], format=esquema)["content"])
    if salida["fuente"] not in secciones:
        return NO_SE
    return f"{salida['respuesta']}\n(Fuente: {salida['fuente']})"


def principal():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(responder(sys.argv[1]))


if __name__ == "__main__":
    ejecutar(principal)
