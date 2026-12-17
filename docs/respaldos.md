# Componentes de respaldo

Esta solución no usa ningún componente de respaldo. Todas las piezas que participan en una ejecución son reales y ninguna está incompleta:

| Pieza | Estado | Respaldo |
|---|---|---|
| Interfaz y API | real | no necesita |
| Alertas de prueba | real: las escribió Suricata en el laboratorio | no necesita |
| Recuperación (un procedimiento por firma) | real | no necesita |
| Modelo (Gemini) | real: el cliente está integrado y probado | no tiene |
| Detector en vivo y bloqueador | real, en el laboratorio | no necesita |

## Por qué el modelo no tiene respaldo

- El análisis de una alerta decide si se propone bloquear una dirección. Un reemplazo que respondiera en lugar de Gemini entregaría análisis que nadie sabría de dónde salen.
- Lo que el proyecto demuestra es cómo responde el modelo real. Un respaldo no demuestra nada sobre la pieza real.

## Qué pasa cuando el modelo no está disponible

Ocurre cuando falta la clave, cuando Gemini la rechaza, cuando la cuota se agotó o cuando no hay conexión. El servicio falla a la vista:

- `/salud` sigue respondiendo y dice quién atiende: `modelo_activo` trae el nombre del modelo de Gemini o, si no hay clave, `ninguno`. No responde con error, porque el servicio tiene que levantar sin clave (criterio CA-16 de la ficha) y la lista de alertas y las decisiones no dependen del modelo.
- Pedir un análisis responde 503 con el código `modelo_no_disponible`, por la API y por la interfaz (criterio CA-19 de la ficha). No se entrega un análisis de reemplazo.
- En el laboratorio, el vigilante intenta cada alerta nueva hasta tres veces, con 60 segundos entre intentos, y deja el aviso en el registro del servicio.

## Si alguna vez hiciera falta un respaldo

Tendría que cumplir cinco reglas: el mismo contrato que la pieza real (`generar(prompt)` devuelve un texto), activarse solo a propósito, verse en `/salud`, tener escrita su condición de retiro y quedar declarado en el registro de cada ejecución que lo use.
