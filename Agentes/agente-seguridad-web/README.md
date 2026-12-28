# Agente de IA para revisión de seguridad web

Un agente que recibe una URL, usa herramientas para revisarla y redacta un reporte para personas no técnicas. El modelo corre en local con [Ollama](https://ollama.com), sin claves de API.

## Cómo funciona

1. El modelo recibe la tarea y la lista de herramientas.
2. Pide ejecutar una: cabeceras de seguridad HTTP o certificado TLS.
3. El programa la ejecuta y le devuelve el resultado, con el riesgo y la corrección ya definidos.
4. El ciclo se repite (máximo 5 pasos). Si el modelo intenta concluir sin usar las dos herramientas, se le exige usarlas.
5. Al reporte se le añaden los hallazgos originales, para poder comparar lo que redactó el modelo con lo que se midió.

## Uso

```bash
ollama pull qwen3:8b
python agente.py https://ejemplo.com
python test_agente.py   # prueba sin modelo ni internet
```

Requiere Python 3.8 o superior. No instala librerías. Para usar otro modelo: `MODELO=nombre python agente.py https://ejemplo.com`.

## Resultados

Ejecutado el 28/12/2026 con `qwen3:8b` en una RTX 3060 de 12 GB:

| Sitio | Hallazgos verificados | Tiempo |
|---|---|---|
| `https://example.com` | Faltan las 5 cabeceras revisadas; certificado válido | 6 s |
| `https://github.com` | Sin hallazgos en estas revisiones | 5 s |
| `https://expired.badssl.com` (sitio público de pruebas) | Certificado vencido, riesgo alto; no se pudieron revisar las cabeceras | 8 s |

Final del reporte del tercer sitio:

```text
--- Datos verificados por el programa ---
- [alto] Certificado no válido: certificate has expired: instalar un certificado vigente y confiable
- No se pudo completar revisar_cabeceras: SSLCertVerificationError
Revisión básica: no garantiza que el sitio sea seguro.
```

## Decisiones de diseño

- Las herramientas no reciben argumentos, así que el modelo no puede apuntar a otro sitio.
- Al modelo solo le llegan nombres de cabeceras y tipos de error, nunca texto escrito por el sitio, para evitar inyección de prompts. La primera versión le pasaba el mensaje de error completo y una respuesta HTTP malformada podía colar instrucciones; ahora hay una prueba que lo cubre.
- El nivel de riesgo lo fija el código. En las primeras pruebas el modelo calificó de "medio" un certificado vencido.
- Hay un límite de pasos para evitar bucles.

## Límites

- Es una revisión básica, no un pentest. Comprueba si las cabeceras existen, no si sus valores son correctos.
- El texto lo redacta un modelo pequeño y puede exagerar: con GitHub escribió que las cabeceras están "bien configuradas", aunque solo se comprobó que existen. Por eso se muestran aparte los datos verificados.
- Si el sitio redirige, las cabeceras son las del destino final.
- Úsalo solo en sitios propios o con permiso.
