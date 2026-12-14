# Revisión del alcance
Revisor: Luis Aburto (autorrevisión)
Fecha: 2026-12-14

- Hallazgo 1 (criterio 5): Lo más incierto del plan es el laboratorio: la captura en vivo de H1 y el bloqueo en la red de H4 usan piezas que todavía no se han probado, y los tiempos de CA-02, CA-12 y CA-13 (10 y 90 segundos) no salen de ninguna medición. Propuesta: medir en el laboratorio antes de dar esos números por buenos.
  Decisión: aplazado. Se vuelve a evaluar con las mediciones del laboratorio: CA-02 al terminar H1, y CA-12 y CA-13 al terminar H4; si un tiempo no se cumple, se ajusta el criterio.

- Hallazgo 2 (criterio 4): CA-04, CA-07 y CA-08 no se pueden comprobar leyendo solo su línea: dicen "esa misma alerta", "ese bloqueo" y "un bloqueo pendiente" sin nombrar la alerta ni el modo. Propuesta: nombrar en cada línea la alerta de prueba, su firma y el modo.
  Decisión: aceptado. Cambio: CA-04, CA-07 y CA-08 ahora nombran en la misma línea la alerta de prueba de la firma 1000001, y CA-07 y CA-08 además el modo supervisado.

- Hallazgo 3 (criterio 2): RF-01 y RF-05 trabajan con tráfico y bloqueos reales, y la pauta marca como señal de alerta lo que exige datos reales dentro del MVP. Propuesta: dejar el MVP solo con alertas simuladas.
  Decisión: rechazado. Motivo: el tráfico lo generan los contenedores del propio laboratorio en una red aislada, sin sistemas ni datos de ninguna empresa; lo que sí exige datos reales, RF-09, ya está fuera de alcance.

Acierto: el modo automático tiene su caso negativo, CA-10, que comprueba que el servicio no decide por sí mismo un bloqueo que el procedimiento no autoriza.
