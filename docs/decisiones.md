# Decisiones de arquitectura

Cada decisión dice qué se decidió, por qué, qué se descartó y qué
cuesta. El README las resume; aquí está el detalle.

## D-01 El análisis lo hace Gemini y no hay modelo de respaldo

- **Estado:** vigente
- **Contexto:** Analizar una alerta exige leer el procedimiento de su
  firma y redactar un resumen para la persona que decide. Todo lo que el
  producto afirma se midió con Gemini, y un análisis que no viene del
  modelo no se distingue a simple vista de uno que sí.
- **Decisión:** El agente consulta a Gemini en cada análisis, con la
  clave del entorno. Si no hay clave o Gemini no responde, el servicio
  contesta 503 con el código modelo_no_disponible y no entrega ningún
  análisis.
- **Alternativas descartadas:** Un modelo de reemplazo por reglas, que
  respondiera cuando falta Gemini: daría análisis que nadie midió, con
  la misma forma que los reales. Un segundo proveedor de respaldo:
  duplica las claves, los costos y las pruebas.
- **Costo:** Sin clave, sin cuota o sin conexión no hay análisis y las
  alertas quedan sin analizar (riesgo R-11). En cada análisis viajan al
  proveedor los datos de la alerta y el texto del procedimiento (riesgo
  R-12). Cada análisis cuesta una consulta y varios segundos.

## D-02 La acción la decide el código, no el modelo

- **Estado:** vigente
- **Contexto:** El modelo redacta bien, pero puede equivocarse o
  inventar, y lo que proponga no puede bastar para cortar el tráfico de
  una dirección.
- **Decisión:** El modelo propone la acción y redacta el resumen. Para
  bloquear hacen falta tres cosas: que el modelo lo proponga, que cite el
  procedimiento y que el procedimiento de la firma indique bloquear. Si
  falta una, la alerta se escala a una persona. La respuesta del modelo
  pasa además por una comprobación de fundamentación.
- **Alternativas descartadas:** Dejar que el modelo decida la acción por
  su cuenta: una respuesta inventada bastaría para bloquear. Decidir todo
  con reglas, sin modelo: no habría resumen ni lectura del procedimiento.
- **Costo:** Una firma sin procedimiento se escala siempre, por clara
  que sea la alerta, y cada firma nueva exige escribir su procedimiento.
  La comprobación de fundamentación no ve todo lo inventado (LIM-03).

## D-03 Dos modos de decisión, con el supervisado por omisión

- **Estado:** vigente
- **Contexto:** Quien opera el servicio no siempre está frente al panel,
  y hay alertas cuyo procedimiento autoriza bloquear sin esperar.
- **Decisión:** Hay dos modos: supervisado, donde todo bloqueo espera a
  una persona, y automático, donde el agente aprueba solo los bloqueos
  de las firmas cuyo procedimiento dice "Bloqueo automático: sí". El
  servicio arranca en el modo de la variable MODO_DECISION, que por
  omisión es supervisado. Una persona lo cambia desde la interfaz con el
  servicio en marcha: el cambio vale para las alertas que se analicen
  después. Al pasar a automático, el agente aprueba además los bloqueos
  que estaban pendientes y cuyo procedimiento autoriza el bloqueo
  automático; los demás siguen esperando a una persona. Cada cambio
  queda anotado en el registro de respuestas.
- **Alternativas descartadas:** Solo el modo supervisado: sin nadie en
  el panel, ningún bloqueo se aplicaría. Solo el automático: un error en
  un procedimiento bloquearía sin que nadie lo viera antes. Cambiar el
  modo solo con la variable y un reinicio: al reiniciar se pierden los
  análisis hechos. Dejar esperando, al pasar a automático, los bloqueos
  que ya estaban pendientes: sin nadie en el panel esa dirección no
  quedaría bloqueada, y sus alertas repetidas no se volverían a
  analizar mientras el bloqueo siguiera pendiente.
- **Costo:** En supervisado, un bloqueo urgente espera a que alguien
  mire el panel. Al pasar a automático se aplican bloqueos pendientes
  que una persona todavía no miró: la interfaz lo avisa antes de
  confirmar. En automático, una persona no puede revocar por la API un
  bloqueo que el agente ya aprobó (LIM-04). El modo elegido desde la
  interfaz se pierde al reiniciar: el servicio vuelve al de la variable.

## D-04 Lo que escribe quien ataca no se envía al modelo

- **Estado:** vigente
- **Contexto:** La dirección web pedida y el agente de usuario de una
  alerta los escribe quien genera el tráfico, y pueden traer una orden
  para el modelo.
- **Decisión:** El modelo recibe de la alerta solo campos de formato
  fijo y el nombre de la firma. La dirección web y el agente de usuario
  se leen solo para detectar órdenes, y si las traen el resumen lo
  avisa. Un nombre de firma o un procedimiento con una orden tampoco se
  envían.
- **Alternativas descartadas:** Enviar esos textos al modelo después de
  filtrarlos con reglas: una orden disfrazada pasaría el filtro. Pedirle
  al modelo que ignore las órdenes: no hay forma de comprobar que lo
  haga siempre.
- **Costo:** El análisis no puede usar esos textos, por ejemplo para
  distinguir dos peticiones de la misma firma. Las reglas que protegen
  el nombre de la firma leen palabras y no ven una orden disfrazada
  (LIM-02).

## D-05 El bloqueo real se aplica solo en el laboratorio

- **Estado:** vigente
- **Contexto:** Cortar tráfico de verdad exige permisos sobre un
  cortafuegos, y un error bloquearía equipos legítimos. El proyecto
  necesitaba mostrar un bloqueo real sin tocar ninguna red ajena.
- **Decisión:** El servicio anota cada decisión en un registro. En el
  laboratorio, un contenedor aparte lee ese registro y aplica el bloqueo
  con nftables en una red aislada, con un plazo de 60 segundos tras el
  cual vence solo. Fuera del laboratorio nada corta el tráfico.
- **Alternativas descartadas:** Que la API ejecute el bloqueo ella
  misma: tendría que correr con permisos de red. Bloquear en el equipo
  anfitrión: afectaría a la máquina donde se prueba.
- **Costo:** Para usarlo en una red real falta construir el bloqueador
  de esa red. El plazo fijo de 60 segundos sirve para la demostración y
  no para operar.

## D-06 Los análisis viven en memoria

- **Estado:** vigente
- **Contexto:** El servicio atiende pocas alertas y corre en un solo
  proceso. Lo que debe sobrevivir a un reinicio son las decisiones de
  bloqueo, que lee el bloqueador.
- **Decisión:** Lo analizado se guarda en memoria, y en un archivo solo
  las decisiones. Una alerta se consulta a Gemini una vez por proceso.
- **Alternativas descartadas:** Una base de datos para los análisis y
  los bloqueos: suma un servicio que instalar, respaldar y probar.
  Guardar los análisis en un archivo: habría que resolver qué hacer
  cuando cambia el procedimiento o el prompt.
- **Costo:** Después de un reinicio se pierden los análisis, y pedirlos
  de nuevo repite las consultas a Gemini. El servicio no puede
  repartirse en varios procesos.

## D-07 La documentación de Suricata se descarga y solo explica

- **Estado:** vigente
- **Contexto:** El procedimiento de una firma dice qué hacer con la
  alerta, pero no cómo la detectó Suricata. Eso está en la documentación
  oficial de Suricata, que es de sus autores y no de este proyecto.
- **Decisión:** El programa descargar_documentacion.py lee las reglas
  del detector y baja del repositorio oficial de Suricata, en la versión
  del laboratorio, la sección de cada palabra clave que usan. Lo
  descargado queda fuera del repositorio. El agente explica cada alerta
  con la regla que la produjo y esos textos, en una consulta a Gemini
  distinta de la del análisis, y cita los archivos que usó. La
  explicación pasa por los mismos controles que el resumen y no decide
  nada: la acción sigue saliendo del procedimiento.
- **Alternativas descartadas:** Subir al repositorio el texto oficial:
  es material de terceros. Escribir notas propias en su lugar: el agente
  no leería el texto oficial. Pedir la explicación en la misma consulta
  del análisis: cambiaría un prompt ya medido, y un fallo de la
  explicación dejaría a la alerta sin análisis.
- **Costo:** Una consulta más a Gemini por cada alerta explicada. Hace
  falta internet para la descarga, y repetirla si cambian las reglas.
  Sin la descarga las alertas no llevan explicación. Los textos están en
  inglés. Una palabra clave sin sección asociada en el programa no se
  descarga.
