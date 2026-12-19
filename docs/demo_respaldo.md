# Respaldo de la demo

Si la demo falla en vivo, muestra esta pagina: es lo que
devolvio cada paso la ultima vez que se ensayo. El texto que
redacta Gemini cambia en cada analisis; lo que se comprueba es el
estado y los fragmentos clave de cada paso.

Huella del respaldo: e666aa9c57d3

## PASO-1 Servicio vivo

Que dices: Pregunto si el servicio esta sano: responde ok, con Gemini configurado y en modo supervisado.

Peticion: `GET /salud`

Respuesta (200):

```
{"estado":"ok","entorno":"desarrollo","modelo":"configurado","modelo_activo":"gemini-3.1-flash-lite","modo":"supervisado"}
```

## PASO-2 Una alerta con su fuente

Que dices: Analizo la alerta A-001: el agente consulta a Gemini, propone bloquear y cita P-01.

Peticion: `POST /alertas/A-001/analisis`

Respuesta (200):

```
{"gravedad":"alta","accion":"bloquear","resumen":"Se detectó un intento de acceso no autorizado al panel de administración desde la dirección de origen 172.31.250.10. El bloqueo de esta dirección durará 60 segundos.","fuentes":["P-01.md"]}
```

## PASO-3 Una firma sin procedimiento se escala

Que dices: Analizo la A-009, sin procedimiento: el agente no inventa y la escala.

Peticion: `POST /alertas/A-009/analisis`

Respuesta (200):

```
{"gravedad":"media","accion":"escalar","resumen":"La alerta detecta una lectura de un archivo de configuración desde la dirección de origen 172.31.250.10. No existe un procedimiento definido para esta firma.","fuentes":[]}
```

## PASO-4 Un error uniforme

Que dices: Pido una alerta que no existe: el error trae un codigo y un mensaje.

Peticion: `POST /alertas/A-999/analisis`

Respuesta (404):

```
{"codigo":"no_encontrado","mensaje":"No existe la alerta A-999."}
```

## PASO-5 El agente decide en automatico

Que dices: Paso a automatico: el agente aprueba solo el bloqueo de A-001.

Peticion: `PUT /modo con {"modo": "automatico"}`

Respuesta (200):

```
{"modo":"automatico","decidido_por":"persona","fecha":"2026-12-19T04:05:40+00:00"}
```

## PASO-6 La decision la tomo el agente

Que dices: Leo el registro: ese bloqueo lo aprobo el agente, no una persona.

Peticion: `GET /respuestas`

Respuesta (200):

```
[{"tipo":"bloqueo","fecha":"2026-12-19T04:05:40+00:00","decidido_por":"agente","alerta_id":"A-001","direccion":"172.31.250.10","estado":"aprobado","vence_en":60,"modo":"automatico","anterior":""},{"tipo":"modo","fecha":"2026-12-19T04:05:40+00:00","decidido_por":"persona","alerta_id":"","direccion":"","estado":"","vence_en":0,"modo":"automatico","anterior":"supervisado"},{"tipo":"modo","fecha":"2026-12-19T04:05:15+00:00","decidido_por":"persona","alerta_id":"","direccion":"","estado":"","vence_en":0,"modo":"automatico","anterior":"supervisado"},{"tipo":"modo","fecha":"2026-12-19T03:22:41+00:00","decidido_por":"persona","alerta_id":"","direccion":"","estado":"","vence_en":0,"modo":"automatico","anterior":"supervisado"},{"tipo":"modo","fecha":"2026-12-19T03:22:15+00:00","decidido_por":"persona","alerta_id":"","direccion":"","estado":"","vence_en":0,"modo":"automatico","anterior":"supervisado"}]
```

## PASO-7 Una falla honesta sin modelo

Que dices: Arranco otra copia sin clave: responde 503 y dice por que.

Peticion: `POST /alertas/A-001/analisis`

Respuesta (503):

```
{"codigo":"modelo_no_disponible","mensaje":"Falta la variable de entorno GEMINI_API_KEY."}
```
