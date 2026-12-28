#!/usr/bin/env python3
"""Responde consultas de clientes con supervisión humana.
Uso: python bot_clientes.py "Busco depa de 2 dormitorios en San Isidro, hasta 3500 soles" """
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from ia import ejecutar, normalizar, preguntar_ollama

CARPETA = Path(__file__).parent
CONTACTOS = CARPETA / "contactos.csv"
SISTEMA = ("Eres asistente de una inmobiliaria de Lima. Usa buscar_propiedades antes de responder sobre inmuebles. "
           "Pasa solo los filtros que el cliente mencionó. Ofrece únicamente propiedades devueltas por la herramienta, "
           "con su código y precio exactos. Si no hay resultados, dilo y pregunta qué criterio puede cambiar. "
           "No prometas descuentos ni confirmes visitas: eso lo decide un asesor. Responde en español, breve y cordial.")
ESQUEMA = [{"type": "function", "function": {
    "name": "buscar_propiedades",
    "description": "Busca inmuebles disponibles en el catálogo. Los precios están en soles.",
    "parameters": {"type": "object", "properties": {
        "operacion": {"type": "string", "enum": ["alquiler", "venta"]},
        "distrito": {"type": "string", "description": "Solo si el cliente nombra uno. Lima es la ciudad, no un distrito"},
        "dormitorios": {"type": "integer", "description": "Cantidad mínima de dormitorios"},
        "precio_max": {"type": "number", "description": "Presupuesto máximo en soles"}}}}}]


def buscar_propiedades(operacion=None, distrito=None, dormitorios=None, precio_max=None):
    # Los argumentos los escribe el modelo: float() rechaza lo que no sea número
    minimo = float(dormitorios or 0)
    maximo = float(precio_max or "inf")
    with open(CARPETA / "datos" / "propiedades.csv", encoding="utf-8") as f:
        return [p for p in csv.DictReader(f)
                if (not operacion or p["operacion"] == normalizar(operacion))
                and (not distrito or normalizar(distrito) in normalizar(p["distrito"]))  # "Surco" = "Santiago de Surco"
                and int(p["dormitorios"]) >= minimo and int(p["precio"]) <= maximo]


def atender(mensaje, preguntar=preguntar_ollama, max_pasos=5):
    """Devuelve (respuesta, filtros usados, propiedades encontradas)."""
    mensajes = [{"role": "system", "content": SISTEMA}, {"role": "user", "content": mensaje}]
    filtros, encontradas, corregido = {}, {}, False
    for _ in range(max_pasos):
        turno = preguntar(mensajes, tools=ESQUEMA)
        mensajes.append(turno)
        if not turno.get("tool_calls"):
            avisos = alertas(turno["content"], filtros, encontradas.values())
            if not avisos or corregido:
                return turno["content"], filtros, list(encontradas.values())
            corregido = True  # una sola oportunidad: si insiste, la persona verá la alerta
            mensajes.append({"role": "user", "content": "Revisión automática: " + "; ".join(avisos) +
                             ". Usa buscar_propiedades y reescribe la respuesta para el cliente."})
            continue
        for llamada in turno["tool_calls"]:
            nombre, argumentos = llamada["function"]["name"], llamada["function"].get("arguments") or {}
            try:
                if nombre != "buscar_propiedades":
                    raise ValueError(f"no existe la herramienta {nombre}")
                resultado = buscar_propiedades(**argumentos)
                filtros = argumentos
                encontradas.update({p["codigo"]: p for p in resultado})
            except (TypeError, ValueError) as e:  # el modelo puede corregirse en el siguiente paso
                resultado = {"error": str(e)}
            mensajes.append({"role": "tool", "tool_name": nombre, "content": json.dumps(resultado, ensure_ascii=False)})
    return "Un asesor revisará tu consulta y te responderá pronto.", filtros, list(encontradas.values())


def alertas(respuesta, filtros, encontradas):
    """Compara la respuesta con el catálogo: detecta códigos y precios inventados."""
    codigos = {p["codigo"] for p in encontradas}
    precios = {float(p["precio"]) for p in encontradas} | {float(filtros.get("precio_max") or 0)}
    avisos = [f"Código que no salió en la búsqueda: {c}"
              for c in sorted(set(re.findall(r"P-\d+", respuesta)) - codigos)]
    for texto in re.findall(r"S/\.?\s*(\d{1,3}(?:\s\d{3})+\b|\d(?:[\d.,]*\d)?)", respuesta):
        monto = float(re.sub(r"[.,\s]", "", re.sub(r"[.,]\d{1,2}$", "", texto)))
        if monto not in precios:
            avisos.append(f"Precio que no está en los resultados: S/ {texto}")
    return avisos


def celda(valor):
    # Un mensaje como "=HYPERLINK(...)" se ejecutaría como fórmula al abrir el CSV en Excel
    texto = str(valor)
    return "'" + texto if texto.lstrip().startswith(("=", "+", "-", "@")) else texto


def guardar(mensaje, filtros, encontradas, respuesta, estado, archivo=CONTACTOS):
    nuevo = not archivo.exists()
    with open(archivo, "a", newline="", encoding="utf-8") as f:
        fila = csv.writer(f)
        if nuevo:
            fila.writerow(["fecha", "mensaje", "filtros", "propiedades", "respuesta", "estado"])
        fila.writerow([celda(v) for v in (
            datetime.now().isoformat(timespec="seconds"), mensaje, json.dumps(filtros, ensure_ascii=False),
            " ".join(p["codigo"] for p in encontradas), respuesta, estado)])


def principal():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    mensaje = sys.argv[1]
    respuesta, filtros, encontradas = atender(mensaje)
    print(f"Filtros: {json.dumps(filtros, ensure_ascii=False)}\n\n--- Borrador ---\n{respuesta}\n----------------")
    for aviso in alertas(respuesta, filtros, encontradas):
        print(f"ALERTA: {aviso}")
    estado = "aprobada" if input("¿Aprobar esta respuesta? [s/N] ").strip().lower() == "s" else "rechazada"
    guardar(mensaje, filtros, encontradas, respuesta, estado)
    print(f"Guardado en {CONTACTOS.name} como {estado}.")


if __name__ == "__main__":
    ejecutar(principal)
