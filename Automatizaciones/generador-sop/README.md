# Generador de manuales (SOP)

Convierte notas informales, o la transcripción de alguien explicando su trabajo, en un manual de procedimiento en borrador. Usa un modelo local en [Ollama](https://ollama.com).

## Uso

Requiere Python 3.8 o superior y Ollama. No instala librerías.

```bash
ollama pull qwen3:8b
python generador_sop.py notas_publicar_inmueble.txt > borrador.md

python test_generador.py   # prueba la lógica, sin modelo ni internet
```

## Ejemplo

- Entrada: [`notas_publicar_inmueble.txt`](notas_publicar_inmueble.txt), notas ficticias y desordenadas.
- Salida: [`ejemplo_sop.md`](ejemplo_sop.md), generada por `qwen3:8b` el 28/12/2026, sin editar.

El manual incluye objetivo, herramientas, pasos con responsable, controles y las dudas que quedan por resolver. Una vez revisado, puede copiarse a los manuales de [bot-manuales](../../Bots/bot-manuales).

## Decisiones de diseño

- El modelo entrega los datos en un esquema JSON y el código arma el documento, así todos los manuales tienen la misma estructura.
- Siempre sale marcado como borrador: debe revisarlo quien hace la tarea.
- Las dudas se listan aparte, en lugar de rellenar los vacíos con suposiciones.

## Límites

- Puede asignar mal un responsable u omitir un control. Por eso la revisión humana es necesaria.
- Recibe texto; no transcribe audio ni video.
- La calidad se revisó leyendo el resultado, sin una medición automática.
