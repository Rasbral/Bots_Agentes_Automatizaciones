#!/usr/bin/env python3
"""Detecta a qué clientes toca escribirles y prepara el mensaje para que un asesor lo revise y envíe.
Uso: python seguimiento.py clientes.csv [fecha AAAA-MM-DD] > seguimiento.html"""
import csv
import html
import re
import sys
from datetime import date
from urllib.parse import quote

from ia import ejecutar, preguntar_ollama

# Días sin contacto permitidos por etapa. Las que no figuran (cerrado, no contactar) nunca se incluyen
PLAZOS = {"nuevo": 1, "visita": 3, "propuesta": 5}
OBJETIVO = {"nuevo": "preguntar si desea recibir opciones y para cuándo busca",
            "visita": "preguntar qué le pareció la visita y si desea dar el siguiente paso",
            "propuesta": "preguntar si tiene dudas sobre la propuesta enviada"}
SISTEMA = ("Redactas mensajes de seguimiento por WhatsApp para un asesor inmobiliario de Lima. Máximo 50 palabras, en "
           "español, cordial y sin presionar. Saluda por el nombre, menciona su interés y cierra con una sola pregunta "
           "que cumpla el objetivo. Usa solo los datos entregados: no inventes precios, descuentos, fechas ni respuestas a dudas "
           "pendientes. No menciones que compara con otros inmuebles. "
           "Devuelve solo el mensaje, sin firma.")


def pendientes(clientes, hoy):
    """Clientes que superaron el plazo de su etapa, del más atrasado al menos atrasado."""
    lista = []
    for c in clientes:
        etapa = c["etapa"].strip().lower()
        if etapa in PLAZOS:
            atraso = (hoy - date.fromisoformat(c["ultimo_contacto"])).days - PLAZOS[etapa]
            if atraso > 0:
                lista.append({**c, "atraso": atraso})
    return sorted(lista, key=lambda c: c["atraso"], reverse=True)


def redactar(cliente, preguntar=preguntar_ollama):
    """Devuelve (mensaje, alertas)."""
    datos = "\n".join(f"{campo}: {cliente[campo]}" for campo in ("nombre", "etapa", "interes", "notas"))
    datos += f"\nobjetivo: {OBJETIVO[cliente['etapa'].strip().lower()]}"
    if "pregunt" in cliente["notas"].lower():  # solo si preguntó: el modelo prometía respuestas a quien no preguntó nada
        datos += "\npendiente: dile que le confirmarás lo que preguntó, sin responderlo"
    mensaje = preguntar([{"role": "system", "content": SISTEMA}, {"role": "user", "content": datos}])["content"].strip()
    inventados = set(re.findall(r"\d+", mensaje)) - set(re.findall(r"\d+", datos))
    alertas = [f"Número que no está en los datos: {n}" for n in sorted(inventados)]
    if re.search(r"descuento|oferta|promoci|garantiz|gratis", mensaje, re.I):
        alertas.append("Menciona un beneficio o una promesa")
    if cliente["nombre"].split()[0].lower() not in mensaje.lower():
        alertas.append("No menciona el nombre del cliente")
    return mensaje, alertas


def tarjeta(cliente, mensaje, alertas):
    telefono = re.sub(r"\D", "", cliente["telefono"])
    if len(telefono) == 9:
        enlace = f'<a href="https://wa.me/51{telefono}?text={quote(mensaje)}" target="_blank" rel="noopener">Revisar y enviar por WhatsApp</a>'
    else:
        enlace = "<strong>Teléfono no válido: corregir en la lista</strong>"
    avisos = "".join(f"<li>{html.escape(a)}</li>" for a in alertas)
    return (f"<article><h2>{html.escape(cliente['nombre'])}</h2>"
            f"<p>{html.escape(cliente['etapa'])} · {cliente['atraso']} día(s) de atraso · {html.escape(cliente['interes'])}</p>"
            f"<p><em>{html.escape(cliente['notas'])}</em></p><blockquote>{html.escape(mensaje)}</blockquote>"
            f"{f'<ul>{avisos}</ul>' if avisos else ''}<p>{enlace}</p></article>")


def pagina(tarjetas, hoy):
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Seguimiento de clientes</title><style>
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem; color: #1c2b33; }}
article {{ border: 1px solid #c5d0d6; border-radius: 8px; padding: 1rem; margin: 1rem 0; }}
h2 {{ margin: 0; font-size: 1.15rem; }}
blockquote {{ margin: 1rem 0; padding: .75rem 1rem; background: #eaf4ef; white-space: pre-wrap; }}
ul, strong {{ color: #a32020; }}
a {{ color: #0b6b43; font-weight: 600; }}
</style></head><body><h1>Seguimiento de clientes</h1>
<p>{hoy:%d/%m/%Y} · {len(tarjetas)} pendiente(s). Nada se envía solo: revisa cada mensaje en WhatsApp.</p>
{chr(10).join(tarjetas)}
</body></html>"""


def principal():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    hoy = date.fromisoformat(sys.argv[2]) if len(sys.argv) == 3 else date.today()
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        lista = pendientes(csv.DictReader(f), hoy)
    tarjetas = []
    for cliente in lista:
        print(f"Redactando para {cliente['nombre']}", file=sys.stderr)
        tarjetas.append(tarjeta(cliente, *redactar(cliente)))
    print(pagina(tarjetas, hoy))


if __name__ == "__main__":
    ejecutar(principal)
