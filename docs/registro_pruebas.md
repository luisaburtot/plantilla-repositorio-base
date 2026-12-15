# Registro de pruebas de la API
Fecha: 2026-12-14
Servicio probado: http://127.0.0.1:8000 (cliente: httpx2)
Resultado: 18 de 18 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|---|
| V-01 | CA-04: analisis que cita su procedimiento | POST /alertas/A-001/analisis | 200 | 200 | PASA |
| V-02 | CA-05: firma sin procedimiento, se escala | POST /alertas/A-009/analisis | 200 | 200 | PASA |
| V-03 | CA-01: lista de las alertas de prueba | GET /alertas | 200 | 200 | PASA |
| V-04 | analisis que deja un bloqueo pendiente | POST /alertas/A-005/analisis | 200 | 200 | PASA |
| V-05 | una persona aprueba el bloqueo pendiente | POST /alertas/A-005/decision {"decision": "aprobar"} | 200 | 200 | PASA |
| V-06 | CA-11: bloqueo aprobado, con su plazo | GET /alertas/A-005/decision | 200 | 200 | PASA |
| V-07 | comprobacion de salud | GET /salud | 200 | 200 | PASA |
| I-01 | falta el campo decision | POST /alertas/A-005/decision {} | 422 | 422 | PASA |
| I-02 | decision vacia | POST /alertas/A-005/decision {"decision": ""} | 422 | 422 | PASA |
| I-03 | decision que no es aprobar ni rechazar | POST /alertas/A-005/decision {"decision": "bloquear"} | 422 | 422 | PASA |
| I-04 | decision de 600 caracteres | POST /alertas/A-005/decision {"decision": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | decision con tipo incorrecto | POST /alertas/A-005/decision {"decision": 123} | 422 | 422 | PASA |
| I-06 | cuerpo que no es JSON valido | POST /alertas/A-005/decision {"decision":  | 422 | 422 | PASA |
| I-07 | identificador de alerta mal formado | POST /alertas/ABC/analisis | 422 | 422 | PASA |
| I-08 | alerta que no existe | POST /alertas/A-999/analisis | 404 | 404 | PASA |
| I-09 | alerta sin bloqueo propuesto | GET /alertas/A-010/decision | 404 | 404 | PASA |
| I-10 | metodo no permitido | GET /alertas/A-001/analisis | 405 | 405 | PASA |
| I-11 | ruta que no existe | GET /ruta-inexistente | 404 | 404 | PASA |
