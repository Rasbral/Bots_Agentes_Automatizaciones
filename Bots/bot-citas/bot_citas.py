#!/usr/bin/env python3
"""Bot que agenda citas para una barbería ficticia.
Uso: python bot_citas.py            (Telegram, requiere la variable TELEGRAM_TOKEN)
     python bot_citas.py --consola  (prueba en la terminal)"""
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

from ia import ejecutar, normalizar, preguntar_ollama

AGENDA = Path(__file__).parent / "agenda.csv"
HORAS = [f"{h:02d}:00" for h in (9, 10, 11, 12, 15, 16, 17, 18)]
DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
SALUDO = "Hola, soy el asistente de la barbería. ¿Para qué día quieres tu cita? Atendemos de lunes a sábado."
SISTEMA = ("Extrae datos de un mensaje para pedir cita. dia: hoy, mañana o el nombre del día que escribió el cliente. "
           "franja: mañana o tarde. hora: en formato 24 horas HH:MM. Si el cliente no lo dice, deja la cadena vacía. "
           "'El viernes en la tarde' es dia=viernes, franja=tarde. 'A las 4 de la tarde' es hora=16:00.")
FORMATO = {"type": "object", "required": ["dia", "franja", "hora"],
           "properties": {c: {"type": "string"} for c in ("dia", "franja", "hora")}}


def entender(mensaje, preguntar=preguntar_ollama):
    """El modelo solo traduce el mensaje a datos; las fechas y la agenda las maneja el código."""
    turno = preguntar([{"role": "system", "content": SISTEMA}, {"role": "user", "content": mensaje}], format=FORMATO)
    try:
        datos = json.loads(turno["content"])
        return {c: str(datos.get(c) or "").strip() for c in FORMATO["required"]}
    except (ValueError, AttributeError):
        return {"dia": "", "franja": "", "hora": ""}


def fecha_de(dia, hoy):
    dia = normalizar(dia)
    if dia == "hoy":
        return hoy
    if dia == "pasado manana":
        return hoy + timedelta(days=2)
    if dia == "manana":
        return hoy + timedelta(days=1)
    if dia in DIAS:
        return hoy + timedelta(days=(DIAS.index(dia) - hoy.weekday()) % 7)
    return None


def fecha_del_numero(texto, hoy):
    """'el 30' o 'viernes 01/01' -> la próxima fecha que coincida."""
    numero = re.search(r"\bel (\d{1,2})\b|\b(\d{1,2})/(\d{1,2})\b", texto)
    if numero:
        for i in range(62):
            dia = hoy + timedelta(days=i)
            if dia.day == int(numero[1] or numero[2]) and dia.month == int(numero[3] or dia.month):
                return dia
    return None


def leer_agenda(archivo):
    if not archivo.exists():
        return []
    with open(archivo, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def libres(dia, ahora, archivo=AGENDA):
    if dia.weekday() == 6:
        return []
    ocupadas = {c["hora"] for c in leer_agenda(archivo) if c["fecha"] == dia.isoformat()}
    return [h for h in HORAS
            if h not in ocupadas and datetime.fromisoformat(f"{dia.isoformat()}T{h}") > ahora]


def reservar(dia, hora, cliente, ahora, archivo=AGENDA):
    """Vuelve a comprobar el horario justo antes de guardar, para no duplicar citas."""
    if hora not in libres(dia, ahora, archivo):
        return False
    nuevo = not archivo.exists()
    with open(archivo, "a", newline="", encoding="utf-8") as f:
        fila = csv.writer(f)
        if nuevo:
            fila.writerow(["fecha", "hora", "cliente"])
        # el apóstrofo evita que un nombre como "=1+1" se ejecute como fórmula en Excel
        cliente = "'" + cliente if cliente.startswith(("=", "+", "-", "@")) else cliente
        fila.writerow([dia.isoformat(), hora, cliente])
    return True


def lista(dia, horas):
    partes = [f"📅 Horarios libres del {nombre(dia)}:"]
    for titulo, grupo in (("🌅 Mañana", [h for h in horas if h < "13:00"]),
                          ("🌇 Tarde", [h for h in horas if h >= "13:00"])):
        if grupo:
            partes.append(titulo + "\n" + "\n".join(f"   • {h}" for h in grupo))
    return "\n\n".join(partes) + "\n\nToca una hora 👇"


def botones(estado, ahora, archivo=AGENDA):
    """Opciones que Telegram muestra como botones según el punto de la conversación."""
    if estado.pop("fin", False):
        return {"remove_keyboard": True}
    if "hora" in estado:
        filas = [["Sí", "No"]]
    else:
        opciones = libres(estado["dia"], ahora, archivo) if "dia" in estado else []
        opciones = estado.get("horas") and [h for h in opciones if h in estado["horas"]] or opciones
        if opciones:
            filas = [opciones[i:i + 4] for i in range(0, len(opciones), 4)] + [["Otro día"]]
        else:
            proximos = (ahora.date() + timedelta(days=i) for i in range(14))
            dias = [nombre(d) for d in proximos if libres(d, ahora, archivo)][:6]
            filas = [dias[i:i + 2] for i in range(0, len(dias), 2)]
    return {"keyboard": filas, "resize_keyboard": True}


def responder(mensaje, estado, cliente, ahora=None, preguntar=preguntar_ollama, archivo=AGENDA):
    """Devuelve la respuesta. estado es un diccionario propio de cada conversación."""
    ahora = ahora or datetime.now()
    texto = normalizar(mensaje).strip(" .!")
    if texto in ("/start", "hola"):
        estado.clear()
        return SALUDO
    if texto in ("ninguno", "ninguna", "otro dia"):
        estado.clear()
        return "Sin problema. ¿Qué otro día te queda mejor?"

    if "hora" in estado:  # esperando confirmación: la decide el código, no el modelo
        if texto.replace(",", "") in ("si", "si porfa", "si por favor", "confirmo", "dale", "ok", "claro"):
            dia, hora = estado.pop("dia"), estado.pop("hora")
            if reservar(dia, hora, cliente, ahora, archivo):
                estado["fin"] = True
                return f"✅ Listo, tu cita quedó para el {nombre(dia)} a las {hora}. ¡Te esperamos!"
            return "Ese horario se acaba de ocupar. Dime otro día u hora."
        del estado["hora"]
        if re.match(r"no\b", texto) and not re.search(r"\d|hoy|manana|" + "|".join(DIAS), texto):
            return "Sin problema. ¿Qué otra hora o día prefieres?"

    solo_hora = re.fullmatch(r"(\d{1,2})(:00)?", texto)
    if solo_hora:  # "4" en una barbería es las 16:00
        numero = int(solo_hora[1])
        datos = {"dia": "", "franja": "", "hora": f"{numero + 12 if numero < 8 else numero:02d}:00"}
    elif re.fullmatch(r"\w+ \d{1,2}/\d{1,2}", texto):  # botón de día: no hace falta el modelo
        datos = {"dia": "", "franja": "", "hora": ""}
    else:
        datos = entender(mensaje, preguntar)
    nuevo_dia = fecha_del_numero(texto, ahora.date()) or fecha_de(datos["dia"], ahora.date())
    if "dia" in estado and not nuevo_dia and not datos["hora"] and not datos["franja"]:
        return "No te entendí. Dime una hora de la lista, otro día o escribe «ninguno»."
    dia = nuevo_dia or estado.get("dia")
    if not dia:
        return SALUDO
    estado["dia"] = dia

    if dia.weekday() == 6:
        del estado["dia"]
        return "Los domingos no atendemos 🙏 Elige un día de lunes a sábado."
    horas = libres(dia, ahora, archivo)
    if not horas:
        return f"No quedan horarios el {nombre(dia)}. ¿Probamos otro día?"
    if datos["hora"] in horas:
        estado["hora"] = datos["hora"]
        return f"¿Confirmo tu cita el {nombre(dia)} a las {datos['hora']}? Responde sí o no."
    franja = normalizar(datos["franja"])
    if franja in ("manana", "tarde"):
        horas = [h for h in horas if (h < "13:00") == (franja == "manana")] or horas
    aviso = "Esa hora no está disponible. " if datos["hora"] else ""
    estado["horas"] = horas
    return aviso + lista(dia, horas)


def nombre(dia):
    return f"{DIAS[dia.weekday()].replace('miercoles', 'miércoles').replace('sabado', 'sábado')} {dia:%d/%m}"


def telegram(token):
    base = f"https://api.telegram.org/bot{token}/"

    def llamar(metodo, **datos):
        peticion = urllib.request.Request(base + metodo, json.dumps(datos).encode(),
                                          {"Content-Type": "application/json"})
        with urllib.request.urlopen(peticion, timeout=60) as r:
            return json.load(r)["result"]

    print(f"Conectado como @{llamar('getMe')['username']}. Ctrl+C para salir.")
    estados, desde = {}, 0
    while True:
        try:
            for novedad in llamar("getUpdates", offset=desde, timeout=30):
                desde = novedad["update_id"] + 1
                mensaje = novedad.get("message") or {}
                if "text" not in mensaje or mensaje["chat"]["type"] != "private":
                    continue
                chat = mensaje["chat"]["id"]
                cliente = f"{mensaje['from'].get('first_name', 'Cliente')} ({chat})"
                try:
                    respuesta = responder(mensaje["text"], estados.setdefault(chat, {}), cliente)
                except OSError as e:
                    print(f"Error con Ollama: {e}")
                    respuesta = "Ahora no puedo atenderte. Inténtalo en unos minutos."
                llamar("sendMessage", chat_id=chat, text=respuesta,
                       reply_markup=botones(estados.setdefault(chat, {}), datetime.now()))
        except urllib.error.HTTPError as e:
            if e.code in (401, 404):
                sys.exit("Telegram rechazó el token. Revisa TELEGRAM_TOKEN.")
            print(f"Error de Telegram: {e.code}. Reintento en 5 s.")
            time.sleep(5)
        except OSError as e:
            print(f"Sin conexión ({e}). Reintento en 5 s.")
            time.sleep(5)


def principal():
    if "--consola" in sys.argv:
        estado = {}
        print(SALUDO)
        while (mensaje := input("> ")) != "salir":
            print(responder(mensaje, estado, "Consola"))
        return
    token = os.environ.get("TELEGRAM_TOKEN")
    if not token:
        sys.exit("Falta la variable TELEGRAM_TOKEN. Mira el README.")
    telegram(token)


if __name__ == "__main__":
    try:
        ejecutar(principal)
    except KeyboardInterrupt:
        pass
