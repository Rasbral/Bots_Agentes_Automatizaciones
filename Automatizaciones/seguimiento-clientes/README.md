# Seguimiento de clientes

Detecta a qué clientes toca escribirles y crea una página con el mensaje listo para revisar y enviar por WhatsApp. Usa un modelo local en [Ollama](https://ollama.com). Los clientes y teléfonos son ficticios.

![Página con los mensajes por revisar](captura.png)

## Uso

Requiere Python 3.8 o superior y Ollama. No instala librerías.

```bash
ollama pull qwen3:8b
python seguimiento.py clientes.csv > seguimiento.html

python test_seguimiento.py   # prueba la lógica, sin modelo ni internet
```

Para repetir el ejemplo, agrega la fecha: `python seguimiento.py clientes.csv 2026-12-28 > seguimiento.html`.

## Cómo funciona

1. El código elige a quién escribir según los días sin contacto: 1 para clientes nuevos, 3 después de una visita y 5 después de una propuesta. Se cambian en `PLAZOS`.
2. El modelo redacta un mensaje con los datos del cliente y el objetivo de su etapa.
3. El código marca números que no están en los datos y palabras como "descuento" o "gratis".
4. El asesor abre el enlace, revisa el mensaje en WhatsApp y decide si lo envía.

## Decisiones de diseño

- **Nada se envía solo.** El enlace solo abre la conversación con el texto escrito.
- **La IA no decide a quién contactar.** Esa regla es simple y debe ser predecible.
- **Se respeta a quien no quiere mensajes.** La etapa `no contactar` nunca se incluye.

## Límites

- La lista se actualiza a mano: después de escribir hay que cambiar `ultimo_contacto`.
- Las alertas cubren números y algunas palabras. El asesor debe leer cada mensaje.
- La página generada contiene datos personales, así que está excluida de Git.
- Solo prepara enlaces para teléfonos peruanos de 9 dígitos.
