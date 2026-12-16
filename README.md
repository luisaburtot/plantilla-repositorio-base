# Analista de alertas

Proyecto final de la Especialización en Desarrollo con IA Generativa (Accenture).

Servicio que lista las alertas de un detector de intrusos (Suricata), analiza
cada una con el procedimiento de su firma, cita el procedimiento que respalda
el análisis y lleva la decisión de bloqueo de la dirección de origen. Trae una
interfaz web mínima para probarlo. Las alertas y los procedimientos de este
repositorio son datos de prueba.

## Requisitos

- Docker con Compose. Comprueba con `docker compose version`.
- Los puertos 8000 y 8080 libres en tu equipo.
- Opcional, para ejecutar los verificadores: Python 3.11 o superior y las
  librerías de `requirements-dev.txt`.

## Configuración

1. Copia el archivo de ejemplo: `cp .env.example .env`. En el Símbolo del
   sistema de Windows es `copy .env.example .env`.
2. Completa los valores en `.env`. El archivo `.env` no se sube a git. Con
   los valores que trae la copia, la solución ya arranca.

- `GEMINI_API_KEY` (secreto): clave de la API de Gemini. Se crea en Google
  AI Studio, en https://aistudio.google.com/apikey. Puede quedar vacía: el
  servicio arranca y `/salud` dice "sin clave".
- `ENTORNO` (configuración): `desarrollo` o `produccion`. Por omisión,
  `desarrollo`.
- `MODO_DECISION` (configuración): `supervisado` o `automatico`. En
  `supervisado` todo bloqueo espera la decisión de una persona; en
  `automatico` el servicio aprueba los bloqueos que el procedimiento de la
  firma autoriza. Por omisión, `supervisado`.
- `AI_MODEL` (configuración): modelo que usan los scripts de los módulos
  anteriores. El servicio de alertas no la lee: se deja como viene.

## Cómo arrancar

Desde la raíz del repositorio:

```
docker compose up -d --build
```

La primera vez construye las dos imágenes y tarda unos minutos. Cuando
termina, la solución queda en estas direcciones:

- API y su documentación: http://127.0.0.1:8000/docs
- Interfaz web: http://127.0.0.1:8080

## Cómo comprobar que funciona

1. `docker compose ps` debe mostrar `api` e `interfaz` en `healthy`.
2. Abre http://127.0.0.1:8080, escribe A-001 y pulsa Analizar: debe aparecer
   un análisis con la acción "bloquear" y, en "fuentes", el procedimiento
   P-01, que es el archivo `datos/procedimientos/P-01.md`. Los datos de
   prueba traen las alertas A-001 a A-010.
3. Desde la terminal, `curl -s http://127.0.0.1:8000/salud` debe devolver
   `{"estado":"ok","entorno":"desarrollo","modelo":"sin clave"}`. Si
   escribiste una clave en `.env`, dice "configurado" en lugar de "sin
   clave".
4. Opcional: los verificadores. Necesitan Python y las librerías de
   desarrollo, que incluyen las de los módulos anteriores y tardan unos
   minutos en instalarse. Desde la raíz del repositorio:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python verificar_stack.py
python buscar_secretos.py analista-alertas/api:0.3
```

En Windows la activación es `.venv\Scripts\activate` y el primer comando
empieza con `python` en lugar de `python3`. El cuarto comando levanta la
solución, pasa la tabla de casos contra la API y la apaga: debe terminar con
"7 de 7 comprobaciones cumplidas". El quinto busca claves en los archivos, en
git y en la imagen: debe terminar con "5 de 5 comprobaciones cumplidas". Como
el cuarto deja la solución apagada, vuelve a levantarla con el comando de la
sección anterior si quieres seguir usándola.

## Cómo detener

```
docker compose down
```

Detiene y elimina los contenedores y la red de la solución. Las imágenes
quedan en el equipo para la próxima vez. Después, `docker compose ps -a` no
debe mostrar ningún contenedor.

## Problemas frecuentes

- **Bind for 0.0.0.0:8000 failed: port is already allocated**, o **address
  already in use**. Otro programa usa el puerto. Detenlo, o cambia el número
  de la izquierda en `ports` de `compose.yaml` y usa ese número en las
  direcciones de este documento y al inicio de `verificar_stack.py`.
- **`/salud` dice "sin clave".** Es normal si no definiste `GEMINI_API_KEY`
  en `.env`. Si la definiste, recrea los contenedores con
  `docker compose up -d`.
- **La interfaz responde 502.** La API no está disponible: mira
  `docker compose logs api`.
- **La interfaz responde 404 con "no_encontrado".** Esa alerta no existe en
  los datos de prueba.
- **La interfaz responde 422 con "entrada_invalida".** El identificador no
  tiene el formato A-000: la letra A, un guion y al menos tres cifras.
- **Quieres validar `compose.yaml`.** Usa `docker compose config --quiet`,
  que no imprime nada si el archivo es válido. Sin `--quiet`, ese comando
  imprime el archivo con los valores de tu `.env` ya resueltos, incluida
  la clave.

## Verificación cruzada

Otra persona revisa este despliegue siguiendo solo este README. La pauta,
con sus reglas y sus seis criterios, está en
`docs/pauta_verificacion_cruzada.md`, y el resultado se registra en
`docs/verificacion_cruzada.md`.

## Qué hay en el repositorio

- `servicio/`: la API, con sus rutas, esquemas, errores, lógica y
  configuración.
- `interfaz/`: la página web y la receta de su imagen.
- `datos/`: las alertas de prueba, en el formato de Suricata, y un
  procedimiento por firma.
- `compose.yaml`, `Dockerfile` e `interfaz/Dockerfile`: cómo se construye y
  se levanta la solución.
- `casos.py`, `cliente_externo.py` y `tests/`: la tabla de casos de la API y
  sus pruebas.
- `verificar_dockerfile.py`, `verificar_imagen.py`, `verificar_servicio.py`,
  `verificar_stack.py`, `buscar_secretos.py` y `verificar_entrega.py`: las
  comprobaciones ejecutables de cada entrega.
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

Para ver una entrega en particular: https://github.com/luisaburtot/plantilla-repositorio-base/tree/U2.6-Bloque30 (se cambia el nombre de la etiqueta al final).
