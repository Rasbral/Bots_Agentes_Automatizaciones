# Bot de consulta de manuales

Responde preguntas del equipo usando solo los manuales internos y cita la fuente. Es un RAG simple con un modelo local en [Ollama](https://ollama.com). Los manuales son ficticios.

## Uso

Requiere Python 3.8 o superior y Ollama. No instala librerías.

```bash
ollama pull qwen3:8b
python bot_manuales.py "¿Cuántos meses de garantía se piden en un alquiler?"

python test_bot.py   # prueba la lógica, sin modelo ni internet
python evaluar.py    # mide el bot con el modelo real
```

Respuesta obtenida:

```text
Se piden dos meses de garantía.
(Fuente: alquileres.md > Garantía y adelanto)
```

Para ampliar su conocimiento, agrega archivos `.md` con secciones `##` en `manuales/`. Pueden ser los que crea [generador-sop](../../Automatizaciones/generador-sop), una vez revisados.

## Cómo funciona

1. Divide los manuales en secciones y elige las 3 que más palabras comparten con la pregunta.
2. El modelo responde solo con esas secciones e indica cuál usó, en un formato JSON obligatorio.
3. Si ninguna contiene el dato, responde que no está en los manuales.

## Resultados

Medidos el 28/12/2026 en una RTX 3060 de 12 GB: 6/6 con `qwen3:8b` (4 s) y 6/6 con `abliterant/qwen3.5-rana:9b` (5 s). Dos de las seis preguntas no tienen respuesta en los manuales, y el bot lo reconoció. Son pocos casos, escritos a mano.

## Decisiones de diseño

- Si no hay secciones relacionadas, no se consulta al modelo: así no puede inventar.
- La fuente se elige de una lista cerrada, por lo que no puede citar un manual inexistente.

## Límites

- La búsqueda compara palabras, no significados. Con muchos documentos o sinónimos convendría usar embeddings.
- La cita indica la sección usada, pero no garantiza que la frase la resuma bien.
