#!/usr/bin/env python3
"""Convierte notas o la transcripción de una tarea en un manual (SOP) en borrador.
Uso: python generador_sop.py notas_publicar_inmueble.txt > borrador.md"""
import json
import sys
from pathlib import Path

from ia import ejecutar, preguntar_ollama

TEXTO, LISTA = {"type": "string"}, {"type": "array", "items": {"type": "string"}}
CAMPOS = {"titulo": TEXTO, "objetivo": TEXTO, "herramientas": LISTA,
          "pasos": {"type": "array", "minItems": 1, "items": {
              "type": "object", "required": ["accion", "responsable"],
              "properties": {"accion": TEXTO, "responsable": TEXTO}}},
          "controles": LISTA, "dudas": LISTA}
ESQUEMA = {"type": "object", "required": list(CAMPOS), "properties": CAMPOS}
SISTEMA = ("Conviertes notas informales en un manual de procedimiento claro, en español y en formato JSON. "
           "Usa solo lo que dicen las notas. Ordena los pasos y escribe cada acción en infinitivo. "
           "En 'responsable' pon el cargo de quien ejecuta ese paso (quien envía, aprueba o revisa). "
           "Si lo hace quien escribe las notas ('yo reviso', 'lo subo'), pon 'Autor de las notas'. "
           "Si no se puede saber, pon 'Por definir'. En 'controles' pon las aprobaciones y revisiones "
           "mencionadas. En 'dudas' pon como preguntas los datos ambiguos o que faltan para ejecutar la tarea.")


def generar(notas, preguntar=preguntar_ollama):
    sop = json.loads(preguntar([{"role": "system", "content": SISTEMA},
                                {"role": "user", "content": notas}], format=ESQUEMA)["content"])

    def lista(elementos):
        return "\n".join(f"- {e}" for e in elementos) or "- Ninguno identificado"

    pasos = "\n".join(f"{i}. {p['accion']} (**{p['responsable']}**)" for i, p in enumerate(sop["pasos"], 1))
    return (f"# {sop['titulo']}\n\n> BORRADOR generado con IA. Debe revisarlo quien hace la tarea.\n\n"
            f"## Objetivo\n\n{sop['objetivo']}\n\n## Herramientas\n\n{lista(sop['herramientas'])}\n\n"
            f"## Pasos\n\n{pasos}\n\n## Controles\n\n{lista(sop['controles'])}\n\n"
            f"## Dudas por resolver\n\n{lista(sop['dudas'])}\n")


def principal():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(generar(Path(sys.argv[1]).read_text(encoding="utf-8")))


if __name__ == "__main__":
    ejecutar(principal)
