#!/usr/bin/env python3
"""Ordena las cuentas por cobrar según su antigüedad y prepara los recordatorios.
Uso: python cobranzas.py cuentas.csv [fecha AAAA-MM-DD] > reporte.md"""
import csv
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation

# (días de atraso desde los que aplica, tramo, recordatorio), del más grave al más leve
TRAMOS = [
    (61, "Más de 60 días", "su comprobante {doc} por {saldo} tiene {dias} días de atraso. Necesitamos coordinar hoy una fecha de pago. "
                           "¿Con quién podemos conversarlo?"),
    (31, "31 a 60 días", "su comprobante {doc} por {saldo} venció el {vence} y sigue pendiente. ¿Nos confirma una fecha de pago?"),
    (1, "1 a 30 días", "le recordamos que su comprobante {doc} por {saldo} venció el {vence}. Si ya pagó, envíenos la constancia, por favor."),
    (-7, "Vence en 7 días o menos", "le recordamos que su comprobante {doc} por {saldo} vence el {vence}. Gracias por su puntualidad."),
]
SIMBOLO = {"PEN": "S/", "USD": "US$"}


def dinero(moneda, monto):
    return f"{SIMBOLO[moneda]} {monto:,.2f}"


def analizar(filas, hoy):
    """Devuelve las cuentas con saldo que ya vencieron o vencen pronto. Se detiene si un dato no es válido."""
    cuentas = []
    for numero, fila in enumerate(filas, 2):  # la línea 1 es la cabecera
        try:
            saldo = Decimal(fila["monto"]) - Decimal(fila["pagado"] or 0)
            vence, moneda = date.fromisoformat(fila["vencimiento"]), fila["moneda"].strip().upper()
            if moneda not in SIMBOLO or not saldo.is_finite():
                raise ValueError
        except (InvalidOperation, ValueError):
            # Omitir la fila daría un total equivocado sin que nadie lo note
            raise SystemExit(f"Línea {numero}: revisa monto, pagado, moneda (PEN o USD) y fecha (AAAA-MM-DD).")
        dias = (hoy - vence).days
        tramo = next((t for t in TRAMOS if dias >= t[0]), None)
        if saldo > 0 and tramo:
            cuentas.append({"cliente": fila["cliente"], "doc": fila["documento"], "moneda": moneda, "saldo": saldo,
                            "vence": vence, "dias": dias, "tramo": tramo[1], "plantilla": tramo[2]})
    return sorted(cuentas, key=lambda c: c["dias"], reverse=True)


def reporte(cuentas, hoy):
    totales = defaultdict(Decimal)  # soles y dólares nunca se suman entre sí
    for c in cuentas:
        totales[c["tramo"], c["moneda"]] += c["saldo"]
    lineas = [f"# Cuentas por cobrar al {hoy:%d/%m/%Y}", "", "| Antigüedad | Total |", "|---|---|"]
    lineas += [f"| {tramo} | {dinero(moneda, monto)} |" for (tramo, moneda), monto in totales.items()]
    lineas += ["", "## Detalle", "", "| Cliente | Documento | Saldo | Vencimiento | Días de atraso |", "|---|---|---|---|---|"]
    lineas += [f"| {c['cliente']} | {c['doc']} | {dinero(c['moneda'], c['saldo'])} | {c['vence']:%d/%m/%Y} | {max(c['dias'], 0)} |"
               for c in cuentas]
    lineas += ["", "## Recordatorios por revisar y enviar"]
    for c in cuentas:
        texto = c["plantilla"].format(doc=c["doc"], saldo=dinero(c["moneda"], c["saldo"]), vence=f"{c['vence']:%d/%m/%Y}", dias=c["dias"])
        lineas += ["", f"**{c['cliente']}**", "", f"> Buen día, {texto}"]
    return "\n".join(lineas)


def principal():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    hoy = date.fromisoformat(sys.argv[2]) if len(sys.argv) == 3 else date.today()
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        print(reporte(analizar(csv.DictReader(f), hoy), hoy))


if __name__ == "__main__":
    principal()
