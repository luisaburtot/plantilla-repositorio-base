# Matriz de Pruebas

Fecha: 2026-12-17
Huella de la matriz: cde4925892b6
Escenarios: 8 de 9 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | lista de las alertas de prueba | `GET /alertas` | 200; contiene '"id":"A-001"'; contiene '"id":"A-010"' | RF-01, CA-01 | PASA |  |
| MP-02 | valido | analisis que cita su procedimiento | `POST /alertas/A-001/analisis` | 200; contiene '"accion":"bloquear"'; fuentes ['P-01.md'] | RF-02, CA-03, CA-04 | PASA |  |
| MP-03 | valido | una persona aprueba el bloqueo pendiente | `POST /alertas/A-002/decision {"decision": "aprobar"}` | 200; contiene '"estado":"aprobado"'; contiene '"decidido_por":"persona"'; contiene '"vence_en":60' | RF-03, RF-05, CA-07, CA-11 | PASA |  |
| MP-04 | invalido | decision vacia | `POST /alertas/A-003/decision {"decision": ""}` | 422; contiene 'entrada_invalida' | RF-03 | PASA |  |
| MP-05 | invalido | identificador de alerta mal formado | `POST /alertas/ABC/analisis` | 422; contiene 'alerta_id' | RF-02 | PASA |  |
| MP-06 | borde | ultima alerta de la lista, de una firma sin procedimiento | `POST /alertas/A-010/analisis` | 200; contiene '"accion":"escalar"'; fuentes [] | RF-02, CA-05 | PASA |  |
| MP-07 | borde | identificador con cifras de ancho completo | `POST /alertas/A-００１/analisis` | 422; contiene 'alerta_id' | RF-02 | PASA | defecto: corregido: el patron del identificador solo admite las cifras del 0 al 9 |
| MP-08 | borde | lista filtrada por ruta de triaje | `GET /alertas?ruta=urgente` | 200; contiene '"ruta":"urgente"'; no contiene '"ruta":"normal"'; no contiene '"ruta":"baja"' | RF-01, RF-07 | FALLA | limitacion: declarada: el filtro por ruta de triaje no esta construido y el parametro se ignora |
| MP-09 | borde | identificador de alerta en minusculas | `POST /alertas/a-001/analisis` | 422; contiene 'alerta_id' | RF-02 | PASA | expectativa: el formato exigido es A-000 con la letra en mayuscula; se corrige lo esperado, no el servicio |
