# Lector de comprobantes

Pasa facturas y boletas peruanas (`.txt` o `.pdf`) a una tabla que se abre en Excel y marca las que una persona debe revisar. Usa un modelo local en [Ollama](https://ollama.com), así que los documentos no salen del equipo.

## Uso

Requiere Python 3.8 o superior y Ollama. Para leer PDF necesita `pdftotext` (paquete `poppler-utils`).

```bash
ollama pull qwen3:8b
python lector.py ejemplos/ > comprobantes.csv

python test_lector.py   # prueba las validaciones, sin modelo ni internet
python evaluar.py       # compara la extracción con los datos correctos
```

## Qué revisa

El modelo extrae los datos y el código los comprueba. Un comprobante queda como `revisar` si:

- el dígito verificador del RUC no es correcto;
- el subtotal más el IGV no da el total, o el IGV no es 18%;
- la fecha no es válida o es futura;
- ya apareció otro con el mismo RUC y número;
- un dato extraído no figura en el documento, lo que delata valores inventados.

## Resultados

Medidos el 28/12/2026 con `qwen3:8b` en una RTX 3060 de 12 GB, con 8 documentos ficticios: 57 de 57 datos correctos en 24 s. También se probó con un PDF con texto.

La primera versión leyó "10-12-2026" como 12 de octubre sin avisar. Ahora el modelo copia la fecha tal como está escrita y el código la convierte.

Los ejemplos incluyen una factura mal sumada, un duplicado, un RUC incorrecto y una factura con instrucciones ocultas para el modelo, que ignoró. Son pocos casos: sirven para detectar errores, no para estimar la precisión con documentos reales.

## Límites

- No lee fotos ni PDF escaneados: los marca para revisar.
- Las facturas electrónicas también tienen un XML. Si está disponible, leerlo directamente es más confiable que usar IA.
- Marca para revisar las operaciones exoneradas o con otra tasa de IGV, aunque sean correctas.
- No consulta a SUNAT: un RUC puede tener un dígito correcto y no existir.
- No cubre recibos por honorarios ni notas de crédito.
