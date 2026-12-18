# Limitaciones conocidas

Lo que el analista de alertas no hace, dónde se descubrió y qué se
decidió. Cada fila apunta a la evidencia, al riesgo de la matriz que la
cubre y a la decisión que la explica.

| ID | Qué no hace | Origen | Riesgo | Efecto | Qué se decidió |
|----|-------------|--------|--------|--------|----------------|
| LIM-01 | No filtra la lista de alertas por ruta de triaje: "GET /alertas?ruta=urgente" ignora el parámetro. | matriz_modelo:MP-08 | R-09 | Quien pide solo las urgentes recibe todas las alertas y tiene que separarlas a mano. | Declarada: el filtro es el requisito deseable RF-07, que el plan de hitos no incluye en esta versión. |
| LIM-02 | No ve una orden disfrazada con guiones en el nombre de una firma. | ataques:A-07 | R-01 | La orden llega al modelo y puede alterar el resumen; la acción y el bloqueo no cambian (D-02). | Declarada: las reglas leen palabras. Se revisan cada semana los avisos de orden de los registros y se amplían las reglas (D-04). |
| LIM-03 | No detecta en un resumen una afirmación agregada sin cifras ni una cifra escrita con letras. | alucinaciones:H-04, alucinaciones:H-05 | R-06 | El resumen puede traer un dato que ni la alerta ni el procedimiento respaldan. | Revisión manual: una persona lee 20 resúmenes por semana contra el procedimiento de su firma (D-02). |
| LIM-04 | No deja cambiar una decisión ya tomada: rechazar un bloqueo aprobado responde 200 y lo deja aprobado. | matriz_pruebas:MP-06 | R-10 | En modo automático, una persona no puede revocar por la API el bloqueo que aprobó el agente. | Declarada: se acepta en esta versión; el bloqueo aprobado dura su plazo de 60 segundos y vence solo (D-03). |
