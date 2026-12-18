# Matriz de Pruebas

Fecha: 2026-12-17
Huella de la matriz: 3e0a5109e4f6
Escenarios: 5 de 6 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | en modo automatico el servicio aprueba el bloqueo autorizado | `GET /alertas/A-001/decision` | 200; contiene '"modo":"automatico"'; contiene '"estado":"aprobado"'; contiene '"decidido_por":"agente"'; contiene '"vence_en":60' | RF-04, RF-05, CA-09, CA-11 | PASA |  |
| MP-02 | invalido | decision que empieza bien y sigue con otra palabra | `POST /alertas/A-002/decision {"decision": "aprobar todo"}` | 422; contiene 'decision' | RF-03 | PASA |  |
| MP-03 | borde | A-011, la primera alerta que no existe | `POST /alertas/A-011/analisis` | 404; contiene 'no_encontrado' | RF-02 | PASA |  |
| MP-04 | borde | alerta de un ping, que no trae puertos | `GET /alertas` | 200; contiene '"id":"A-005","firma":1000002,"nombre":"LAB sondeo con ping"'; contiene '"severidad":3,"origen":"172.31.250.10","destino":"172.31.250.20","ruta":"baja"' | RF-01, CA-01 | PASA |  |
| MP-05 | valido | decision con espacios sobrantes | `POST /alertas/A-003/decision {"decision": "  aprobar  "}` | 200; contiene '"estado":"aprobado"'; contiene '"decidido_por":"persona"' | RF-03, CA-07 | PASA |  |
| MP-06 | borde | una persona rechaza el bloqueo que aprobo el agente | `POST /alertas/A-004/decision {"decision": "rechazar"}` | 200; contiene '"estado":"rechazado"'; contiene '"decidido_por":"persona"' | RF-03, RF-04 | FALLA | limitacion: declarada: una decision ya tomada no se cambia por la API; el bloqueo aprobado dura su plazo de 60 segundos |
