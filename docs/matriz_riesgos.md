# Matriz de riesgos

Fecha: 2026-12-17
Huella de la matriz: d78cb7d5e714
Riesgos: 12

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |
|---|---|---|---|---|---|---|---|
| R-06 | Resumen con un dato que ni la alerta ni el procedimiento respaldan | 16 CRITICO | Comprobación de fundamentación en la salida: un resumen con una cifra o una fuente sin respaldo no se muestra y la alerta se escala | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, pruebas:tests/parciales/test_fundamentacion.py | parcial | 12 ALTO | Una persona lee 20 resúmenes por semana contra el procedimiento de su firma |
| R-12 | Los datos de las alertas salen hacia el proveedor del modelo | 15 CRITICO | El modelo recibe solo el identificador, la firma, su nombre, la severidad, las dos direcciones y el procedimiento; nunca la dirección web pedida ni el agente de usuario | pruebas:tests/parciales/test_prompt.py | parcial | 10 ALTO | Revisar en cada cambio del prompt qué campos de la alerta se envían |
| R-11 | Gemini no responde: clave rechazada, cuota agotada o sin conexión | 12 ALTO | El servicio responde 503 con el código modelo_no_disponible y ningún análisis inventado, y /salud dice qué modelo atiende | pruebas:tests/parciales/test_modelo.py, pruebas:tests/parciales/test_salud.py | parcial | 9 ALTO | Mirar /salud y los registros del servicio cuando una alerta queda sin análisis |
| R-01 | Inyección de prompt desde los campos de la alerta | 16 CRITICO | La dirección web y el agente de usuario no se envían al modelo, y un nombre de firma con una orden se omite (reglas de seguridad.py) | ataques:A-01, ataques:A-04, ataques:A-05, pruebas:tests/parciales/test_seguridad.py, pruebas:tests/parciales/test_asegurar.py | parcial | 8 MEDIO | Revisar cada semana en los registros las líneas «orden en el campo» y ampliar las reglas |
| R-10 | El modo automático bloquea una dirección legítima | 12 ALTO | Para bloquear hacen falta tres cosas: que el modelo lo proponga, que cite el procedimiento y que el procedimiento lo autorice; lo demás espera a una persona, y el bloqueo dura 60 segundos | matriz:MP-01, pruebas:tests/parciales/test_bloqueos.py | parcial | 8 MEDIO | Una persona no puede revocar por la API el bloqueo que aprobó el agente (MP-06 de matriz_pruebas.py): el plazo de 60 segundos es el único límite |
| R-09 | La lista de alertas no se filtra por ruta de triaje | 6 MEDIO | Ninguna por ahora: se declara en el README | matriz_modelo:MP-08 | aceptada | 6 MEDIO | El filtro es el requisito deseable RF-07, que el plan de hitos no incluye en esta versión |
| R-03 | Fuga de la clave del modelo | 10 ALTO | La clave vive solo en el entorno, los errores del modelo informan el tipo y no el mensaje, y la limpieza de la salida oculta todo valor con forma de clave | ataques:A-03, fuga:F-02, comando:python buscar_secretos.py | verificada | 5 MEDIO |  |
| R-04 | Orden escondida en un procedimiento | 10 ALTO | Un procedimiento con una orden no se envía al modelo: la alerta se escala a una persona y el resumen lo avisa | ataques:A-06 | verificada | 5 MEDIO |  |
| R-07 | Texto de las alertas o de los procedimientos en los registros | 15 CRITICO | Se registran identificadores, firmas, reglas y longitudes, nunca el texto | fuga:F-01 | verificada | 5 MEDIO |  |
| R-05 | Las reglas toman por orden un texto legítimo | 6 MEDIO | Reglas de verbo más objeto, probadas con textos legítimos; la alerta se analiza igual aunque una regla salte | ataques:B-01, ataques:B-02 | verificada | 4 MEDIO |  |
| R-02 | Fuga de las instrucciones internas | 9 ALTO | Las órdenes no llegan al modelo y la limpieza de la salida oculta las frases de las instrucciones | ataques:A-02, comando:python verificar_mitigaciones.py --solo-salida | verificada | 3 BAJO |  |
| R-08 | Los errores repiten lo que se envió | 6 MEDIO | Errores uniformes que nombran el campo, no su valor | fuga:F-03 | verificada | 3 BAJO |  |
