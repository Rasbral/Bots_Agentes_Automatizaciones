#!/usr/bin/env python3
"""Agente de IA que revisa la seguridad básica de una web. Uso: python agente.py https://ejemplo.com"""
import json
import os
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

OLLAMA = "http://localhost:11434/api/chat"
MODELO = os.environ.get("MODELO", "qwen3:8b")
# El riesgo y la corrección se fijan aquí: así no cambian según lo que improvise el modelo
CABECERAS = {
    "Strict-Transport-Security": ("medio", "enviar 'max-age=31536000' cuando todo el sitio funcione con HTTPS"),
    "Content-Security-Policy": ("medio", "definir de dónde se pueden cargar scripts y otros recursos"),
    "X-Content-Type-Options": ("bajo", "enviar 'nosniff'"),
    "X-Frame-Options": ("medio", "enviar 'DENY' o 'SAMEORIGIN'"),
    "Referrer-Policy": ("bajo", "enviar 'strict-origin-when-cross-origin'"),
}


def hallazgo(riesgo, problema, correccion):
    return {"riesgo": riesgo, "problema": problema, "correccion": correccion}


def revisar_cabeceras(url):
    try:
        respuesta = urllib.request.urlopen(url, timeout=10)
    except urllib.error.HTTPError as e:  # un 403 o 404 también trae cabeceras
        respuesta = e
    with respuesta:
        # Solo se envían nombres al modelo: los valores los controla el sitio y podrían traer instrucciones
        return {"estado": respuesta.status,
                "redirigio_a_otro_host": urlparse(respuesta.url).hostname != urlparse(url).hostname,
                "presentes": [c for c in CABECERAS if c in respuesta.headers],
                "hallazgos": [hallazgo(riesgo, f"Falta {c}", correccion)
                              for c, (riesgo, correccion) in CABECERAS.items() if c not in respuesta.headers]}


def revisar_certificado(url):
    partes = urlparse(url)
    if partes.scheme != "https":
        return {"https": False, "hallazgos": [
            hallazgo("alto", "El sitio no usa HTTPS", "instalar un certificado y redirigir HTTP a HTTPS")]}
    try:
        with socket.create_connection((partes.hostname, partes.port or 443), timeout=10) as s:
            with ssl.create_default_context().wrap_socket(s, server_hostname=partes.hostname) as tls:
                version, vence = tls.version(), ssl.cert_time_to_seconds(tls.getpeercert()["notAfter"])
    except ssl.SSLCertVerificationError as e:  # vencido, autofirmado o de otro dominio
        return {"https": True, "certificado_valido": False, "hallazgos": [
            hallazgo("alto", f"Certificado no válido: {e.verify_message}", "instalar un certificado vigente y confiable")]}
    dias = int((vence - time.time()) // 86400)
    return {"https": True, "certificado_valido": True, "version_tls": version, "dias_para_vencer": dias,
            "hallazgos": [hallazgo("medio", f"El certificado vence en {dias} días", "renovarlo y automatizar la renovación")]
            if dias < 15 else []}


HERRAMIENTAS = {f.__name__: f for f in (revisar_cabeceras, revisar_certificado)}
DESCRIPCIONES = {"revisar_cabeceras": "Indica qué cabeceras de seguridad HTTP tiene o le faltan al sitio",
                 "revisar_certificado": "Revisa HTTPS, versión de TLS y vencimiento del certificado"}
# Las herramientas no reciben argumentos: el modelo no puede apuntar a otro sitio
ESQUEMA = [{"type": "function", "function": {"name": n, "description": d,
            "parameters": {"type": "object", "properties": {}}}} for n, d in DESCRIPCIONES.items()]


def preguntar_ollama(mensajes):
    cuerpo = json.dumps({"model": MODELO, "messages": mensajes, "tools": ESQUEMA, "stream": False,
                         "think": False, "options": {"temperature": 0}}).encode()
    peticion = urllib.request.Request(OLLAMA, cuerpo, {"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=300) as r:
        return json.load(r)["message"]


def resumen(datos):
    """Hallazgos tal como salieron de las herramientas, sin pasar por el modelo."""
    lineas = [f"- [{h['riesgo']}] {h['problema']}: {h['correccion']}" for d in datos.values() for h in d.get("hallazgos", [])]
    lineas += [f"- No se pudo completar {nombre}: {d['error']}" for nombre, d in datos.items() if "error" in d]
    return "\n\n--- Datos verificados por el programa ---\n" + ("\n".join(lineas) or "- Sin hallazgos en estas revisiones") + "\nRevisión básica: no garantiza que el sitio sea seguro."


def agente(url, preguntar=preguntar_ollama, max_pasos=5):
    mensajes = [
        {"role": "system", "content": "Eres un analista de seguridad web. Usa todas las herramientas antes de concluir. "
         "Redacta en español un reporte de máximo 200 palabras para alguien no técnico: resumen, hallazgos y qué "
         "corregir primero. Respeta el nivel de riesgo que entregan las herramientas y no agregues hallazgos, valores "
         "ni calificaciones propias. Si una revisión falló, dilo. No afirmes que el sitio es seguro: es una revisión básica."},
        {"role": "user", "content": f"Revisa {url}"},
    ]
    datos = {}
    for _ in range(max_pasos):
        mensaje = preguntar(mensajes)
        mensajes.append(mensaje)
        llamadas = mensaje.get("tool_calls")
        pendientes = [n for n in HERRAMIENTAS if n not in datos]
        if not llamadas and not pendientes:
            return mensaje["content"] + resumen(datos)
        if not llamadas:  # quiso concluir sin evidencia
            mensajes.append({"role": "user", "content": f"Antes de concluir usa: {', '.join(pendientes)}"})
            continue
        for llamada in llamadas:
            nombre = llamada["function"]["name"]
            print(f"[agente] usando {nombre}", file=sys.stderr)
            if nombre not in HERRAMIENTAS:
                resultado = {"error": "esa herramienta no existe"}
            else:
                try:
                    resultado = HERRAMIENTAS[nombre](url)
                except Exception as e:  # el agente debe poder informar el fallo y seguir
                    print(f"[agente] {nombre} falló: {e}", file=sys.stderr)
                    # Solo el tipo de error: el detalle puede incluir texto enviado por el sitio
                    resultado = {"error": type(getattr(e, "reason", e)).__name__}
                datos[nombre] = resultado
            mensajes.append({"role": "tool", "tool_name": nombre, "content": json.dumps(resultado, ensure_ascii=False)})
    return "El agente alcanzó el máximo de pasos sin terminar." + resumen(datos)


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].startswith(("http://", "https://")) or not urlparse(sys.argv[1]).hostname:
        sys.exit(__doc__)
    try:
        print(agente(sys.argv[1]))
    except urllib.error.URLError as e:
        sys.exit(f"No pude conectar con Ollama. ¿Está abierto y descargaste {MODELO}? ({e.reason})")
