# Límites de autonomía: agente de envíos (mi_agente.py)

## Herramientas y nivel de riesgo

- consultar_estado_envio_con_historial: bajo (solo lee el estado de un envío desde ESTADOS; no modifica nada)

- calcular_costo_envio: bajo (solo calcula un costo con una fórmula; no ejecuta ninguna acción externa)

- generar_reembolso: alto (mueve dinero de forma irreversible; requiere aprobación humana)

Este agente no tiene herramientas de riesgo medio (escritura reversible).

## Herramientas que requieren aprobación humana

- generar_reembolso: un reembolso tiene impacto económico directo y no siempre se puede deshacer. Si el agente la invoca por error o con un monto o pedido equivocado, el daño es real. Antes de ejecutar, la herramienta llama a esperar_aprobacion, que espera una respuesta "s" o "n" por consola durante un máximo de 300 segundos. Si no llega respuesta a tiempo, devuelve "no aprobado", que es la opción segura. Cada decisión, aprobada o no, queda guardada con registrar_aprobacion.

- consultar_estado_envio_con_historial y calcular_costo_envio no piden aprobación: en el peor caso producen una respuesta equivocada, no un daño real. Pedir aprobación también para ellas haría que quien aprueba deje de leer las confirmaciones con atención. Se revisan después, en la traza.

Lo que la aprobación implementada todavía NO cubre (el agente tal como está construido):

- registro_aprobaciones es una lista en memoria: se pierde al cerrar el programa. En trazas_agente.jsonl la decisión solo queda reflejada en la observación de generar_reembolso ("Reembolso de $... generado..." o "Reembolso no aprobado por el supervisor humano.").
- esperar_aprobacion usa select() sobre la entrada estándar: funciona en una terminal de Linux o macOS, no en Windows ni en un proceso sin consola.
- La lógica real del reembolso no está implementada: la herramienta devuelve el texto de confirmación, pero no mueve dinero.

## Revisión de trazas

- Frecuencia: una muestra pequeña cada semana, más todas las trazas donde aparezca generar_reembolso (esas se revisan todas, no solo una muestra).

- Qué se busca:
  - La misma herramienta invocada varias veces seguidas (por ejemplo, calcular_costo_envio o consultar_estado_envio_con_historial repetida en una misma interacción): primera pasada automática con marcar_repeticiones_sospechosas() y revisión a mano de las sesiones que marque.
  - generar_reembolso sin un registro de aprobación: su observación tiene que ser uno de los dos textos de la herramienta ("generado" o "no aprobado por el supervisor humano"). Cualquier otro texto, o un reembolso que no aparece en registro_aprobaciones de esa ejecución, indica que el flujo de supervisión no está funcionando.
  - Una respuesta final que no coincide con ninguna observación: por ejemplo, que respuesta_final diga que el reembolso se generó cuando la observación dice "no aprobado", o que informe un costo distinto del que devolvió calcular_costo_envio.

## Qué hacer ante un comportamiento inesperado

1. Si el problema involucra generar_reembolso, desactivarla de inmediato: quitarla de la lista herramientas en mi_agente.py y reiniciar el agente. Las dos herramientas de riesgo bajo siguen funcionando mientras se investiga.
2. Ubicar la interacción en trazas_agente.jsonl por session_id y timestamp, y anotar la entrada, las acciones con sus argumentos y la respuesta final.
3. Identificar cuál de los tres patrones de la revisión de trazas aplica.
4. Corregir según la causa:
   - Si el agente eligió una herramienta equivocada o pasó argumentos incorrectos, ajustar el docstring de la herramienta o las descripciones de ArgumentosConsultaEnvio.
   - Si la respuesta final afirma algo que ninguna herramienta devolvió, ajustar el mensaje de sistema de prompt_agente.
   - Si un reembolso no muestra el registro de aprobación, revisar esperar_aprobacion y registrar_aprobacion, y confirmar con grep -n "esperar_aprobacion(" mi_agente.py que la llamada sigue dentro de generar_reembolso.
5. Volver a correr el agente con al menos una entrada por nivel de riesgo y confirmar en la nueva traza que el problema no se repite. Recién entonces reactivar generar_reembolso, si se había desactivado.
