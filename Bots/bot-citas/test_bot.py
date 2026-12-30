"""Prueba el bot sin modelo, Telegram ni internet: python test_bot.py"""
import json
import tempfile
from datetime import date, datetime
from pathlib import Path

from bot_citas import botones, fecha_de, libres, reservar, responder

AHORA = datetime(2026, 12, 30, 10, 30)  # miércoles
HOY = AHORA.date()


def modelo(dia="", franja="", hora=""):
    return lambda mensajes, format: {"content": json.dumps({"dia": dia, "franja": franja, "hora": hora})}


assert fecha_de("Mañana", HOY) == date(2026, 12, 31)
assert fecha_de("viernes", HOY) == date(2027, 1, 1)
assert fecha_de("pasado mañana", HOY) == date(2027, 1, 1)
assert fecha_de("algún día", HOY) is None

with tempfile.TemporaryDirectory() as carpeta:
    agenda = Path(carpeta) / "agenda.csv"
    assert libres(HOY, AHORA, agenda)[0] == "11:00"            # no ofrece horas pasadas
    assert libres(date(2027, 1, 3), AHORA, agenda) == []       # domingo cerrado

    estado = {}
    pedir = lambda texto, **datos: responder(texto, estado, "Ana", AHORA, modelo(**datos), agenda)
    r = pedir("el viernes en la tarde", dia="viernes", franja="tarde")
    assert "15:00" in r and "09:00" not in r
    assert "Confirmo" in pedir("16")
    assert "Listo" in pedir("Sí")
    assert "16:00" not in libres(date(2027, 1, 1), AHORA, agenda)
    assert not reservar(date(2027, 1, 1), "16:00", "Luis", AHORA, agenda)   # sin duplicados

    estado.clear()
    assert "no está disponible" in pedir("viernes a las 4", dia="viernes", hora="16:00")
    assert "Confirmo" in pedir("17")
    assert "otra hora" in pedir("no")
    assert "17:00" in libres(date(2027, 1, 1), AHORA, agenda)

    estado.clear()
    assert "día" in responder("asdf", estado, "Ana", AHORA, lambda m, format: {"content": "no es json"}, agenda)

    # Casos de la primera prueba real por Telegram
    estado.clear()
    pedir("mañana a las 4", dia="mañana", hora="16:00")
    assert "Sin problema" in pedir("No me equivoqué")
    assert "miércoles 30/12" in pedir("Mmmm el 30 tiene espacio?")
    assert "No te entendí" in pedir("Nignuno")
    assert "otro día" in pedir("Ninguno") and estado == {}

    # Botones y lista
    estado.clear()
    assert botones(estado, AHORA, agenda)["keyboard"][0] == ["miércoles 30/12", "jueves 31/12"]
    r = responder("sábado 02/01", estado, "Ana", AHORA, None, agenda)   # sin llamar al modelo
    assert r.index("Mañana") < r.index("09:00") < r.index("Tarde") < r.index("15:00")
    assert botones(estado, AHORA, agenda)["keyboard"][-1] == ["Otro día"]
    responder("en la tarde", estado, "Ana", AHORA, modelo(franja="tarde"), agenda)
    assert botones(estado, AHORA, agenda)["keyboard"][0][0] == "15:00"
    assert "16:00" in pedir("4")
    assert botones(estado, AHORA, agenda)["keyboard"] == [["Sí", "No"]]
    assert "Listo" in pedir("Sí")
    assert botones(estado, AHORA, agenda) == {"remove_keyboard": True}

    estado.clear()
    assert "domingos no atendemos" in pedir("el domingo", dia="domingo")

    # "dale" confirma; "no, mejor el lunes" y "otro día, el lunes" no pierden el lunes
    estado.clear()
    pedir("viernes a las 9", dia="viernes", hora="09:00")
    assert "lunes 04/01" in pedir("no, mejor el lunes", dia="lunes")
    pedir("10")
    assert "Listo" in pedir("Sí, porfa")
    estado.clear()
    assert "lunes 04/01" in pedir("otro día, el lunes", dia="lunes")
    pedir("11")
    assert "Listo" in pedir("dale")

print("Todo bien")
