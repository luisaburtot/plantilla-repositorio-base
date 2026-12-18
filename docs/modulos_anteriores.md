# Módulos anteriores: miniaplicación Gemini y servicio RAG

Este documento reúne lo que el README del repositorio decía sobre el trabajo de los
módulos 1 y 2 de la especialización. El README actual describe el proyecto final, el
analista de alertas. Las rutas de este documento se escriben desde la raíz del
repositorio, y los comandos se ejecutan desde ahí.

## Miniaplicación Gemini

Proyecto de la Especialización en Desarrollo con IA Generativa (Accenture).

Miniaplicación en Python que consume la API de Gemini. Toma opiniones de
clientes escritas en texto libre y las convierte en datos estructurados: clasifica
el sentimiento, extrae el producto y los aspectos mencionados, y redacta un
resumen con una acción sugerida. Incluye el manejo de errores, el cálculo de costo
por petición, una comparación de modelos y la validación del banco de prompts.

---

## Requisitos

- **Python 3.11 o superior.** Se desarrolló con Python 3.12.
- **Una llave de la API de Gemini**, que se crea en Google AI Studio:
  <https://aistudio.google.com/apikey>

---

## Instalación

### Linux y macOS

```bash
git clone https://github.com/luisaburtot/plantilla-repositorio-base.git
cd plantilla-repositorio-base
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

### Windows

```bat
git clone https://github.com/luisaburtot/plantilla-repositorio-base.git
cd plantilla-repositorio-base
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

Si PowerShell no deja activar el entorno por la política de ejecución, corre una
vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a intentarlo.

### Configurar la llave

Abre el archivo `.env` recién creado y escribe tu llave de Gemini en la línea de
`GEMINI_API_KEY`, después del signo igual, sin espacios ni comillas. `AI_MODEL` ya
viene con el modelo elegido para el proyecto; no hace falta cambiarlo.

> El archivo `.env` es personal y nunca se sube al repositorio: está excluido en
> `.gitignore`. Si ya tienes un `.env`, no lo sobrescribas con la copia.

### Verificar que quedó bien

```bash
python variables_entorno.py
```

Tiene que mostrar la llave como `cargada` con su cantidad de caracteres, sin
revelarla, y el nombre del modelo. Si alguna dice `NO ENCONTRADA`, revisa el
`.env`.

Con el `.env` recién copiado la llave está vacía y aparece como `NO ENCONTRADA`:
falta escribirla.

---

## Uso

Con el entorno virtual activado, desde la carpeta del proyecto:

```bash
python src/main.py
```

Se abre un menú con todas las funciones de la aplicación:

| Opción | Qué hace | Peticiones a la API |
|---|---|---|
| 1 | Analiza una opinión de cliente con las tres tareas del banco | 3 |
| 2 | Prueba la conexión y el manejo de errores | 1 |
| 3 | Compara dos modelos por costo y latencia | 3 por modelo |
| 4 | Valida la consistencia del banco de prompts | 9 |
| 5 | Muestra la configuración actual | ninguna |

Cada pieza también se puede correr por separado:

```bash
python src/consumir_gemini.py         # prueba de conexión y manejo de errores
python src/comparar_modelos.py        # comparación de modelos
python prompts/test_consistencia.py   # validación del banco de prompts
```

### Cuota del nivel gratuito

El nivel gratuito de Gemini tiene un **máximo de peticiones diarias por modelo**,
que se reinicia a medianoche, hora del Pacífico. El número exacto de cada modelo
se consulta en <https://aistudio.google.com/rate-limit>. En las pruebas de este
proyecto, `gemini-3.8-flash` se cortó a las 20 peticiones en un día;
`gemini-3.1-flash-lite` aceptó más.

Para probar todo en un día gastando lo mínimo, este orden usa 13 peticiones del
modelo activo:

1. Opción **5**: confirma la configuración sin gastar nada.
2. Opción **2**: una petición; si responde, hay cuota disponible.
3. Opción **1**: tres peticiones; la aplicación completa.
4. Opción **4**: nueve peticiones; genera `prompts/registro_resultados.json`.

La opción 3 gasta 3 peticiones de cada uno de los dos modelos.

---

## Estructura de carpetas

- `src/` : código fuente.
  - `main.py` : punto de entrada; el menú de la aplicación.
  - `consumir_gemini.py` : módulo común. Arma, envía e interpreta las
    peticiones a Gemini, con manejo de errores y cálculo de costo. Los precios
    se definen solo acá; los demás archivos los importan.
  - `comparar_modelos.py` : mide latencia y costo real de dos modelos.
- `prompts/` : banco de prompts y su validación.
  - `banco.py` : las tres tareas, cada una con su prompt de sistema, un ejemplo
    de entrada y las claves que debe traer la respuesta.
  - `test_consistencia.py` : repite cada prompt y mide qué tan seguido entrega
    un JSON válido. Deja el resultado en `registro_resultados.json`.
- `docs/` : documentación técnica.
  - `diagrama_miniaplicacion.png` : el flujo completo de una petición de la miniaplicación.
  - `decision-arquitectura.md` : por qué se eligió el modelo que usa la aplicación.
  - `ficha_diseno_funcional.md` : ficha de diseño del proyecto final, un analista de alertas de Suricata.
  - `diagrama_arquitectura.png` : arquitectura del proyecto final.
  - `revision_alcance.md` : revisión del alcance de la ficha, con la decisión sobre cada hallazgo.
  - `registro_pruebas.md` : registro de las pruebas del servicio, con una fila por caso; lo escribe `registrar_pruebas.py`.
  - `bitacora_ajustes.md` : línea de base de los escenarios de extremo a extremo y una fila por cada iteración de ajuste, con su cifra antes y después.
  - `registro_ejecucion.md` : registro de la ejecución completa; la zona entre marcas la escribe `registrar_ejecucion.py` y las tres secciones de abajo se escriben a mano.
  - `respaldos.md` : inventario de las piezas de la solución; deja escrito que ninguna usa un componente de respaldo y qué pasa cuando el modelo no está disponible.
  - `matriz_modelo.md` y `matriz_pruebas.md` : registro de la última ejecución de cada Matriz de Pruebas, con su huella y el hallazgo de cada falla; los escribe `ejecutar_matriz.py --escribir`.
  - `api.md` : referencia de la API, con la respuesta de cada ejemplo; la escribe `generar_api_md.py` ejecutando los ejemplos contra el servicio.
  - `decisiones.md` y `limitaciones.md` : las decisiones de arquitectura, con lo que se descartó y lo que cuesta cada una, y las limitaciones conocidas, con su origen, su riesgo y lo que se decidió.
  - `diario_de_friccion.md` : lo que le faltó a quien siguió el proyecto con un README de seis líneas, con la sección del README que resuelve cada fricción.
  - `registro_alucinaciones.md` : resultado de las sondas de alucinación y revisión de tres respuestas de Gemini; lo escribe `registrar_alucinaciones.py --reales --escribir`.
  - `matriz_riesgos.md` : matriz de riesgos del analista de alertas, ordenada por el riesgo que queda, con su huella; la escribe `riesgos.py --escribir`.
- `servicio/` : servicio FastAPI del proyecto final (`config.py`, `esquemas.py`, `contratos.py`, `cadena.py`, `seguridad.py`, `fundamentacion.py`, `agente.py`, `logica.py`, `errores.py` y `main.py`); se arranca con `uvicorn servicio.main:app --env-file .env`.
- `datos/` : alertas de prueba capturadas en el laboratorio y procedimiento de cada firma.
- `laboratorio/` : segundo archivo de composición, con la red aislada del atacante, la víctima, Suricata y el bloqueador; produce las alertas en vivo y sirvió para capturar las de prueba.
- `tests/` : pruebas automatizadas del servicio; `test_api.py` ejecuta la tabla de casos con `python -m pytest -q`, `tests/parciales/` trae las pruebas de cada componente, sin red ni clave, y `tests/modelo/` las de la cadena completa con Gemini.
- `diagnostico.py` : ejecuta la cadena paso a paso para una alerta y muestra la forma de lo que entrega cada componente.
- `verificar_defectos.py` y `verificar_parciales.py` : introducen un defecto en una copia para ver si una prueba lo detecta, y comprueban que el plan de `docs/pruebas_parciales.md` y sus pruebas cumplen las reglas.
- `escenarios.py` y `ejecutar_escenarios.py` : escenarios de extremo a extremo, cada uno una alerta con lo que se espera de su análisis, y el script que los envía por la interfaz a la solución levantada con Docker Compose.
- `verificar_ejecucion.py` : comprueba la forma de los escenarios y de la bitácora, que la solución responde, que los escenarios se cumplen y que dos corridas dan lo mismo que anota la bitácora.
- `registrar_ejecucion.py` : ejecuta los escenarios y las pruebas contra la solución levantada y escribe la zona automática de `docs/registro_ejecucion.md`, sin tocar lo escrito a mano.
- `verificar_registro.py` : comprueba seis condiciones del registro: estructura, secciones escritas, commit vigente, cifras coherentes, respaldos declarados y ausencia de secretos.
- `matriz_modelo.py` y `matriz_pruebas.py` : las dos Matrices de Pruebas de la API; cada escenario declara la petición, lo esperado y el requisito de la ficha que cubre.
- `ejecutar_matriz.py`, `verificar_matriz.py` y `mirar.py` : ejecuta una matriz contra la aplicación en memoria o contra un servicio en marcha, comprueba seis reglas de la matriz y su registro, y muestra la respuesta a una petición suelta.
- `alucinaciones.py` y `registrar_alucinaciones.py` : sondas de alucinación, que son respuestas inventadas escritas a mano, y el script que les aplica las reglas de fundamentación y escribe el registro; con `--reales` revisa además tres respuestas de Gemini.
- `ataques.py` y `verificar_mitigaciones.py` : matriz de ataques, con alertas que traen una orden para el modelo y alertas legítimas parecidas, y el verificador que las pasa por el servicio y comprueba además las sondas y las fugas de datos.
- `riesgos.py` y `verificar_riesgos.py` : matriz de riesgos del analista de alertas y el verificador que ejecuta la evidencia de cada riesgo. La matriz del módulo 2 es `matriz_riesgos.py`.
- `contar_friccion.py` : cuenta las fricciones del diario por sección y comprueba que el README tenga cada sección que el diario pide.
- `verificar_readme.py` y `probar_en_frio.py` : cruza el README con el proyecto en ocho comprobaciones, y sigue los pasos del README sobre un clon limpio del repositorio.
- `ejemplos_api.py` y `generar_api_md.py` : ejemplos de cada operación de la API y el script que los ejecuta para escribir `docs/api.md`; con `--comprobar` dice si el documento sigue al día.
- `transferencia.py`, `registrar_transferencia.py` y `verificar_transferencia.py` : lo anotado en la prueba de transferencia, el script que escribe `docs/prueba_transferencia.md` y el verificador de ese registro.
- `verificar_decisiones.py` : cruza las decisiones y las limitaciones con el README, la matriz de riesgos y las limitaciones que el código declara.
- `postman/` y `.postman/` : configuración de la extensión Postman de VS Code.
- `verificar_servicio.py` : ejecuta contra el servicio los criterios de aceptación de la ficha.
- `casos.py` : tabla de casos válidos e inválidos del servicio.
- `cliente_externo.py` : ejecuta la tabla de casos contra el servicio en marcha, por HTTP.
- `registrar_pruebas.py` : comprueba la cobertura de la tabla y escribe el registro de pruebas.
- `pytest.ini` : configuración de pytest; sin indicar una ruta, `python -m pytest -q` ejecuta solo las pruebas de `tests/`.
- `Dockerfile` : receta de la imagen de Docker del servicio; se construye con `docker build -t analista-alertas:0.2 .` y se ejecuta con `docker run -d --name analista -p 8000:8000 analista-alertas:0.2`.
- `.dockerignore` : lo que Docker no debe copiar a la imagen (`.env`, `.git`, el entorno virtual, cachés, pruebas y documentación).
- `verificar_dockerfile.py` : comprueba siete reglas del Dockerfile sin construir la imagen.
- `verificar_imagen.py` : ejecuta la imagen en un contenedor y comprueba que responde, que no corre como administrador, que no lleva claves dentro, que pasa la tabla de casos y que se declara sana; se usa con `python verificar_imagen.py`, que toma la clave del archivo `.env`.
- `variables_entorno.py` : verifica que el `.env` se cargue, sin mostrar la llave.
- `requirements.txt` : librerías que el servicio usa al ejecutarse, con la versión fija; son las únicas que instala la imagen de Docker.
- `requirements-dev.txt` : entorno local completo, con la versión fija: incluye `requirements.txt` y suma las librerías de prueba y las de los módulos anteriores; se instala con `pip install -r requirements-dev.txt`.
- `.env.example` : plantilla de las variables de entorno, sin valores reales.
- `.gitignore` : lo que Git no debe subir (`.env`, el entorno virtual, cachés).

---

## Reglas que se mantienen durante todo el programa

- Ningún secreto (contraseña, llave de API, token) va escrito directamente en el
  código ni en ningún archivo que se suba al repositorio.
- Cada proyecto nuevo tiene su propio entorno virtual: no se comparten
  dependencias entre proyectos distintos.
- Todo el trabajo que se entrega en este programa vive en un repositorio de
  GitHub, sin excepción.

## Gate 2: servicio RAG integrado

`servicio_rag.py` reúne en un solo flujo la indexación, la recuperación con citas, el filtro de inyección, el logging con trace_id, el registro de consumo y el punto de supervisión humana.

### Instalación desde cero

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

Después se edita `.env` y se pone la clave real en la línea de `GEMINI_API_KEY`, después del signo igual. El archivo `.env` está en `.gitignore` y no se sube al repositorio (se comprueba con `git check-ignore .env`).

### Indexar el corpus

```
python indexar_corpus.py
```

Crea o completa el índice en `vectorstore/`. Es incremental: solo calcula embeddings de los chunks cuyo id todavía no está en el índice, así que se puede correr varias veces sin duplicar nada. Con el índice completo informa "Chunks agregados: 0".

El corpus son 5 textos sobre la miniaplicación de Gemini, escritos en la lista `corpus` de `indexar_corpus.py`. No son archivos aparte: cada texto se indexa con un nombre de fuente en su metadata, que es el que aparece en las citas ("Fuentes: doc0.md").

| Fuente | Texto |
|---|---|
| doc0.md | El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente. |
| doc1.md | Los errores de autenticacion nunca se reintentan: fallan de inmediato con un ValueError. |
| doc2.md | El costo de cada llamada se calcula a partir de totalTokenCount y la tarifa vigente por cada 1000 tokens. |
| doc3.md | El agente de la Unidad 2.4 decide por si mismo que herramienta usar, segun la descripcion de cada una. |
| doc4.md | Las pruebas unitarias del cliente usan mocks, de forma que la suite completa corre en menos de un segundo. |

### Verificar el entorno

```
python verificar_entorno.py
```

Muestra la versión de cada paquete, si `GEMINI_API_KEY` está definida (sin imprimirla) y si el índice existe. Debe terminar con "Entorno listo para la corrida final"; si falta algo, termina con una línea "Pendiente: ..." que dice qué corregir.

### Corrida de punta a punta

```
python servicio_rag.py
```

Hace una consulta con la pregunta de ejemplo ("que hace el cliente si una llamada tarda demasiado") y muestra, en orden:

1. Un log JSON por evento. Las etapas de la consulta comparten el mismo trace_id; el arranque y la supervisión tienen el suyo.
2. La respuesta completa del servicio: el texto con su línea "Fuentes: docN.md", la lista de fuentes, el trace_id y la auditoría de la consulta.
3. El punto de supervisión humana: muestra qué cambia en la versión nueva del prompt, el grafo se pausa y pide aprobarla (`s` o `n`).

Termina con "Proceso terminado sin errores." y código de salida 0.

Si se aprueba, la versión nueva queda activa en `prompt_activo.json` y las consultas siguientes la usan: su huella aparece en el evento `consulta_recibida`, y una segunda corrida informa que no hay nada pendiente de aprobar. Para volver a la versión original se borra `prompt_activo.json`.

La misma corrida con otra pregunta:

```
python servicio_rag.py "como se calcula el costo de una llamada"
```

### Consola interactiva

```
python servicio_rag.py --consola
```

Sirve para hacer varias preguntas seguidas. Cada respuesta termina con "Fuentes: docN.md" y una línea con el trace_id, los tokens y el tiempo de la consulta. Los logs no se muestran en pantalla.

| Comando | Qué hace |
|---|---|
| `/prompt` | Muestra qué cambia en la versión nueva del prompt, pausa el grafo de supervisión y espera `s` o `n` |
| `/auditoria` | Muestra los eventos registrados de la última consulta |
| `/ayuda` | Lista los comandos |
| `/salir` | Termina la consola (también Ctrl+D o Ctrl+C) |

### Logs

Todas las ejecuciones escriben en `logs/servicio_rag.jsonl`, un JSON por evento. Nunca guardan el texto de la pregunta ni el de los documentos: solo longitudes, conteos, nombres de archivo, huellas de prompt, tokens y tiempos. La carpeta `logs/` y el archivo `prompt_activo.json` están en `.gitignore`.

### Pruebas de los cuatro criterios no compensables

```
python -m pytest test_gate2.py -v
```

| Prueba | Criterio |
|---|---|
| test_1_pipeline_sin_excepciones | El servicio indexa, recupera y responde sin excepciones |
| test_2_respuesta_cita_fuente | La respuesta nombra la fuente que la respalda |
| test_3_logs_sin_contenido_crudo | Los logs no contienen la consulta ni datos personales |
| test_4_supervision_pausa_y_reanuda | El punto de supervisión se pausa y retoma con una decisión |

Las pruebas 1 a 3 hacen una consulta real a Gemini cada una, con una pregunta que se responde con `doc0.md` y un correo de prueba que no debe aparecer en los logs.

El resto de las pruebas del repositorio no llaman a la API. El punto pide las de toda la carpeta; sin él, pytest ejecuta solo las de `tests/`:

```
python -m pytest -q . --ignore=test_gate2.py
```

### Dónde verificar cada pieza

| Pieza | Archivos | Evidencia |
|---|---|---|
| Indexación con índice persistido y actualización incremental | `indexar_corpus.py` | `vectorstore/`; ids explícitos `doc0` a `doc4`; con el índice completo informa "Chunks agregados: 0" |
| Recuperación con cita de fuente | `servicio_rag.py`, `recuperacion.py` | Cada respuesta termina con "Fuentes: docN.md" (test_2) |
| Precisión y exhaustividad sobre el corpus propio | `evaluacion_recuperacion.py` | `resultados_evaluacion.txt`: 9 preguntas etiquetadas a mano, precisión 0.296 y recall 1.000 con k=3 |
| Costo y latencia por consulta | `servicio_rag.py` (evento `consumo_llm`), `registro_rag.py`, `leer_registros.py` | `registros_latencia_costo.jsonl`: 4 corridas reales del 2026-12-08, con preguntas del conjunto de evaluación (sin datos personales); la corrida final del registro del ensayo |
| Decisión de personalización | `decision_personalizacion.md`, `decision.py`, `dataset_tuning.py`, `muestra_formato.py` | Tabla de criterios y puntaje más abajo. `decision.py` regenera el documento como esqueleto al ejecutarlo, así que no hace falta correrlo |
| Logging estructurado con trace_id y consumo | `logging_rag.py`, `servicio_rag.py` | `logs/servicio_rag.jsonl`; test_3 |
| Filtro de inyección sobre la interfaz real (`Document.page_content`) | `servicio_rag.py`, `logging_rag.py` | Registro del ensayo funcional |
| Versiones de prompt y supervisión humana | `registro_prompts.py`, `grafo_supervision.py`, `servicio_rag.py` | Huellas 849809fdf663 y c10e71aebf9d; la corrida se pausa y espera `s` o `n`; test_4 |
| Matriz de riesgos | `matriz_riesgos.py` | Tabla más abajo |
| Entorno | `verificar_entorno.py` | "Entorno listo para la corrida final" |
| Autoevaluación | `autoevaluacion_gate2.py` | Promedio 87.0 y los cuatro criterios en True |

### Matriz de riesgos

Salida de `python matriz_riesgos.py`, con la mitigación de cada riesgo y el punto de supervisión de cada riesgo ALTO (en el código va como comentario sobre cada fila):

| Riesgo | Probabilidad × impacto | Categoría | Mitigación | Punto de supervisión |
|---|---|---|---|---|
| Datos personales del usuario guardados en los logs con el mensaje completo | 3 × 4 = 12 | ALTO | `servicio_rag.py` registra solo longitudes, conteos y huellas (Bloque 31); test_3 lo comprueba | Antes de compartir `logs/servicio_rag.jsonl`, una persona corre `test_gate2.py` (test_3) y revisa el archivo |
| Clave GEMINI_API_KEY subida al repositorio dentro de .env o .env.example | 2 × 5 = 10 | ALTO | `.env` fuera del repositorio y `.env.example` sin clave real | Revisar `git diff --cached` antes de cada push |
| Cambio del prompt del flujo RAG sin registro hace que las respuestas dejen de citar fuentes | 3 × 3 = 9 | ALTO | `RegistroDePrompts` con huella y diff + punto de supervisión (Bloque 32) | `interrupt()` de `grafo_supervision.py` antes de activar la versión; `servicio_rag.py` solo usa la versión nueva si una persona la aprueba |
| Inyección de prompt vía documento recuperado del vector store | 2 × 4 = 8 | MEDIO | `filtrar_documentos_sospechosos` en `servicio_rag.py` sobre el `page_content` de cada Document (Bloque 31) y prompt v2 anti-inyección (Bloque 32) | No requiere (MEDIO) |
| Cuota diaria del plan gratuito agotada (429) deja mensajes sin respuesta | 4 × 2 = 8 | MEDIO | `procesar_mensaje_seguro` y respuesta genérica de respaldo (Bloque 20) | No requiere (MEDIO) |
| Clasificación con formato inconsistente ('queja.') manda el mensaje a la ruta equivocada | 2 × 3 = 6 | MEDIO | Normalización `.strip().lower()` y ruta por defecto (Bloques 19-20); dataset validado para PEFT (Bloque 29) | No requiere (MEDIO) |
| El fallback de la ruta de queja oculta una falla real y siempre responde genérico | 2 × 2 = 4 | MEDIO | `logger.error` en `procesar_mensaje_seguro` (Bloque 20) | No requiere (MEDIO) |

`esta_en_el_limite` marca las 7 filas para revisar con otra persona: con la escala de 1 a 5, un punto más o menos de probabilidad o de impacto cambia la categoría de cada una.

### Decisión de personalización

Criterios del método aplicados al paso de clasificación de `enrutamiento.py`, con la evidencia de cada respuesta:

| Clave | Es True si | Evidencia | Valor |
|---|---|---|---|
| informacion_cambia_seguido | El contenido cambia al menos una vez al mes | Las 3 categorías son fijas; 0 fuentes cambiaron en los últimos 3 meses | False |
| problema_de_formato_o_tono | 3 o más de 20 respuestas no cumplen el formato o el tono | 0 de 20 fuera de formato después de `.strip().lower()` (`muestra_formato.py`) | False |
| dataset_grande_y_de_calidad | 200 o más ejemplos etiquetados y 20 al azar sin etiquetas contradictorias | 12 ejemplos en `dataset_tuning.py`, 4 por categoría y sin problemas al validar | False |
| presupuesto_limitado_o_iterar_rapido | Máximo 2 intentos de entrenamiento, o ver el efecto en menos de un día | Plan gratuito de Gemini: no más de 2 entrenamientos | True |
| necesita_multiples_variantes | 2 o más versiones del modelo | Un solo clasificador para todo el sistema | False |

Puntaje de `recomendar_estrategia`: RAG 2, PEFT 1, fine-tuning completo 0 (solo suma la clave de presupuesto). La decisión, fundamentada en `decision_personalizacion.md`, es no personalizar por ahora: los 2 puntos de RAG vienen solo del presupuesto y al clasificador no le falta información que indexar. Si en una muestra futura fallan 3 o más de 20 respuestas después de normalizar, el método da PEFT 3, RAG 2 y fine-tuning 1.

### Registro del ensayo funcional

- Fecha: 2026-12-08
- Encontrado: el filtro de inyección leía `d.contenido` (estructura de prueba propia); el retriever real devuelve `Document` con `d.page_content`.
  Corregido: el servicio filtra sobre `page_content` y registra la fuente de cada documento descartado.
- Encontrado: `gemini-3.1-flash-lite` devuelve `content` como lista de bloques, no como texto.
  Corregido: el servicio usa `mensaje.text`.
- Encontrado: el prompt cita con números `[1]`, que no dicen de qué archivo salió la información.
  Corregido: el servicio traduce cada `[N]` al archivo con el mapa de `formatear_contexto` y agrega "Fuentes: docN.md" a la respuesta.
- Encontrado: volver a correr `indexar_corpus.py` duplicaba el índice.
  Corregido: indexación incremental por id; con el índice completo no se llama a la API.
- Encontrado: `requirements.txt` no declaraba `langgraph` ni `langchain-classic`.
  Corregido: agregados.
- Encontrado: las librerías HTTP y de Google registran cada petición en los logs.
  Corregido: esos loggers quedan en nivel WARNING dentro del servicio.
- Resultado tras las correcciones: corrida real sin Traceback y con código de salida 0; la respuesta cita `doc0.md`; la supervisión se pausó y se aprobó; `test_gate2.py`: 4 passed.

Segunda revisión, 2026-12-09:

- Encontrado: `python servicio_rag.py` respondía solo una pregunta fija escrita en el código, y aprobar la versión nueva del prompt no cambiaba el prompt en uso.
  Corregido: la corrida acepta una pregunta propia, hay una consola interactiva (`--consola`) y la versión aprobada pasa a usarse (`prompt_activo.json`).
- Encontrado: el log de arranque del servicio salía con `trace_id: null`.
  Corregido: el arranque tiene su propio trace_id.
- Encontrado: `dataset_tuning.py` tenía una línea `clear` al final; al importarlo daba `NameError` y `python -m pytest` no llegaba a correr.
  Corregido: restaurado a la versión del Bloque 29.
- Encontrado: la matriz de riesgos decía que el filtro de inyección aún no estaba conectado, y el riesgo ALTO de datos en logs no tenía un punto de supervisión concreto.
  Corregido: textos actualizados; probabilidades, impactos y categorías sin cambios.
- Encontrado: este README pedía verificar el entorno antes de indexar; en una copia recién clonada eso terminaba en "Pendiente: indexar el corpus".
  Corregido: primero se indexa y después se verifica.
- Corrida final, en el estado que se entrega: `verificar_entorno.py` terminó con "Entorno listo para la corrida final"; `test_gate2.py`: 4 passed; resto de las pruebas: 22 passed. `python servicio_rag.py` corrió sin Traceback y terminó con "Proceso terminado sin errores." (código de salida 0): la respuesta cita `doc0.md`; el consumo fue de 170 tokens (149 de entrada y 21 de salida); la recuperación tardó 0.44 s y la generación 53.9 s (en las 4 corridas del Bloque 28, la generación tardó entre 1.6 y 3.8 s); la supervisión se pausó y se aprobó (`aprobado: True`).

### Autoevaluación

```
python autoevaluacion_gate2.py
```

Calcula el promedio ponderado de la rúbrica con la estimación propia de cada dimensión y confirma por separado los cuatro criterios no compensables.
