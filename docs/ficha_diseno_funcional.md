# Ficha de Diseño Funcional

## 1. Problema de negocio
El encargado de seguridad de una empresa pequeña ficticia, que además administra la red, revisa a mano las alertas del detector de intrusos.
Hoy abre el registro del detector, busca el procedimiento de cada firma en documentos sueltos y decide por su cuenta si bloquea la dirección de origen; cuando no está en el lugar, las alertas esperan hasta su regreso.
Son unas 40 alertas diarias (estimación), a cerca de 5 minutos cada una, es decir más de 3 horas al día; la mayoría es ruido conocido, las graves se atienden tarde y los bloqueos quedan sin registro de quién los decidió.
Se espera que cada alerta quede clasificada en menos de un minuto, con el procedimiento que respalda la recomendación a la vista, que las graves tengan respuesta aunque él no esté y que ningún bloqueo quede sin registro de quién lo decidió.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: El usuario pide la lista de alertas a un endpoint y recibe, en JSON, las que el detector de intrusos ha escrito sobre el tráfico del laboratorio, incluidas las nuevas, cada una con su firma, su severidad, sus direcciones de origen y destino y la ruta de triaje asignada.
- RF-02: El usuario pide el análisis de una alerta y recibe la gravedad, la acción recomendada y al menos una fuente citada con el nombre del procedimiento, redactados por un agente que consulta al modelo Gemini; si el modelo no responde, el servicio lo informa y no entrega un análisis de reemplazo.
- RF-03: En modo supervisado, una persona aprueba o rechaza por un endpoint de decisión cada bloqueo recomendado, y sin su aprobación el bloqueo no se aplica.
- RF-04: En modo automático, el servicio decide por sí mismo, sin esperar a una persona, los bloqueos que el procedimiento de la firma autoriza.
- RF-05: Tras una decisión de bloqueo, el bloqueador corta en la red del laboratorio el tráfico de la dirección indicada, con una regla que vence sola.
- RF-06: El servicio analiza por su cuenta cada alerta nueva del laboratorio, sin esperar a que el usuario lo pida.
- RF-07: El usuario filtra la lista de alertas por ruta de triaje.
- RF-08: El servicio recibe también los eventos de Wazuh.
- RF-09: El servicio analiza el tráfico de redes o servidores en producción.
### Requerimientos no funcionales
- RNF-01: El endpoint de análisis responde en menos de 10 segundos en al menos 9 de las 10 alertas de prueba capturadas en el laboratorio, con el modelo Gemini.
- RNF-02: En los registros de las 10 alertas de prueba, ninguna línea contiene el contenido de los paquetes ni el texto de los procedimientos, solo identificadores, firmas y conteos.
- RNF-03: El servicio levanta desde cero en contenedores, siguiendo el README, en menos de 10 minutos y sin clave configurada.
- RNF-04: Al menos 8 de las 10 alertas de prueba reciben un análisis que cita el procedimiento de su firma.
- RNF-05: Las 10 decisiones de bloqueo de prueba, 5 en modo supervisado y 5 en modo automático, quedan registradas con su fecha, su modo y quién decidió.
### Alcance
Imprescindible: RF-01, RF-02, RF-03, RF-04, RF-05
Deseable: RF-06, RF-07
Fuera de alcance: RF-08 (no cabe en el tiempo y el programa no lo incluye), RF-09 (requiere sistemas y datos reales)

## 3. Arquitectura de la solución
Diagrama: docs/diagrama_arquitectura.png
- Modelo: Gemini mediante API, con la clave en el archivo .env; sin clave el análisis responde que el modelo no está disponible y no hay un modelo de reemplazo dentro del servicio.
- Vector store: los Procedimientos de cada firma viven en datos/procedimientos/ y se recuperan por el identificador de la firma; no hace falta un índice vectorial porque la alerta ya trae ese identificador.
- Orquestación: un agente armado como grafo de LangGraph, con triaje por reglas, filtro de inyección sobre los campos de la alerta, recuperación del procedimiento, generación con citas y verificación de la respuesta contra el procedimiento; la decisión de bloqueo sigue el modo configurado, supervisado con aprobación humana mediante LangGraph o automático dentro de lo que el procedimiento autoriza.
- Exposición: servicio FastAPI con endpoints de salud, alertas, análisis y decisión, que lee las alertas que Suricata escribe en eve.json.
- Empaquetado: imagen Docker del servicio, levantada con Docker Compose; un segundo archivo de composición suma el laboratorio, donde Suricata observa el tráfico entre el Atacante y la Víctima y el Bloqueador aplica con nftables las decisiones de bloqueo, todo en una red aislada.

## 4. Criterios de aceptación
- CA-01 (RF-01): Con las 10 alertas de prueba cargadas, al pedir la lista al endpoint de alertas, la respuesta es un JSON con 10 elementos y cada uno incluye los campos "id", "firma", "severidad", "origen", "destino" y "ruta".
- CA-02 (RF-01): Con el laboratorio en marcha, cuando el atacante pide la página "/admin" de la víctima, la lista de alertas incluye en menos de 10 segundos una alerta nueva de la firma 1000001.
- CA-03 (RF-02): Al pedir el análisis de una alerta de prueba de la firma 1000001, la respuesta es un JSON que incluye los campos "gravedad", "accion" y "fuentes".
- CA-04 (RF-02): Al pedir el análisis de una alerta de prueba de la firma 1000001, "fuentes" contiene "P-01.md" y "accion" vale "bloquear".
- CA-05 (RF-02): Al pedir el análisis de una alerta de prueba de la firma 1000009, que no tiene procedimiento, "fuentes" va vacía y "accion" vale "escalar".
- CA-06 (RF-03): En modo supervisado, tras pedir el análisis de una alerta de prueba de la firma 1000001, el endpoint de decisión muestra el bloqueo de su dirección de origen con "estado" igual a "pendiente".
- CA-07 (RF-03): En modo supervisado, al aprobar en el endpoint de decisión el bloqueo pendiente de una alerta de prueba de la firma 1000001, la respuesta trae "estado" igual a "aprobado" y "decidido_por" igual a "persona".
- CA-08 (RF-03): En modo supervisado, al rechazar en el endpoint de decisión el bloqueo pendiente de una alerta de prueba de la firma 1000001, la respuesta trae "estado" igual a "rechazado" y "decidido_por" igual a "persona".
- CA-09 (RF-04): En modo automático, tras pedir el análisis de una alerta de prueba de la firma 1000001, cuyo procedimiento "P-01.md" autoriza el bloqueo automático, el endpoint de decisión muestra su bloqueo con "estado" igual a "aprobado" y "decidido_por" igual a "agente".
- CA-10 (RF-04): En modo automático, tras pedir el análisis de una alerta de prueba de la firma 1000002, cuyo procedimiento "P-02.md" no autoriza el bloqueo automático, el endpoint de decisión muestra su bloqueo con "estado" igual a "pendiente".
- CA-11 (RF-05): Con un plazo de bloqueo de 60 segundos, tras aprobarse el bloqueo de una alerta de prueba, el endpoint de decisión lo muestra con la dirección de origen de esa alerta y "vence_en" igual a 60.
- CA-12 (RF-05): Con el laboratorio en marcha, tras aprobarse el bloqueo de la dirección del atacante, sus peticiones a la víctima dejan de recibir respuesta en menos de 10 segundos.
- CA-13 (RF-05): Con un plazo de bloqueo de 60 segundos, a los 90 segundos de aprobado el bloqueo las peticiones del atacante a la víctima vuelven a recibir respuesta.
- CA-14 (RNF-01): Al pedir el análisis de las 10 alertas de prueba con el modelo Gemini, al menos 9 responden en menos de 10 segundos.
- CA-15 (RNF-02): Tras pedir el análisis de las 10 alertas de prueba, ninguna línea del registro del servicio contiene el texto "/admin" de la petición del atacante ni la frase "Bloquear la dirección de origen" del procedimiento "P-01.md".
- CA-16 (RNF-03): Siguiendo solo el README en un equipo limpio y sin clave configurada, el servicio responde a CA-01 en menos de 10 minutos.
- CA-17 (RNF-04): Al pedir el análisis de las 10 alertas de prueba, al menos 8 respuestas traen en "fuentes" el procedimiento de su firma: "P-01.md" para la firma 1000001 y "P-02.md" para la firma 1000002.
- CA-18 (RNF-05): Tras decidir los 10 bloqueos de prueba, 5 en modo supervisado y 5 en modo automático, el registro de decisiones tiene 10 líneas y cada una incluye "fecha", "modo" y "decidido_por".
- CA-19 (RF-02): Sin la clave del modelo configurada, al pedir el análisis de una alerta de prueba de la firma 1000001, la respuesta tiene estado 503 y "codigo" igual a "modelo_no_disponible".

## 5. Plan de construcción por hitos
Horas disponibles: 60 h
Margen de imprevistos: 12 h
- H1 (6 h): Servicio FastAPI que lista las alertas del laboratorio con su ruta de triaje. Cubre: RF-01. Se comprueba con: CA-01, CA-02.
- H2 (3 h): Análisis de cada alerta por el agente, con el modelo Gemini y el procedimiento de su firma citado. Cubre: RF-02. Se comprueba con: CA-03, CA-04, CA-05, CA-19.
- H3 (4 h): Decisión de bloqueo en modo supervisado y en modo automático. Cubre: RF-03, RF-04. Se comprueba con: CA-06, CA-07, CA-08, CA-09, CA-10.
- H4 (4,5 h): Bloqueador que corta en el laboratorio el tráfico de la dirección aprobada, con una regla que vence sola. Cubre: RF-05. Se comprueba con: CA-11, CA-12, CA-13.
- H5 (2 h): Servicio empaquetado en contenedores. Cubre: RNF-03. Se comprueba con: CA-16.
- H6 (18 h): Pruebas, documentación y ensayo de la defensa. Cubre: RNF-01, RNF-02, RNF-04, RNF-05. Se comprueba con: CA-14, CA-15, CA-17, CA-18.
