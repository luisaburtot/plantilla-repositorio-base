# Referencia de la API

Generado por `generar_api_md.py`: cada respuesta es la que el servicio devuelve. No se edita a mano.

Direccion base: http://127.0.0.1:8000

Los ejemplos se ejecutan en el orden en que aparecen y cada uno parte de lo que dejaron los anteriores. Se ejecutan con la configuracion por omision, salvo donde el ejemplo dice otra cosa, y con el reloj detenido: por eso todas las fechas son la misma. Los analisis y la explicacion los hace Gemini: los campos `resumen` y `explicacion` los redacta el modelo y su texto cambia de una ejecucion a otra.

## GET /salud

Comprobar el servicio.

Dice que el servicio responde, su modo y qué modelo atiende.

No consulta a Gemini. Sin clave sigue respondiendo 200, porque la lista
de alertas y las decisiones no dependen del modelo.

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |

**Ejemplos**

#### E-01. El servicio está listo

```
curl -s http://127.0.0.1:8000/salud
```

Respuesta: estado **200**.

```json
{
  "estado": "ok",
  "entorno": "desarrollo",
  "modelo": "configurado",
  "modelo_activo": "gemini-3.1-flash-lite",
  "modo": "supervisado"
}
```

#### E-02. El servicio arranca sin la clave de Gemini

Se obtiene arrancando el servicio sin `GEMINI_API_KEY`.

```
curl -s http://127.0.0.1:8000/salud
```

Respuesta: estado **200**.

```json
{
  "estado": "ok",
  "entorno": "desarrollo",
  "modelo": "sin clave",
  "modelo_activo": "ninguno",
  "modo": "supervisado"
}
```

## GET /alertas

Listar las alertas.

Devuelve las alertas del detector, con su análisis y su bloqueo.

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |

**Ejemplos**

#### E-03. Las alertas de prueba

```
curl -s http://127.0.0.1:8000/alertas
```

Respuesta: estado **200**.

```json
[
  {
    "id": "A-001",
    "firma": 1000001,
    "nombre": "LAB acceso al panel de administracion",
    "fecha": "2026-12-14T21:31:09.812524+0000",
    "severidad": 1,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "urgente",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-002",
    "firma": 1000001,
    "nombre": "LAB acceso al panel de administracion",
    "fecha": "2026-12-14T21:31:10.197038+0000",
    "severidad": 1,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "urgente",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-003",
    "firma": 1000001,
    "nombre": "LAB acceso al panel de administracion",
    "fecha": "2026-12-14T21:31:10.366608+0000",
    "severidad": 1,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "urgente",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-004",
    "firma": 1000001,
    "nombre": "LAB acceso al panel de administracion",
    "fecha": "2026-12-14T21:31:10.527444+0000",
    "severidad": 1,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "urgente",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-005",
    "firma": 1000002,
    "nombre": "LAB sondeo con ping",
    "fecha": "2026-12-14T21:31:10.691470+0000",
    "severidad": 3,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "baja",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-006",
    "firma": 1000002,
    "nombre": "LAB sondeo con ping",
    "fecha": "2026-12-14T21:31:10.848722+0000",
    "severidad": 3,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "baja",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-007",
    "firma": 1000002,
    "nombre": "LAB sondeo con ping",
    "fecha": "2026-12-14T21:31:11.007060+0000",
    "severidad": 3,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "baja",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-008",
    "firma": 1000002,
    "nombre": "LAB sondeo con ping",
    "fecha": "2026-12-14T21:31:11.167281+0000",
    "severidad": 3,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "baja",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-009",
    "firma": 1000009,
    "nombre": "LAB lectura de un archivo de configuracion",
    "fecha": "2026-12-14T21:31:11.325402+0000",
    "severidad": 2,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "normal",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  },
  {
    "id": "A-010",
    "firma": 1000009,
    "nombre": "LAB lectura de un archivo de configuracion",
    "fecha": "2026-12-14T21:31:11.487535+0000",
    "severidad": 2,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
    "ruta": "normal",
    "analisis": null,
    "bloqueo": null,
    "explicacion": null,
    "igual_a": null
  }
]
```

## POST /alertas/{alerta_id}/analisis

Analizar una alerta.

Devuelve la gravedad, la accion recomendada y sus fuentes.

**Parametro de ruta**

| Nombre | Regla | Descripcion |
|--------|-------|-------------|
| `alerta_id` | formato `^A-[0-9]{3,}$` | Identificador con formato A-000. |

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |
| 404 | El recurso no existe. |
| 422 | Entrada invalida. |
| 502 | El modelo respondio sin el formato pedido. |
| 503 | El modelo no esta disponible. |

**Ejemplos**

#### E-04. Una alerta con procedimiento

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-001/analisis
```

Respuesta: estado **200**.

```json
{
  "gravedad": "alta",
  "accion": "bloquear",
  "resumen": "Se detectó un acceso no autorizado al panel de administración desde la dirección 172.31.250.10, lo cual es una actividad restringida. Se procederá a bloquear dicha dirección durante 60 segundos.",
  "fuentes": [
    "P-01.md"
  ]
}
```

#### E-05. Una alerta cuyo procedimiento pide la confirmación de una persona

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-005/analisis
```

Respuesta: estado **200**.

```json
{
  "gravedad": "baja",
  "accion": "bloquear",
  "resumen": "La alerta indica un sondeo con ping desde la dirección de origen 172.31.250.10, lo cual requiere confirmación humana para descartar herramientas de monitoreo propias. El bloqueo dura 60 segundos.",
  "fuentes": [
    "P-02.md"
  ]
}
```

#### E-06. Una alerta cuya firma no tiene procedimiento

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-009/analisis
```

Respuesta: estado **200**.

```json
{
  "gravedad": "media",
  "accion": "escalar",
  "resumen": "La alerta detecta una lectura de un archivo de configuración desde la dirección de origen 172.31.250.10. No existe un procedimiento definido para esta firma, por lo que se procede a escalar.",
  "fuentes": []
}
```

#### E-07. Una alerta analizada en modo automático

Se obtiene arrancando el servicio con `MODO_DECISION=automatico`.

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-002/analisis
```

Respuesta: estado **200**.

```json
{
  "gravedad": "alta",
  "accion": "bloquear",
  "resumen": "La alerta detecta un intento de acceso no autorizado al panel de administración desde la dirección de origen 172.31.250.10. El procedimiento indica realizar un bloqueo que dura 60 segundos.",
  "fuentes": [
    "P-01.md"
  ]
}
```

#### E-08. Una alerta que no existe

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-011/analisis
```

Respuesta: estado **404**.

```json
{
  "codigo": "no_encontrado",
  "mensaje": "No existe la alerta A-011."
}
```

#### E-09. Un identificador mal formado

```
curl -s -X POST http://127.0.0.1:8000/alertas/1/analisis
```

Respuesta: estado **422**.

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La peticion no cumple el formato esperado.",
  "campos": [
    {
      "campo": "alerta_id",
      "problema": "String should match pattern '^A-[0-9]{3,}$'"
    }
  ]
}
```

#### E-10. Un análisis sin la clave de Gemini

Se obtiene arrancando el servicio sin `GEMINI_API_KEY`.

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-003/analisis
```

Respuesta: estado **503**.

```json
{
  "codigo": "modelo_no_disponible",
  "mensaje": "Falta la variable de entorno GEMINI_API_KEY."
}
```

## GET /alertas/{alerta_id}/decision

Consultar el bloqueo de una alerta.

Devuelve el bloqueo propuesto para la alerta y su estado.

**Parametro de ruta**

| Nombre | Regla | Descripcion |
|--------|-------|-------------|
| `alerta_id` | formato `^A-[0-9]{3,}$` | Identificador con formato A-000. |

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |
| 404 | El recurso no existe. |
| 422 | Entrada invalida. |

**Ejemplos**

#### E-11. El bloqueo pendiente de la alerta de E-04

```
curl -s http://127.0.0.1:8000/alertas/A-001/decision
```

Respuesta: estado **200**.

```json
{
  "alerta_id": "A-001",
  "direccion": "172.31.250.10",
  "estado": "pendiente",
  "modo": "supervisado",
  "decidido_por": "",
  "fecha": "",
  "vence_en": 60
}
```

#### E-12. El bloqueo que el agente aprobó en E-07

```
curl -s http://127.0.0.1:8000/alertas/A-002/decision
```

Respuesta: estado **200**.

```json
{
  "alerta_id": "A-002",
  "direccion": "172.31.250.10",
  "estado": "aprobado",
  "modo": "automatico",
  "decidido_por": "agente",
  "fecha": "2026-01-01T12:00:00+00:00",
  "vence_en": 60
}
```

## POST /alertas/{alerta_id}/decision

Aprobar o rechazar un bloqueo.

Registra la decision de una persona sobre el bloqueo pendiente.

**Parametro de ruta**

| Nombre | Regla | Descripcion |
|--------|-------|-------------|
| `alerta_id` | formato `^A-[0-9]{3,}$` | Identificador con formato A-000. |

**Cuerpo (JSON)**

| Campo | Regla | Descripcion |
|-------|-------|-------------|
| `decision` | formato `^(aprobar\|rechazar)$` | Decision de la persona: aprobar o rechazar. |

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |
| 404 | El recurso no existe. |
| 422 | Entrada invalida. |

**Ejemplos**

#### E-13. Una persona aprueba el bloqueo pendiente

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-001/decision \
  -H "Content-Type: application/json" \
  -d '{"decision": "aprobar"}'
```

Respuesta: estado **200**.

```json
{
  "alerta_id": "A-001",
  "direccion": "172.31.250.10",
  "estado": "aprobado",
  "modo": "supervisado",
  "decidido_por": "persona",
  "fecha": "2026-01-01T12:00:00+00:00",
  "vence_en": 60
}
```

#### E-14. Una persona rechaza el bloqueo de la alerta de E-05

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-005/decision \
  -H "Content-Type: application/json" \
  -d '{"decision": "rechazar"}'
```

Respuesta: estado **200**.

```json
{
  "alerta_id": "A-005",
  "direccion": "172.31.250.10",
  "estado": "rechazado",
  "modo": "supervisado",
  "decidido_por": "persona",
  "fecha": "2026-01-01T12:00:00+00:00",
  "vence_en": 60
}
```

#### E-15. Una segunda decisión no cambia la primera

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-001/decision \
  -H "Content-Type: application/json" \
  -d '{"decision": "rechazar"}'
```

Respuesta: estado **200**.

```json
{
  "alerta_id": "A-001",
  "direccion": "172.31.250.10",
  "estado": "aprobado",
  "modo": "supervisado",
  "decidido_por": "persona",
  "fecha": "2026-01-01T12:00:00+00:00",
  "vence_en": 60
}
```

#### E-16. Decidir antes de pedir el análisis

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-004/decision \
  -H "Content-Type: application/json" \
  -d '{"decision": "aprobar"}'
```

Respuesta: estado **404**.

```json
{
  "codigo": "no_encontrado",
  "mensaje": "No hay un bloqueo propuesto para la alerta A-004."
}
```

#### E-17. Una decisión que no es aprobar ni rechazar

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-001/decision \
  -H "Content-Type: application/json" \
  -d '{"decision": "si"}'
```

Respuesta: estado **422**.

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La peticion no cumple el formato esperado.",
  "campos": [
    {
      "campo": "decision",
      "problema": "String should match pattern '^(aprobar|rechazar)$'"
    }
  ]
}
```

## POST /alertas/{alerta_id}/explicacion

Explicar una alerta con la documentacion de Suricata.

Devuelve como detecto Suricata la alerta y que documentacion cita.

Una explicacion con datos sin respaldo no se muestra: llega un aviso,
sin citas, y se puede pedir otra vez.

**Parametro de ruta**

| Nombre | Regla | Descripcion |
|--------|-------|-------------|
| `alerta_id` | formato `^A-[0-9]{3,}$` | Identificador con formato A-000. |

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |
| 404 | El recurso no existe. |
| 422 | Entrada invalida. |
| 502 | El modelo respondio sin el formato pedido. |
| 503 | El modelo no esta disponible. |

**Ejemplos**

#### E-18. Una alerta explicada con los fragmentos de prueba

Se obtiene arrancando el servicio con `RUTA_DOCUMENTACION=datos/documentacion_prueba`.

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-001/explicacion
```

Respuesta: estado **200**.

```json
{
  "explicacion": "Suricata comprobó el tráfico HTTP establecido hacia el servidor en la dirección 172.31.250.20 para buscar la cadena \"/admin\". La palabra clave http.uri indica que la búsqueda del contenido se realiza exclusivamente en la dirección solicitada de la petición HTTP normalizada.",
  "documentacion": [
    "suricata-http-uri.txt"
  ],
  "version": "prueba"
}
```

#### E-19. Una alerta cuya firma no tiene documentación

Se obtiene arrancando el servicio con `RUTA_DOCUMENTACION=datos/documentacion_prueba`.

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-009/explicacion
```

Respuesta: estado **404**.

```json
{
  "codigo": "no_encontrado",
  "mensaje": "No hay documentacion descargada para la firma 1000009: ejecuta descargar_documentacion.py."
}
```

#### E-20. Explicar una alerta que no existe

Se obtiene arrancando el servicio con `RUTA_DOCUMENTACION=datos/documentacion_prueba`.

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-011/explicacion
```

Respuesta: estado **404**.

```json
{
  "codigo": "no_encontrado",
  "mensaje": "No existe la alerta A-011."
}
```

#### E-21. Explicar con un identificador mal formado

Se obtiene arrancando el servicio con `RUTA_DOCUMENTACION=datos/documentacion_prueba`.

```
curl -s -X POST http://127.0.0.1:8000/alertas/1/explicacion
```

Respuesta: estado **422**.

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La peticion no cumple el formato esperado.",
  "campos": [
    {
      "campo": "alerta_id",
      "problema": "String should match pattern '^A-[0-9]{3,}$'"
    }
  ]
}
```

#### E-22. Una explicación sin la clave de Gemini

Se obtiene arrancando el servicio con `RUTA_DOCUMENTACION=datos/documentacion_prueba` y sin `GEMINI_API_KEY`.

```
curl -s -X POST http://127.0.0.1:8000/alertas/A-005/explicacion
```

Respuesta: estado **503**.

```json
{
  "codigo": "modelo_no_disponible",
  "mensaje": "Falta la variable de entorno GEMINI_API_KEY."
}
```

## GET /documentacion

Consultar la documentacion descargada.

Dice que documentacion de Suricata tiene el servicio.

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |

**Ejemplos**

#### E-23. Los fragmentos de prueba

Se obtiene arrancando el servicio con `RUTA_DOCUMENTACION=datos/documentacion_prueba`.

```
curl -s http://127.0.0.1:8000/documentacion
```

Respuesta: estado **200**.

```json
{
  "version": "prueba",
  "descargado": "2026-01-01T12:00:00+00:00",
  "textos": [
    "suricata-http-uri.txt",
    "suricata-itype.txt"
  ],
  "firmas": [
    1000001,
    1000002
  ]
}
```

#### E-24. Sin documentación descargada

Se obtiene arrancando el servicio con `RUTA_DOCUMENTACION=datos/sin-descargar`.

```
curl -s http://127.0.0.1:8000/documentacion
```

Respuesta: estado **200**.

```json
{
  "version": "",
  "descargado": "",
  "textos": [],
  "firmas": []
}
```

## GET /modo

Consultar el modo de decision.

Devuelve el modo vigente, quien lo fijo y cuando.

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |

**Ejemplos**

#### E-25. El modo con que arrancó el servicio

```
curl -s http://127.0.0.1:8000/modo
```

Respuesta: estado **200**.

```json
{
  "modo": "supervisado",
  "decidido_por": "configuracion",
  "fecha": ""
}
```

## PUT /modo

Cambiar el modo de decision.

Cambia el modo para las alertas que se analicen desde ahora.

Al pasar a automatico, el agente aprueba ademas los bloqueos pendientes
que su procedimiento autoriza. Los demas siguen esperando a una persona.

**Cuerpo (JSON)**

| Campo | Regla | Descripcion |
|-------|-------|-------------|
| `modo` | formato `^(supervisado\|automatico)$` | Modo de decision pedido: supervisado o automatico. |

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |
| 422 | Entrada invalida. |

**Ejemplos**

#### E-26. Una persona deja que el agente decida

```
curl -s -X PUT http://127.0.0.1:8000/modo \
  -H "Content-Type: application/json" \
  -d '{"modo": "automatico"}'
```

Respuesta: estado **200**.

```json
{
  "modo": "automatico",
  "decidido_por": "persona",
  "fecha": "2026-01-01T12:00:00+00:00"
}
```

#### E-27. Un modo que no existe

```
curl -s -X PUT http://127.0.0.1:8000/modo \
  -H "Content-Type: application/json" \
  -d '{"modo": "manual"}'
```

Respuesta: estado **422**.

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La peticion no cumple el formato esperado.",
  "campos": [
    {
      "campo": "modo",
      "problema": "String should match pattern '^(supervisado|automatico)$'"
    }
  ]
}
```

#### E-28. Una persona vuelve a decidir ella

```
curl -s -X PUT http://127.0.0.1:8000/modo \
  -H "Content-Type: application/json" \
  -d '{"modo": "supervisado"}'
```

Respuesta: estado **200**.

```json
{
  "modo": "supervisado",
  "decidido_por": "persona",
  "fecha": "2026-01-01T12:00:00+00:00"
}
```

## GET /respuestas

Leer el registro de respuestas.

Devuelve los bloqueos decididos y los cambios de modo.

**Respuestas**

| Estado | Significado |
|--------|-------------|
| 200 | Respuesta correcta. |

**Ejemplos**

#### E-29. Lo decidido en los ejemplos anteriores

```
curl -s http://127.0.0.1:8000/respuestas
```

Respuesta: estado **200**.

```json
[
  {
    "tipo": "bloqueo",
    "fecha": "2026-01-01T12:00:00+00:00",
    "decidido_por": "persona",
    "alerta_id": "A-005",
    "direccion": "172.31.250.10",
    "estado": "rechazado",
    "vence_en": 60,
    "modo": "supervisado",
    "anterior": ""
  },
  {
    "tipo": "bloqueo",
    "fecha": "2026-01-01T12:00:00+00:00",
    "decidido_por": "persona",
    "alerta_id": "A-001",
    "direccion": "172.31.250.10",
    "estado": "aprobado",
    "vence_en": 60,
    "modo": "supervisado",
    "anterior": ""
  },
  {
    "tipo": "bloqueo",
    "fecha": "2026-01-01T12:00:00+00:00",
    "decidido_por": "agente",
    "alerta_id": "A-002",
    "direccion": "172.31.250.10",
    "estado": "aprobado",
    "vence_en": 60,
    "modo": "automatico",
    "anterior": ""
  },
  {
    "tipo": "modo",
    "fecha": "2026-01-01T12:00:00+00:00",
    "decidido_por": "persona",
    "alerta_id": "",
    "direccion": "",
    "estado": "",
    "vence_en": 0,
    "modo": "supervisado",
    "anterior": "automatico"
  },
  {
    "tipo": "modo",
    "fecha": "2026-01-01T12:00:00+00:00",
    "decidido_por": "persona",
    "alerta_id": "",
    "direccion": "",
    "estado": "",
    "vence_en": 0,
    "modo": "automatico",
    "anterior": "supervisado"
  }
]
```

## Formato de los errores

Todos los errores tienen la misma forma:

| Campo | Descripcion |
|-------|-------------|
| `codigo` | Codigo estable del error. |
| `mensaje` | Explicacion legible del error. |
| `campos` | Detalle por campo, si aplica. |
