# Bot de citas por Telegram

Agenda citas para una barbería ficticia. Un modelo local en [Ollama](https://ollama.com) entiende el mensaje y el código decide qué horarios están libres y guarda la cita.

<img src="demo.gif" alt="Reserva de una cita con botones en Telegram" width="300">

## Uso

Requiere Python 3.8 o superior y Ollama. No instala librerías.

```bash
ollama pull qwen3:8b
python bot_citas.py --consola   # probar en la terminal
python test_bot.py              # prueba la lógica, sin modelo ni internet
```

Para usarlo en Telegram, crea un bot con [@BotFather](https://t.me/BotFather) y guarda el token en una variable de entorno (PowerShell):

```powershell
$env:TELEGRAM_TOKEN = "pega_aqui_tu_token"
python bot_citas.py
```

No escribas el token en el código ni lo subas a Git.

## Cómo funciona

1. El modelo convierte el mensaje en día, franja y hora.
2. El código calcula la fecha y muestra solo horarios libres.
3. El cliente elige con botones o escribiendo, y confirma con "sí".
4. El código vuelve a comprobar el horario y guarda la cita en `agenda.csv`.

## Límites

- Horario fijo: lunes a sábado, de 9:00 a 13:00 y de 15:00 a 19:00, con citas de una hora.
- No permite cancelar ni envía recordatorios todavía.
- No limita cuántas citas puede reservar una misma persona.
- La conversación se olvida si el programa se reinicia; las citas no.
- `agenda.csv` guarda nombres e identificadores de chat, por eso está excluido de Git.
