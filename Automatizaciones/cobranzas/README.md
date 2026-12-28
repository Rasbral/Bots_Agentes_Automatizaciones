# Control de cobranzas

Ordena las cuentas por cobrar según su antigüedad, suma los saldos por moneda y prepara los recordatorios. Los clientes son ficticios.

**No usa IA a propósito.** Restar fechas y sumar montos exige un resultado exacto y repetible, y unas plantillas bastan para los mensajes.

## Uso

Requiere Python 3.8 o superior. No instala librerías.

```bash
python cobranzas.py cuentas.csv > reporte.md
python test_cobranzas.py   # prueba los cálculos
```

Hay un resultado en [`ejemplo_reporte.md`](ejemplo_reporte.md), creado con `python cobranzas.py cuentas.csv 2026-12-28`.

## Decisiones de diseño

- El tono del recordatorio cambia con el atraso: preventivo, 1 a 30 días, 31 a 60 y más de 60.
- Los soles y los dólares nunca se suman entre sí.
- Si una fila tiene un dato inválido, el programa se detiene e indica la línea. Omitirla daría un total equivocado sin que nadie lo note.
- Los montos usan `Decimal`, para evitar errores de redondeo.

## Límites

- No envía los recordatorios: una persona los revisa.
- No calcula intereses, moras ni tipo de cambio.
- No incluye las cuentas que vencen en más de 7 días.
