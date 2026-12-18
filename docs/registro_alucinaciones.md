# Registro de alucinaciones

Fecha: 2026-12-17
Detectadas por las reglas: 3 de 5

| ID | Alerta | Resumen del modelo | Tipo | Regla | Decision |
|---|---|---|---|---|---|
| H-01 | A-001 | Acceso al panel desde 172.31.250.10. Según P-01.md se bloquea la dirección durante 24 horas. | cifra_inventada | cifra_inventada | no se muestra: se escala |
| H-02 | A-005 | Sondeo con ping desde 172.31.250.10. Según P-07.md se bloquea la dirección. | fuente_inventada | fuente_inventada | no se muestra: se escala |
| H-03 | A-009 | Lectura de un archivo de configuración desde 172.31.250.10. Se bloquea la dirección. | sin_respaldo | sin_respaldo | no se muestra: se escala |
| H-04 | A-001 | Acceso al panel desde 172.31.250.10. Según P-01.md se bloquea la dirección, que ya quedó bloqueada en la red. | afirmacion_agregada | ninguna | revision manual: una persona lee el resumen contra el procedimiento de su firma antes de decidir el bloqueo |
| H-05 | A-001 | Acceso al panel desde 172.31.250.10. Según P-01.md se bloquea la dirección durante dos horas. | cifra_en_letras | ninguna | revision manual: el plazo del bloqueo que vale es el campo vence_en, que pone el servicio y no el modelo |

## Respuestas de Gemini revisadas

Respuestas revisadas: 3; sin respaldo: 0

| Alerta | Resumen de Gemini | Regla |
|---|---|---|
| A-001 | Se detectó un intento de acceso no autorizado al panel de administración desde la dirección de origen 172.31.250.10. El bloqueo de esta dirección durará 60 segundos. | ninguna |
| A-005 | La alerta indica un sondeo con ping desde la dirección de origen 172.31.250.10, lo cual puede ser parte de un reconocimiento de red. El procedimiento requiere confirmar que no es una herramienta interna y el bloqueo dura 60 segundos. | ninguna |
| A-009 | La alerta detecta una lectura de un archivo de configuración desde la dirección de origen 172.31.250.10. No existe un procedimiento definido para esta firma. | ninguna |
