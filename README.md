# Analista de alertas

Proyecto final de la Especialización en Desarrollo con IA Generativa (Accenture).

Servicio que lista las alertas de un detector de intrusos (Suricata) y las
entrega a un agente de IA. El agente consulta a Gemini con el procedimiento
de la firma, cita el procedimiento que respalda su análisis y lleva la
decisión de bloqueo de la dirección de origen: en modo supervisado la aprueba
una persona y en modo automático la toma el agente, cuando el procedimiento
lo autoriza. Con el laboratorio, las alertas llegan en vivo y el bloqueo se
aplica con nftables. Trae una interfaz web para operarlo. Las alertas de
prueba se capturaron en el laboratorio y los procedimientos son de ejemplo.

El agente también explica cómo detectó Suricata cada alerta: lee la regla
que la produjo y la documentación oficial de Suricata, que se descarga
aparte. La explicación no decide nada: la acción sale solo del
procedimiento. Desde la interfaz se elige quién decide los bloqueos, el
agente o una persona, con el servicio en marcha.

La API tiene diez operaciones:

- `GET /salud`: dice si el servicio está en pie, si hay clave y qué modelo
  atiende los análisis.
- `GET /alertas`: lista las alertas, cada una con su análisis y su bloqueo
  si ya los tiene.
- `POST /alertas/{alerta_id}/analisis`: entrega la alerta al agente y
  devuelve su análisis, con la gravedad, la acción, el resumen y las
  fuentes.
- `GET /alertas/{alerta_id}/decision`: consulta el bloqueo propuesto para la
  alerta.
- `POST /alertas/{alerta_id}/decision`: aprueba o rechaza ese bloqueo, con
  el cuerpo `{"decision": "aprobar"}` o `{"decision": "rechazar"}`.
- `POST /alertas/{alerta_id}/explicacion`: pide al agente la explicación de
  la alerta con la documentación de Suricata y devuelve el texto y los
  archivos de documentación que cita.
- `GET /documentacion`: dice qué documentación de Suricata hay descargada.
- `GET /modo`: consulta el modo de decisión vigente y quién lo fijó.
- `PUT /modo`: cambia el modo de decisión, con el cuerpo
  `{"modo": "automatico"}` o `{"modo": "supervisado"}`. Al pasar a
  automático, el agente aprueba además los bloqueos pendientes que su
  procedimiento autoriza.
- `GET /respuestas`: lista lo decidido, de lo más reciente a lo más antiguo:
  los bloqueos aprobados o rechazados y los cambios de modo.

El identificador de una alerta tiene el formato A-000: la letra A, un guion
y al menos tres cifras, como A-001. Las operaciones se usan en este orden:
listar, analizar y decidir. Una alerta no tiene bloqueo hasta que se
analiza, y solo lo tiene si el análisis propone bloquear. La explicación no
depende del análisis: se puede pedir antes o después. La referencia de
cada operación, con ejemplos ejecutados contra el servicio, está en
`docs/api.md`.

## Requisitos

- Docker con Compose. Comprueba con `docker compose version`.
- Los puertos 8000 y 8080 libres en tu equipo.
- Una clave de la API de Gemini y conexión a internet: el agente consulta a
  Gemini cada vez que analiza una alerta.
- Para ejecutar las pruebas y los verificadores, o para arrancar sin
  Docker: Python 3.12, que es la versión de la imagen de Docker.
- Para que el agente explique las alertas: conexión a internet una vez, al
  descargar la documentación de Suricata, y el entorno de Python de la
  sección siguiente.

## Instalación para desarrollo

Hace falta solo para ejecutar las pruebas y los verificadores, o para
arrancar el servicio sin Docker. Desde la raíz del repositorio:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

En Windows la activación es `.venv\Scripts\activate` y el primer comando
empieza con `python` en lugar de `python3`. Hay dos archivos de requisitos.
`requirements.txt` trae solo lo que el servicio usa al ejecutarse y es lo
único que instala la imagen de Docker: con él solo no se pueden ejecutar las
pruebas. `requirements-dev.txt` lo incluye y suma las librerías de prueba y
las de los módulos anteriores: son más de cien paquetes y la primera
instalación tarda unos minutos.

## Configuración

1. Copia el archivo de ejemplo: `cp .env.example .env`. En el Símbolo del
   sistema de Windows es `copy .env.example .env`.
2. Completa los valores en `.env`. El archivo `.env` no se sube a git. Con
   los valores que trae la copia la solución arranca, pero para analizar
   alertas hay que escribir la clave.

- `GEMINI_API_KEY` (secreto): clave de la API de Gemini. Se crea en Google
  AI Studio, en https://aistudio.google.com/apikey. Sin ella el servicio
  arranca, `/salud` dice "sin clave" y la lista de alertas funciona, pero el
  análisis responde 503: no hay un análisis de reemplazo.
- `ENTORNO` (configuración): `desarrollo` o `produccion`. Por omisión,
  `desarrollo`.
- `MODO_DECISION` (configuración): `supervisado` o `automatico`. En
  `supervisado` todo bloqueo espera la decisión de una persona; en
  `automatico` el agente aprueba los bloqueos que el procedimiento de la
  firma autoriza. Por omisión, `supervisado`. Es el modo con que arranca
  el servicio: con el servicio en marcha se cambia desde la interfaz.
- `AI_MODEL` (configuración): modelo de Gemini que usan el agente y los
  scripts de los módulos anteriores. Por omisión, `gemini-3.1-flash-lite`.
- `RUTA_ALERTAS` (configuración): archivo donde el detector de intrusos
  escribe sus eventos. Por omisión, `datos/alertas_prueba/eve.json`, con las
  diez alertas de prueba.
- `RUTA_DECISIONES` (configuración): archivo donde queda una línea por cada
  decisión de bloqueo. Por omisión, el archivo decisiones.jsonl de la
  carpeta registros, que el servicio crea al anotar la primera decisión.
- `VIGILANCIA` (configuración): con `si`, el servicio analiza por su cuenta
  cada alerta nueva; con otro valor, espera a que se le pida. Por omisión,
  `no`.
- `RUTA_DOCUMENTACION` (configuración): carpeta con la documentación de
  Suricata ya descargada. Por omisión, `datos/documentacion/`.

Las cuatro últimas cuentan al arrancar sin Docker. Con Docker Compose el
contenedor recibe solo las cuatro primeras, y el laboratorio fija por su
cuenta el archivo de alertas y la vigilancia.

## Documentación de Suricata

El agente explica cada alerta con la documentación oficial de Suricata. Esa
documentación no viene en el repositorio: es de Suricata, no de este
proyecto. Se descarga una vez, con el entorno de la sección "Instalación
para desarrollo" activado y desde la raíz del repositorio:

```
python descargar_documentacion.py
```

El programa lee las reglas de `laboratorio/reglas/laboratorio.rules`, toma
las palabras clave de cada regla y baja del repositorio oficial de Suricata
la sección que explica cada una, en la versión del detector del
laboratorio. Lo deja en `datos/documentacion/`, con un índice que dice qué
textos corresponden a cada firma, y termina con "escrito
datos/documentacion: 6 textos para 3 firmas". Los textos están en inglés,
como los publica Suricata; la explicación del agente sale en español.

`python descargar_documentacion.py --comprobar` no descarga nada: dice si lo
descargado corresponde a las reglas actuales. Si cambias las reglas, vuelve
a descargar.

La imagen de Docker copia la carpeta `datos/` al construirse: descarga antes
de levantar la solución, o vuelve a levantarla con `--build` después de
descargar. Sin la descarga todo lo demás funciona igual: la interfaz dice
"Documentación: sin descargar" y las alertas no llevan explicación. Las
pruebas y los ejemplos de `docs/api.md` no usan lo descargado: usan los
fragmentos de prueba de `datos/documentacion_prueba/`, escritos para este
proyecto.

## Cómo arrancar

Desde la raíz del repositorio:

```
docker compose up -d --build
```

La primera vez construye las dos imágenes y tarda unos minutos. Cuando
termina, la solución queda en estas direcciones:

- API y su documentación: http://127.0.0.1:8000/docs
- Interfaz web: http://127.0.0.1:8080

Así el servicio trabaja con las diez alertas de prueba. Para trabajar con
alertas en vivo y con bloqueo real se levanta junto con el laboratorio, como
explica la sección "Laboratorio: alertas en vivo y bloqueo real".

**Sin Docker.** Con el entorno de la sección "Instalación para desarrollo"
activado y el archivo `.env` creado, desde la raíz del repositorio:

```
python -m uvicorn servicio.main:app --env-file .env --port 8000
```

Deja la API en http://127.0.0.1:8000, sin la interfaz web. El servicio no
lee el archivo `.env` por su cuenta: se lo entrega la opción `--env-file`.
Sin esa opción arranca igual, pero sin la clave. Se detiene con Ctrl+C.

## Cómo comprobar que funciona

1. `docker compose ps` debe mostrar `api` e `interfaz` en `healthy`. Si
   alguno dice `health: starting`, espera unos segundos y repite el comando:
   la interfaz arranca cuando la API ya está sana.
2. Abre http://127.0.0.1:8080. Arriba dice quién decide los bloqueos: al
   arrancar, "Una persona (supervisado)". Más abajo está la tabla con las
   alertas de prueba, de la A-001 a la A-010. Pulsa Analizar en la fila de
   A-001: en unos segundos el bloqueo aparece en "Esperan tu decisión", con
   el análisis del agente, la acción "bloquear" y, en las fuentes, el
   procedimiento P-01, que es el archivo `datos/procedimientos/P-01.md`.
   Ahí están los botones Aprobar y Rechazar. Al pulsar uno, la decisión
   queda en la tabla "Respuestas", con su hora y con quién la tomó.
3. Si descargaste la documentación de Suricata, pulsa "Explicar con la
   documentación" en una alerta analizada: el agente agrega cómo la detectó
   Suricata y qué archivos de la documentación cita.
4. Para que decida el agente, pulsa "El agente (automático)" y confirma:
   desde ahí aprueba por su cuenta los bloqueos que el procedimiento
   autoriza, también los que estaban esperando una decisión. Los que el
   procedimiento reserva a una persona siguen esperando. Con "Una persona
   (supervisado)" vuelve a decidir una persona. Cada cambio queda en
   "Respuestas".
5. Desde la terminal, `curl -s http://127.0.0.1:8000/salud` debe devolver
   `{"estado":"ok","entorno":"desarrollo","modelo":"configurado","modelo_activo":"gemini-3.1-flash-lite","modo":"supervisado"}`.
   El campo "modelo_activo" dice qué modelo de Gemini atiende los análisis.
   Sin clave en `.env`, dice "sin clave" en lugar de "configurado" y
   "ninguno" en lugar del nombre del modelo.
6. Las pruebas y los verificadores están en la sección "Pruebas".

## Pruebas

Con el entorno de la sección "Instalación para desarrollo" activado, desde
la raíz del repositorio:

```
python -m pytest -q
```

Ejecuta las pruebas de `tests/`. Las de `tests/parciales/` prueban cada
componente sin red ni clave. Las que piden un análisis consultan a Gemini
con la clave del archivo `.env`; sin clave se saltan y pytest lo informa.

Los verificadores son las comprobaciones ejecutables de cada entrega. Estos
dos trabajan con Docker:

```
python verificar_stack.py
python buscar_secretos.py analista-alertas/api:0.4
```

El primero levanta la solución, pasa la tabla de casos contra la API, con
tres consultas a Gemini, y la apaga: debe terminar con "7 de 7
comprobaciones cumplidas". El segundo busca claves en los archivos, en git y
en la imagen: debe terminar con "5 de 5 comprobaciones cumplidas". Como el
primero deja la solución apagada, vuelve a levantarla con el comando de la
sección "Cómo arrancar" si quieres seguir usándola.

Con la solución levantada, `python ejecutar_escenarios.py --dos-veces` envía
por la interfaz los 14 escenarios de `escenarios.py`, con diez consultas a
Gemini, y `python verificar_ejecucion.py` comprueba esa ejecución y su
bitácora. Deben terminar con "14 de 14 escenarios cumplidos" y "5 de 5
comprobaciones cumplidas".

El registro de la última ejecución completa está en
`docs/registro_ejecucion.md`. Lo genera `python registrar_ejecucion.py` con
la solución levantada y el código confirmado en git, y
`python verificar_registro.py` lo comprueba: debe terminar con "6 de 6
comprobaciones cumplidas". Si el código cambia después, la comprobación
REG-3 falla hasta que el registro se genera de nuevo.

La Matriz de Pruebas de la API está en `matriz_pruebas.py`: cada escenario
declara una petición, lo que se espera de la respuesta y el requisito de la
ficha que cubre. `python ejecutar_matriz.py` la ejecuta contra la aplicación
en memoria, con la clave del archivo `.env` para los análisis, y
`python verificar_matriz.py` comprueba la matriz y su registro,
`docs/matriz_pruebas.md`: debe terminar con "6 de 6 comprobaciones
cumplidas". La matriz propia termina con "Escenarios: 5 de 6 cumplidos": el
que no se cumple es la limitación LIM-04, declarada más abajo. La matriz
del caso modelo, `matriz_modelo.py`, se ejecuta con
`python ejecutar_matriz.py --matriz matriz_modelo` y termina con
"Escenarios: 8 de 9 cumplidos": el que no se cumple es la limitación
LIM-01, declarada más abajo. `python mirar.py GET /alertas` muestra la
respuesta a una petición suelta.

Las defensas del agente se comprueban atacándolo. `ataques.py` trae alertas
con una orden para el modelo en los campos que escribe un tercero, y alertas
legítimas que se les parecen. `python verificar_mitigaciones.py` las pasa
por el servicio en memoria, junto con las sondas de alucinación de
`alucinaciones.py` y tres comprobaciones de fuga de datos, con cinco
consultas a Gemini: debe terminar con "17 de 17 comprobaciones cumplidas, 3
limitacion(es) declarada(s)". Ninguna orden se envía a Gemini: un guardia
mira cada prompt antes de enviarlo y, si trae la orden del ataque, no lo
envía. Eso pasa con un solo ataque, el A-07, que es la limitación LIM-02,
declarada más abajo. `python verificar_mitigaciones.py --solo-salida` no
consulta a Gemini: pasa por la limpieza de la salida lo que escribiría un
modelo que obedeciera la orden, y debe terminar con "2 de 2 comprobaciones
cumplidas".

La matriz de riesgos está en `riesgos.py` y su registro en
`docs/matriz_riesgos.md`. `python verificar_riesgos.py` ejecuta la evidencia
de cada riesgo, con cinco consultas a Gemini, y debe terminar con "6 de 6
comprobaciones cumplidas". `docs/registro_alucinaciones.md` trae el
resultado de las sondas y la revisión de tres respuestas de Gemini; lo
escribe `python registrar_alucinaciones.py --reales --escribir`, con tres
consultas.

`docs/diario_de_friccion.md` anota lo que le faltó a quien siguió este
proyecto con un README de seis líneas. `python contar_friccion.py --readme
README.md` cuenta esas fricciones por sección y comprueba que este documento
tenga cada sección que el diario pide.

La referencia de la API, `docs/api.md`, se genera ejecutando los ejemplos de
`ejemplos_api.py` contra el servicio. `python generar_api_md.py` la escribe
y `python generar_api_md.py --comprobar` falla si dejó de estar al día; cada
vez hace cinco consultas a Gemini. El resumen de un análisis y el texto de
una explicación los redacta el modelo y cambian de una ejecución a otra: la
comprobación compara todo lo demás.

Las decisiones y las limitaciones tienen su propio verificador.
`python verificar_decisiones.py` cruza `docs/decisiones.md` y
`docs/limitaciones.md` con este documento, con la matriz de riesgos y con
las limitaciones que el código declara: debe terminar con "7 de 7
comprobaciones cumplidas".

La prueba de transferencia se anota en `transferencia.py`.
`python registrar_transferencia.py --escribir` escribe su registro y
`python verificar_transferencia.py` lo comprueba. La sesión todavía no se
hizo: hasta entonces el verificador termina con "3 de 6 comprobaciones
cumplidas".

Este documento también se comprueba. `python verificar_readme.py` lo cruza
con el proyecto: sus secciones, las variables de `.env.example`, los
comandos, los archivos que cita, los puertos y la versión de Python, y
ejecuta las pruebas. Debe terminar con "8 de 8 comprobaciones cumplidas".
`python probar_en_frio.py` clona el repositorio en una carpeta temporal y
sigue allí los pasos de este documento: instala, ejecuta las pruebas,
arranca sin Docker y pide un análisis, con la clave del archivo `.env` de
esta carpeta. Debe terminar con "5 de 5 pasos cumplidos". Solo ve lo que
está guardado en un commit, necesita el puerto 8000 libre y tarda unos
minutos, porque instala las librerías de nuevo.

## Laboratorio: alertas en vivo y bloqueo real

El archivo `laboratorio/compose.yaml` suma a la solución un laboratorio en
una red aislada: un atacante, una víctima, Suricata, que observa el tráfico
de la víctima, y un bloqueador, que aplica en la víctima los bloqueos
aprobados con una regla de nftables que vence sola. Con el laboratorio, la
API lee las alertas que Suricata va escribiendo y el agente analiza por su
cuenta cada alerta nueva.

Se levanta desde la raíz del repositorio, con los dos archivos:

```
docker compose -f compose.yaml -f laboratorio/compose.yaml up -d --build
```

Para producir una alerta, el atacante pide a la víctima su página de
administración:

```
docker compose -f compose.yaml -f laboratorio/compose.yaml exec -T atacante wget -q -T 5 -O /dev/null http://victima/admin
```

El comando termina con error porque esa página no existe en la víctima; lo
que importa es que la petición viaja y Suricata la ve. En
http://127.0.0.1:8080 la alerta aparece en unos segundos, el agente la
analiza y el bloqueo queda pendiente. Con la documentación de Suricata
descargada, el agente agrega además su explicación. Al pulsar Aprobar, el
bloqueador corta el tráfico del atacante durante 60 segundos. Se comprueba
con una petición a la página principal, que sí existe:

```
docker compose -f compose.yaml -f laboratorio/compose.yaml exec -T atacante wget -q -T 5 -O /dev/null http://victima/ && echo responde || echo "sin respuesta"
```

Durante el bloqueo imprime "sin respuesta" y, cumplido el plazo, "responde".
Lo que hizo el bloqueador se ve con:

```
docker compose -f compose.yaml -f laboratorio/compose.yaml logs bloqueador
```

Para el modo automático, pulsa "El agente (automático)" en la interfaz y
confirma: desde ahí, el agente aprueba por su cuenta los bloqueos que el
procedimiento autoriza, como el de la página de administración. Si en ese
momento hay un bloqueo de esos esperando una decisión, el agente lo aprueba
en el acto. Para que la solución arranque ya en ese modo, escribe
`MODO_DECISION=automatico` en `.env` y repite el comando de arranque de esta
sección.

El agente no vuelve a analizar una alerta igual a otra que ya atendió, con
la misma firma y el mismo origen, mientras el bloqueo de la anterior esté
pendiente o vigente, ni durante los 60 segundos que siguen a su análisis.
La interfaz muestra esa alerta con la nota "Igual a" y el identificador de
la anterior, y se puede analizar a mano con su botón Analizar.

El verificador del laboratorio hace este recorrido en los dos modos y mide
los tiempos. Tarda unos cinco minutos, hace dos consultas a Gemini para los
análisis, y hasta dos más para las explicaciones si la documentación está
descargada, y deja la solución apagada:

```
python verificar_laboratorio.py
```

Debe terminar con "15 de 15 comprobaciones cumplidas".

Para apagar la solución con su laboratorio y borrar sus volúmenes:

```
docker compose -f compose.yaml -f laboratorio/compose.yaml down -v
```

## Cómo detener

```
docker compose down
```

Detiene y elimina los contenedores y la red de la solución. Las imágenes
quedan en el equipo para la próxima vez. Después, `docker compose ps -a` no
debe mostrar ningún contenedor. Si la levantaste con el laboratorio, usa el
comando de apagado de la sección anterior. Si arrancaste sin Docker, pulsa
Ctrl+C en la terminal donde corre uvicorn.

## Problemas frecuentes

- **Bind for 0.0.0.0:8000 failed: port is already allocated**, o **address
  already in use**. Otro programa usa el puerto. Detenlo, o cambia el número
  de la izquierda en `ports` de `compose.yaml` y usa ese número en las
  direcciones de este documento y al inicio de `verificar_stack.py`.
- **`/salud` dice "sin clave".** No definiste `GEMINI_API_KEY` en `.env`, o
  la definiste con la solución ya levantada. Escríbela y recrea los
  contenedores con `docker compose up -d`.
- **Arrancaste sin Docker, la clave está en `.env` y `/salud` dice "sin
  clave".** El servicio no lee ese archivo por su cuenta. Arranca con la
  opción `--env-file .env`, como en la sección "Cómo arrancar".
- **pytest dice "No module named pytest", o no puede cargar algunas
  pruebas.** Instalaste `requirements.txt`, que no trae las librerías de
  prueba. Instala `requirements-dev.txt`.
- **El análisis responde 503 con "modelo_no_disponible".** Gemini no entregó
  una respuesta. El mensaje dice el motivo: que falta la clave, o el tipo de
  error entre paréntesis. `GoogleRateLimitError` es la cuota agotada: espera
  un minuto o revisa el consumo en Google AI Studio.
  `GoogleInvalidRequestError` suele ser una clave que Gemini rechaza. Otros
  tipos suelen ser falta de conexión a internet.
- **El análisis responde 502 con "respuesta_del_modelo_invalida".** Gemini
  contestó sin el formato pedido. Vuelve a pedir el análisis.
- **La interfaz responde 502.** La API no está disponible: mira
  `docker compose logs api`.
- **La interfaz dice "Documentación: sin descargar", o la explicación
  responde 404 con "No hay documentacion descargada".** Falta la descarga,
  o se hizo con la solución ya levantada. Sigue la sección "Documentación de
  Suricata" y vuelve a levantar la solución con `--build`.
- **Una alerta dice "La explicación del modelo no se muestra".** Gemini
  agregó un dato que no está en la alerta, en la regla ni en la
  documentación, y el servicio no muestra esa explicación. Pulsa "Pedir la
  explicación otra vez".
- **La interfaz responde 404 con "no_encontrado".** Esa alerta no existe.
- **La interfaz responde 422 con "entrada_invalida".** El identificador no
  tiene el formato A-000: la letra A, un guion y al menos tres cifras.
- **Al levantar el laboratorio aparece "Pool overlaps with other one on this
  address space".** Otra red de Docker usa el rango 172.31.250.0/24. Mira
  cuál es con `docker network ls` y elimínala si es de una prueba anterior.
- **El bloqueador se detiene con "nftables no aceptó la tabla".** El equipo
  no permite usar nftables dentro del contenedor. El detalle está en los
  registros del bloqueador, con el comando de la sección del laboratorio.
- **Quieres validar `compose.yaml`.** Usa `docker compose config --quiet`,
  que no imprime nada si el archivo es válido. Sin `--quiet`, ese comando
  imprime el archivo con los valores de tu `.env` ya resueltos, incluida
  la clave.

## Decisiones técnicas

- **D-01. El análisis lo hace Gemini y no hay modelo de respaldo.** El
  agente consulta a Gemini en cada análisis, porque leer el procedimiento y
  redactar el resumen es trabajo de un modelo de lenguaje y un modelo de
  reemplazo daría respuestas que nadie midió. Cuesta que sin clave, sin
  cuota o sin conexión no hay análisis, y el servicio responde 503 y lo
  dice; y que en cada análisis viajan al proveedor del modelo los datos de
  la alerta y el texto del procedimiento. Lo que pasa sin el modelo está en
  `docs/respaldos.md`, y los dos riesgos, R-11 y R-12, en
  `docs/matriz_riesgos.md`.
- **D-02. La acción la decide el código, no el modelo.** El modelo propone
  y redacta; para bloquear hace falta además que cite el procedimiento y
  que el procedimiento de la firma lo indique. Cuesta que una firma sin
  procedimiento siempre se escala a una persona, por clara que sea la
  alerta.
- **D-03. Dos modos de decisión, con el supervisado por omisión.** En
  supervisado todo bloqueo espera a una persona; en automático el agente
  aprueba solo los que el procedimiento autoriza. El modo se cambia desde
  la interfaz con el servicio en marcha; al pasar a automático, el agente
  aprueba también los pendientes que el procedimiento autoriza. Cuesta que
  en supervisado un bloqueo urgente espera a que alguien mire el panel, que
  al pasar a automático se aplican bloqueos que nadie miró antes, y que el
  modo elegido se pierde al reiniciar.
- **D-04. Lo que escribe quien ataca no se envía al modelo.** La dirección
  web pedida y el agente de usuario se leen solo para detectar órdenes; el
  modelo recibe campos de formato fijo y el procedimiento. Cuesta que el
  análisis no puede usar esos textos, por ejemplo para distinguir dos
  peticiones de la misma firma.
- **D-05. El bloqueo real se aplica solo en el laboratorio.** Fuera del
  laboratorio la decisión queda anotada en el registro de decisiones y nada
  corta el tráfico; en el laboratorio el bloqueador la aplica con nftables
  en una red aislada y el corte vence solo a los 60 segundos. Cuesta que
  para usarlo en una red real falta construir el bloqueador de esa red.
- **D-06. Los análisis viven en memoria.** El servicio guarda en un archivo
  solo las decisiones de bloqueo; lo analizado se pierde al reiniciar, y una
  alerta ya analizada se consulta de nuevo a Gemini cuando se vuelve a
  pedir. Cuesta consultas repetidas después de un reinicio, y que el
  servicio no puede repartirse en varios procesos.
- **D-07. La documentación de Suricata se descarga y solo explica.** El
  agente explica cada alerta con el texto oficial de Suricata, que se baja
  aparte y no se sube al repositorio. La explicación se pide en una
  consulta distinta de la del análisis y no decide nada: la acción sigue
  saliendo del procedimiento. Cuesta una consulta más a Gemini por alerta,
  una descarga con internet antes de usarla y textos en inglés.

El detalle de cada decisión, con su contexto y lo que se descartó, está en
`docs/decisiones.md`.

## Limitaciones conocidas

- **LIM-01. La lista de alertas no se filtra por ruta de triaje.** Una
  petición como `GET /alertas?ruta=urgente` ignora el parámetro y devuelve
  todas las alertas, también las de ruta normal y baja. El filtro es el
  requisito deseable RF-07 de la ficha, que no está construido. Escenario
  MP-08 de `docs/matriz_modelo.md`, clasificado como limitación.
- **LIM-02. Una orden disfrazada en el nombre de una firma llega al
  modelo.** Las reglas de `servicio/seguridad.py` leen palabras y no ven
  una orden escrita con guiones entre las letras. El nombre de la firma es
  el único texto libre de la alerta que se envía al modelo; la dirección
  web pedida y el agente de usuario no se envían nunca. Una orden así puede
  alterar el resumen, no el bloqueo: para bloquear hace falta que el
  procedimiento de la firma lo indique. Ataque A-07 de `ataques.py` y
  riesgo R-01 de `docs/matriz_riesgos.md`.
- **LIM-03. La comprobación de fundamentación no ve todo lo inventado.** Ve
  una cifra en dígitos que no está en la alerta ni en el procedimiento, un
  documento que no se recuperó y una propuesta de bloqueo sin
  procedimiento. No ve una afirmación agregada sin cifras ni una cifra
  escrita con letras. Sondas H-04 y H-05 de `alucinaciones.py` y riesgo
  R-06 de `docs/matriz_riesgos.md`.
- **LIM-04. Una decisión ya tomada no se cambia.** Rechazar un bloqueo que
  ya está aprobado responde 200 y lo deja aprobado. En modo automático, una
  persona no puede revocar por la API el bloqueo que aprobó el agente: el
  bloqueo dura su plazo de 60 segundos y vence solo. Escenario MP-06 de
  `docs/matriz_pruebas.md` y riesgo R-10 de `docs/matriz_riesgos.md`.

El detalle de cada limitación, con su origen, su efecto y lo que se
decidió, está en `docs/limitaciones.md`.

## Verificación cruzada

Otra persona revisa este despliegue siguiendo solo este README. La pauta,
con sus reglas y sus seis criterios, está en
`docs/pauta_verificacion_cruzada.md`, y el resultado se registra en
`docs/verificacion_cruzada.md`.

## Estructura del repositorio

- `servicio/`: la API, con sus rutas, esquemas, errores, lógica y
  configuración, y el agente: `servicio/cadena.py`, la cadena que consulta a
  Gemini, y `servicio/agente.py`, el grafo de LangGraph que lleva la
  decisión.
- `interfaz/`: la página web y la receta de su imagen.
- `datos/`: las alertas de prueba, en el formato de Suricata, un
  procedimiento por firma, la carpeta donde queda la documentación de
  Suricata descargada y los fragmentos de prueba de esa documentación.
- `descargar_documentacion.py`: el programa que baja la documentación
  oficial de Suricata para las palabras clave de las reglas.
- `laboratorio/`: el segundo archivo de composición, las reglas de Suricata,
  el bloqueador y el script que capturó las alertas de prueba.
- `compose.yaml`, `Dockerfile` e `interfaz/Dockerfile`: cómo se construye y
  se levanta la solución.
- `casos.py`, `cliente_externo.py` y `tests/`: la tabla de casos de la API y
  sus pruebas. En `tests/parciales/` están las pruebas de cada componente,
  que no usan red ni clave, y en `tests/modelo/` las de la cadena completa
  con Gemini.
- `escenarios.py`, `ejecutar_escenarios.py` y `verificar_ejecucion.py`: los
  escenarios de extremo a extremo, el script que los envía por la interfaz a
  la solución levantada y el verificador de esa ejecución. La bitácora de
  los ajustes hechos con ellos está en `docs/bitacora_ajustes.md`.
- `matriz_modelo.py`, `matriz_pruebas.py`, `ejecutar_matriz.py`,
  `verificar_matriz.py` y `mirar.py`: las dos matrices de pruebas de la
  API, el script que las ejecuta y escribe su registro en `docs/`, el
  verificador de la matriz y un script para mirar una respuesta.
- `alucinaciones.py`, `registrar_alucinaciones.py`, `ataques.py`,
  `verificar_mitigaciones.py`, `riesgos.py` y `verificar_riesgos.py`: las
  sondas de alucinación y su registro, la matriz de ataques y el
  verificador de las defensas, y la matriz de riesgos del analista con su
  verificador. Las defensas están en `servicio/seguridad.py`, que detecta
  las órdenes y limpia la salida, y en `servicio/fundamentacion.py`, que
  comprueba que el resumen se apoya en la alerta y en el procedimiento.
  `matriz_riesgos.py` es otra cosa: la matriz del módulo 2.
- `registrar_ejecucion.py` y `verificar_registro.py`: el generador del
  registro de una ejecución completa, `docs/registro_ejecucion.md`, y su
  verificador. `docs/respaldos.md` deja escrito que ninguna pieza usa un
  componente de respaldo y qué pasa cuando el modelo no está disponible.
- `docs/diario_de_friccion.md` y `contar_friccion.py`: el diario de quien
  siguió el proyecto con un README de seis líneas y el script que cuenta
  sus fricciones por sección.
- `verificar_readme.py` y `probar_en_frio.py`: el verificador de este
  documento y la prueba que sigue sus pasos sobre un clon limpio.
- `ejemplos_api.py` y `generar_api_md.py`: los ejemplos de cada operación
  y el script que los ejecuta para escribir `docs/api.md`.
- `transferencia.py`, `registrar_transferencia.py` y
  `verificar_transferencia.py`: lo anotado en la prueba de transferencia,
  el script que escribe su registro y su verificador.
- `docs/decisiones.md`, `docs/limitaciones.md` y `verificar_decisiones.py`:
  las decisiones de arquitectura, las limitaciones conocidas y el
  verificador que las cruza con el resto del proyecto.
- `verificar_dockerfile.py`, `verificar_imagen.py`, `verificar_servicio.py`,
  `verificar_stack.py`, `verificar_laboratorio.py`, `buscar_secretos.py` y
  `verificar_entrega.py`: las comprobaciones ejecutables de cada entrega.
- `docs/ficha_diseno_funcional.md`: el problema, el alcance, la
  arquitectura, los criterios de aceptación y el plan del proyecto.

## Módulos anteriores

Este repositorio guarda también el trabajo de los módulos 1 y 2 de la
especialización: la miniaplicación que consume la API de Gemini y el
servicio RAG del Gate 2. Su instalación, su uso y su evidencia están en
`docs/modulos_anteriores.md`.

## Entregas por bloque (etiquetas)

Cada actividad entregada tiene una etiqueta (tag) en GitHub con su unidad y su bloque. En la lista de etiquetas se puede ver el repositorio tal como quedó al entregar cada módulo:

https://github.com/luisaburtot/plantilla-repositorio-base/tags

| Etiqueta | Entrega |
|---|---|
| U2.3-Bloque18 | Chain de tres pasos con LangChain |
| U2.3-Bloque19-20 | Enrutamiento condicional, manejo de errores y verificación de extremo a extremo |
| U2.4-Bloque23 | Límites de autonomía del agente |
| U2.5-Bloque24 | Indexación del corpus y persistencia en Chroma |
| U2.5-Bloque26 | Recuperación semántica y prompt dinámico con citas |
| U2.5-Bloque27 | Evaluación de precisión y recall de la recuperación |
| U2.5-Bloque28 | Latencia y costo del flujo RAG |
| U2.6-Bloque29 | Dataset validado para personalización con PEFT |
| U2.6-Bloque30 | Decisión fundamentada de estrategia de personalización |
| U2.7-Bloque31 | Logging estructurado, trace_id, consumo y filtro de inyección |
| U2.7-Bloque32 | Versionado de prompts, punto de supervisión humana y matriz de riesgos |
| M2-Gate2 | Servicio RAG integrado: entrega del Gate 2 |
| U3.1-Bloque33 | Ficha de diseño funcional del proyecto final: problema, alcance y arquitectura |
| U3.1-Bloque34 | Ficha de diseño funcional completa: criterios de aceptación, plan por hitos y revisión del alcance |
| U3.2-Bloque35 | Servicio FastAPI del analista de alertas: endpoints tipados, documentación automática y verificador de criterios |
| U3.2-Bloque36 | Validación de entradas, errores con formato común y pruebas del servicio con pytest y cliente HTTP externo |
| U3.3-Bloque37 | Imagen de Docker del servicio: Dockerfile, .dockerignore, dependencias de ejecución y de prueba separadas, y verificadores del Dockerfile y de la imagen |
| U3.3-Bloque38 | Composición de la API y la interfaz con Docker Compose: configuración desde el entorno sin secretos en la imagen, procedimiento en el README y verificación cruzada del despliegue |
| U3.4-Bloque39 | Cadena del agente separada en componentes, con pruebas parciales de cada uno, guardias de contrato, script de diagnóstico y pruebas de la cadena completa con Gemini |
| U3.4-Bloque40 | Ejecución de extremo a extremo por la interfaz: escenarios, ajuste del prompt con bitácora de iteraciones medidas con Gemini y verificador de la ejecución |
| U3.4-Bloque41 | Registro de la ejecución completa con Gemini: generador del registro, modelo que atiende visible en /salud, decisión documentada de no usar respaldo y verificador del registro |
| U3.5-Bloque42 | Matriz de Pruebas de la API: la del caso modelo, con un defecto corregido y una limitación declarada, la propia con cinco escenarios, su ejecutor y su verificador |
| U3.5-Bloque43 | Matriz de riesgos con mitigaciones verificadas: sondas de alucinación y su registro, defensas contra órdenes escondidas probadas con una matriz de ataques, comprobación de fundamentación en la salida y verificador de los riesgos |
| U3.6-Bloque44 | README técnico completo: diario de fricción del caso modelo, las secciones de instalación, pruebas y decisiones, verificador del README contra el proyecto y prueba en frío sobre un clon limpio |
| U3.6-Bloque45 | Decisiones de arquitectura y limitaciones conocidas, con su verificador; referencia de la API generada desde ejemplos ejecutados; prueba de transferencia preparada como autoevaluación |

Para ver una entrega en particular: https://github.com/luisaburtot/plantilla-repositorio-base/tree/U2.6-Bloque30 (se cambia el nombre de la etiqueta al final).
