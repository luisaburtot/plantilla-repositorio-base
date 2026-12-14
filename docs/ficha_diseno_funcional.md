# Ficha de Diseño Funcional

## 1. Problema de negocio
El encargado de seguridad de una empresa pequeña ficticia, que además administra la red, revisa a mano las alertas del detector de intrusos.
Hoy abre el registro del detector, busca el procedimiento de cada firma en documentos sueltos y decide por su cuenta si bloquea la dirección de origen; cuando no está en el lugar, las alertas esperan hasta su regreso.
Son unas 40 alertas diarias (estimación), a cerca de 5 minutos cada una, es decir más de 3 horas al día; la mayoría es ruido conocido, las graves se atienden tarde y los bloqueos quedan sin registro de quién los decidió.
Se espera que cada alerta quede clasificada en menos de un minuto, con el procedimiento que respalda la recomendación a la vista, que las graves tengan respuesta aunque él no esté y que ningún bloqueo quede sin registro de quién lo decidió.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: El usuario pide la lista de alertas a un endpoint y recibe, en JSON, las que el detector de intrusos ha escrito sobre el tráfico del laboratorio, incluidas las nuevas, cada una con su firma, su severidad, sus direcciones de origen y destino y la ruta de triaje asignada.
- RF-02: El usuario pide el análisis de una alerta y recibe la gravedad, la acción recomendada y al menos una fuente citada con el nombre del procedimiento.
- RF-03: En modo supervisado, una persona aprueba o rechaza por un endpoint de decisión cada bloqueo recomendado, y sin su aprobación el bloqueo no se aplica.
- RF-04: En modo automático, el servicio decide por sí mismo, sin esperar a una persona, los bloqueos que el procedimiento de la firma autoriza.
- RF-05: Tras una decisión de bloqueo, el bloqueador corta en la red del laboratorio el tráfico de la dirección indicada, con una regla que vence sola.
- RF-06: Con la clave configurada, el servicio redacta el análisis con el modelo real en lugar del simulado.
- RF-07: El usuario filtra la lista de alertas por ruta de triaje.
- RF-08: El servicio recibe también los eventos de Wazuh.
- RF-09: El servicio analiza el tráfico de redes o servidores en producción.
### Requerimientos no funcionales
- RNF-01: El endpoint de análisis responde en menos de 5 segundos en al menos 9 de las 10 alertas de prueba capturadas en el laboratorio, con el modelo simulado.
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
- Modelo: Gemini mediante API, con la clave en el archivo .env; sin clave responde un modelo simulado dentro del servicio.
- Vector store: los Procedimientos de cada firma viven en datos/procedimientos/ y se recuperan por el identificador de la firma; no hace falta un índice vectorial porque la alerta ya trae ese identificador.
- Orquestación: triaje por reglas, filtro de inyección sobre los campos de la alerta, recuperación del procedimiento y generación con citas; la decisión de bloqueo sigue el modo configurado, supervisado con aprobación humana mediante LangGraph o automático dentro de lo que el procedimiento autoriza.
- Exposición: servicio FastAPI con endpoints de salud, alertas, análisis y decisión, que lee las alertas que Suricata escribe en eve.json.
- Empaquetado: imagen Docker del servicio, levantada con Docker Compose; un segundo archivo de composición suma el laboratorio, donde Suricata observa el tráfico entre el Atacante y la Víctima y el Bloqueador aplica con nftables las decisiones de bloqueo, todo en una red aislada.

## 4. Criterios de aceptación
[PENDIENTE: se completa en el Bloque 34]

## 5. Plan de construcción por hitos
[PENDIENTE: se completa en el Bloque 34]
