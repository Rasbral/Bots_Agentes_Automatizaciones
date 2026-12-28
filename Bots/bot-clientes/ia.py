"""Conexión con Ollama y utilidades del bot."""
import json
import os
import unicodedata
import urllib.request

OLLAMA = "http://localhost:11434/api/chat"
MODELO = os.environ.get("MODELO", "qwen3:8b")


def preguntar_ollama(mensajes, **extra):
    """extra acepta 'tools' (herramientas) o 'format' (esquema JSON que la respuesta debe cumplir)."""
    cuerpo = {"model": MODELO, "messages": mensajes, "stream": False, "think": False,
              "options": {"temperature": 0}, **extra}
    peticion = urllib.request.Request(OLLAMA, json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=300) as r:
        return json.load(r)["message"]


def normalizar(texto):
    """'Jesús María' -> 'jesus maria', para comparar sin tildes ni mayúsculas."""
    sin_tildes = unicodedata.normalize("NFD", str(texto))
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).lower().strip()


def ejecutar(principal):
    """Corre un bot y convierte los fallos de conexión en un mensaje entendible."""
    try:
        principal()
    except OSError as e:
        raise SystemExit(f"Error: {e}. Si es de conexión, revisa que Ollama esté abierto y tenga el modelo {MODELO}.")
