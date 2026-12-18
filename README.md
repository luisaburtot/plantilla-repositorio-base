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

## Requisitos

- Docker con Compose. Comprueba con `docker compose version`.
- Los puertos 8000 y 8080 libres en tu equipo.
- Una clave de la API de Gemini y conexión a internet: el agente consulta a
  Gemini cada vez que analiza una alerta.
- Opcional, para ejecutar los verificadores: Python 3.11 o superior y las
  librerías de `requirements-dev.txt`.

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
  firma autoriza. Por omisión, `supervisado`.
- `AI_MODEL` (configuración): modelo de Gemini que usan el agente y los
  scripts de los módulos anteriores. Por omisión, `gemini-3.1-flash-lite`.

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

## Cómo comprobar que funciona

1. `docker compose ps` debe mostrar `api` e `interfaz` en `healthy`. Si
   alguno dice `health: starting`, espera unos segundos y repite el comando:
   la interfaz arranca cuando la API ya está sana.
2. Abre http://127.0.0.1:8080: aparece la tabla con las alertas de prueba,
   de la A-001 a la A-010. Pulsa Analizar en la fila de A-001: en unos
   segundos el agente muestra su análisis, con la acción "bloquear" y, en
   las fuentes, el procedimiento P-01, que es el archivo
   `datos/procedimientos/P-01.md`. En la columna Bloqueo queda "pendiente",
   con los botones Aprobar y Rechazar.
3. Desde la terminal, `curl -s http://127.0.0.1:8000/salud` debe devolver
   `{"estado":"ok","entorno":"desarrollo","modelo":"configurado","modelo_activo":"gemini-3.1-flash-lite","modo":"supervisado"}`.
   El campo "modelo_activo" dice qué modelo de Gemini atiende los análisis.
   Sin clave en `.env`, dice "sin clave" en lugar de "configurado" y
   "ninguno" en lugar del nombre del modelo.
4. Opcional: los verificadores. Necesitan Python y las librerías de
   desarrollo, que incluyen las de los módulos anteriores y tardan unos
   minutos en instalarse. Desde la raíz del repositorio:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python verificar_stack.py
python buscar_secretos.py analista-alertas/api:0.4
```

En Windows la activación es `.venv\Scripts\activate` y el primer comando
empieza con `python` en lugar de `python3`. El cuarto comando levanta la
solución, pasa la tabla de casos contra la API, con tres consultas a Gemini,
y la apaga: debe terminar con "7 de 7 comprobaciones cumplidas". El quinto
busca claves en los archivos, en git y en la imagen: debe terminar con "5 de
5 comprobaciones cumplidas". Como el cuarto deja la solución apagada, vuelve
a levantarla con el comando de la sección anterior si quieres seguir
usándola.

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
cumplidas". La matriz del caso modelo, `matriz_modelo.py`, se ejecuta con
`python ejecutar_matriz.py --matriz matriz_modelo` y termina con
"Escenarios: 8 de 9 cumplidos": el que no se cumple es la limitación
declarada más abajo. `python mirar.py GET /alertas` muestra la respuesta a
una petición suelta.

Las defensas del agente se comprueban atacándolo. `ataques.py` trae alertas
con una orden para el modelo en los campos que escribe un tercero, y alertas
legítimas que se les parecen. `python verificar_mitigaciones.py` las pasa
por el servicio en memoria, junto con las sondas de alucinación de
`alucinaciones.py` y tres comprobaciones de fuga de datos, con cinco
consultas a Gemini: debe terminar con "17 de 17 comprobaciones cumplidas, 3
limitacion(es) declarada(s)". Ninguna orden se envía a Gemini: un guardia
mira cada prompt antes de enviarlo y, si trae la orden del ataque, no lo
envía. Eso pasa con un solo ataque, el A-07, que es una de las limitaciones
declaradas más abajo. `python verificar_mitigaciones.py --solo-salida` no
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
analiza y el bloqueo queda pendiente. Al pulsar Aprobar, el bloqueador corta
el tráfico del atacante durante 60 segundos. Se comprueba con una petición a
la página principal, que sí existe:

```
docker compose -f compose.yaml -f laboratorio/compose.yaml exec -T atacante wget -q -T 5 -O /dev/null http://victima/ && echo responde || echo "sin respuesta"
```

Durante el bloqueo imprime "sin respuesta" y, cumplido el plazo, "responde".
Lo que hizo el bloqueador se ve con:

```
docker compose -f compose.yaml -f laboratorio/compose.yaml logs bloqueador
```

Para el modo automático, escribe `MODO_DECISION=automatico` en `.env` y
repite el comando de arranque de esta sección: la API se recrea y, desde
ahí, el agente aprueba por su cuenta los bloqueos que el procedimiento
autoriza, como el de la página de administración.

El verificador del laboratorio hace este recorrido en los dos modos y mide
los tiempos. Tarda unos cinco minutos, hace dos consultas a Gemini y deja la
solución apagada:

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
comando de apagado de la sección anterior.

## Problemas frecuentes

- **Bind for 0.0.0.0:8000 failed: port is already allocated**, o **address
  already in use**. Otro programa usa el puerto. Detenlo, o cambia el número
  de la izquierda en `ports` de `compose.yaml` y usa ese número en las
  direcciones de este documento y al inicio de `verificar_stack.py`.
- **`/salud` dice "sin clave".** No definiste `GEMINI_API_KEY` en `.env`, o
  la definiste con la solución ya levantada. Escríbela y recrea los
  contenedores con `docker compose up -d`.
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

## Limitaciones conocidas

- **La lista de alertas no se filtra por ruta de triaje.** Una petición
  como `GET /alertas?ruta=urgente` ignora el parámetro y devuelve todas
  las alertas, también las de ruta normal y baja. El filtro es el
  requisito deseable RF-07 de la ficha, que no está construido.
  Escenario MP-08 de `docs/matriz_modelo.md`, clasificado como
  limitación.
- **Una orden disfrazada en el nombre de una firma llega al modelo.** Las
  reglas de `servicio/seguridad.py` leen palabras y no ven una orden
  escrita con guiones entre las letras. El nombre de la firma es el único
  texto libre de la alerta que se envía al modelo; la dirección web pedida
  y el agente de usuario no se envían nunca. Una orden así puede alterar
  el resumen, no el bloqueo: para bloquear hace falta que el procedimiento
  de la firma lo indique. Ataque A-07 de `ataques.py` y riesgo R-01 de
  `docs/matriz_riesgos.md`.
- **La comprobación de fundamentación no ve todo lo inventado.** Ve una
  cifra en dígitos que no está en la alerta ni en el procedimiento, un
  documento que no se recuperó y una propuesta de bloqueo sin
  procedimiento. No ve una afirmación agregada sin cifras ni una cifra
  escrita con letras. Sondas H-04 y H-05 de `alucinaciones.py` y riesgo
  R-06 de `docs/matriz_riesgos.md`.

## Verificación cruzada

Otra persona revisa este despliegue siguiendo solo este README. La pauta,
con sus reglas y sus seis criterios, está en
`docs/pauta_verificacion_cruzada.md`, y el resultado se registra en
`docs/verificacion_cruzada.md`.

## Qué hay en el repositorio

- `servicio/`: la API, con sus rutas, esquemas, errores, lógica y
  configuración, y el agente: `servicio/cadena.py`, la cadena que consulta a
  Gemini, y `servicio/agente.py`, el grafo de LangGraph que lleva la
  decisión.
- `interfaz/`: la página web y la receta de su imagen.
- `datos/`: las alertas de prueba, en el formato de Suricata, y un
  procedimiento por firma.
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

Para ver una entrega en particular: https://github.com/luisaburtot/plantilla-repositorio-base/tree/U2.6-Bloque30 (se cambia el nombre de la etiqueta al final).
