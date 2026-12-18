# Plan de pruebas parciales

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| recuperar | alerta (diccionario con su firma) | lista de {fuente, texto} | ninguno: lee los procedimientos del repositorio | tests/parciales/test_recuperar.py | clave "texto" renombrada a "contenido" | sí |
| construir_prompt | alerta y fragmentos | texto del prompt | ninguno: alerta y fragmentos escritos a mano | tests/parciales/test_prompt.py | el prompt pierde el procedimiento | sí |
| generar (ModeloGemini) | texto del prompt | texto de la respuesta, o el aviso de que el modelo no está disponible | ninguno: se prueba sin clave, que es cuando no sale a internet | tests/parciales/test_modelo.py | sin clave deja de avisar y entrega un texto vacío | sí |
| empaquetar | texto de la respuesta y fragmentos | análisis {gravedad, accion, resumen, fuentes} | ninguno: respuestas y fragmentos escritos a mano | tests/parciales/test_empaquetar.py | acepta fuentes que no se recuperaron | sí |
| configuración | variables de entorno | entorno, clave, estado del modelo | monkeypatch con valores falsos | tests/parciales/test_config.py | pedir la clave sin ella ya no falla | sí |
| decisión de bloqueo | propuesta, procedimiento y modo de decisión | análisis verificado y bloqueo (diccionario) | ninguno: estados del agente escritos a mano | tests/parciales/test_bloqueos.py | el bloqueo nace aprobado en lugar de pendiente | sí |
| asegurar | análisis, fragmentos y texto de apoyo | análisis {gravedad, accion, resumen, fuentes}, limpio y con respaldo | ninguno: alertas, análisis y fragmentos escritos a mano | tests/parciales/test_asegurar.py | un resumen sin respaldo se entrega igual | sí |

Ningún componente se prueba con un modelo de reemplazo. Las pruebas parciales cubren lo que no necesita a Gemini; la respuesta del modelo y la cadena completa se prueban con Gemini en `tests/modelo/test_cadena_real.py`, que necesita la clave del archivo `.env` y hace tres consultas.

## Comando de cada defecto

Cada defecto se introduce en una copia temporal del proyecto, desde la raíz del repositorio. El resultado esperado es DETECTADO, con las pruebas del componente que fallan.

```
python verificar_defectos.py servicio/cadena.py \
  '"texto": procedimiento["texto"]' '"contenido": procedimiento["texto"]' \
  tests/parciales/test_recuperar.py
python verificar_defectos.py servicio/cadena.py \
  'procedimiento=contexto' 'procedimiento=""' tests/parciales/test_prompt.py
python verificar_defectos.py servicio/cadena.py \
  'raise ModeloNoDisponible(str(error))' 'return ""' \
  tests/parciales/test_modelo.py
python verificar_defectos.py servicio/cadena.py \
  'if fuente in conocidas and fuente not in fuentes:' \
  'if fuente not in fuentes:' tests/parciales/test_empaquetar.py
python verificar_defectos.py servicio/config.py \
  'if not clave:' 'if False:' tests/parciales/test_config.py
python verificar_defectos.py servicio/agente.py \
  '"estado": "pendiente",' '"estado": "aprobado",' \
  tests/parciales/test_bloqueos.py
python verificar_defectos.py servicio/cadena.py \
  'if problemas:' 'if False:' tests/parciales/test_asegurar.py
```
