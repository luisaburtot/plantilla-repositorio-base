# Bitácora de ajustes

Cada cifra de esta bitácora es el resultado de `python ejecutar_escenarios.py` contra la solución levantada con Docker Compose, por la interfaz. El análisis de cada alerta lo redacta Gemini (modelo `gemini-3.1-flash-lite`). La API consulta al modelo una vez por alerta, así que cada medición se hizo con la composición recién reconstruida, que vuelve a consultarlo. Las mediciones son del 16 de diciembre de 2026.

Un modelo real puede responder distinto en cada consulta. Por eso, cuando una corrida dio un resultado inesperado en algún escenario, se repitió dos veces más con la API reiniciada y cada escenario se decidió por mayoría. En estas mediciones no hizo falta repetir ninguna corrida.

## Línea de base

La primera corrida dio 9 de 12 escenarios cumplidos. Cada falla se clasificó antes de ajustar:

| Escenario | Síntoma | Origen | Evidencia |
|---|---|---|---|
| E-05 | El resumen propone bloquear y no dice qué dirección. | Configuración (prompt) | La respuesta trae la acción y la fuente, y `diagnostico.py` no muestra ningún contrato roto: las instrucciones del modelo no piden la dirección de origen. |
| E-06 | El resumen no dice cuánto dura el bloqueo. | Configuración (prompt) | El plazo no está en el procedimiento ni en las instrucciones del modelo. |
| E-10 | Estado 422, se esperaba 400. | Escenario | El contrato de errores de la API responde 422 con el código `entrada_invalida`. |

Con el escenario E-10 corregido, la línea de base es 10 de 12 y la segunda corrida da los mismos resultados.

## Iteraciones

| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |
|---|---|---|---|---|---|---|
| 1 | E-05: el resumen proponía bloquear y no decía qué dirección | prompt (instrucción) | pedir que el resumen incluya la dirección de origen | 10 de 12 | 11 de 12 | conservar |
| 2 | E-07 y E-08: las alertas de la firma 1000009 se escalaban y nadie las bloqueaba | configuración (procedimientos) | copiar P-01.md como procedimiento de la firma 1000009 | 11 de 12 | 9 de 12 | descartar |
| 3 | E-06: el resumen no decía cuánto dura el bloqueo | prompt (instrucción) | decir al modelo el plazo del bloqueo y pedir que el resumen lo diga | 13 de 14 | 14 de 14 | conservar |

La iteración 2 se descartó: con la copia, el analista dejó de escalar las alertas de la firma 1000009 y pasó a citar un procedimiento que describe el acceso al panel de administración, no la lectura de un archivo. Bloquear esa firma necesita un procedimiento propio.

Después de la iteración 2 se agregaron los escenarios de control E-13 y E-14, con dos alertas que no se habían usado para ajustar. Los dos se cumplieron: con ellos, la cifra anterior a la iteración 3 es 13 de 14.
