# Diario de fricción del caso modelo

Proyecto seguido: analista-ajeno, un clon de este repositorio con un README
de seis líneas. Cada fila es un momento en que me detuve o tuve que adivinar.

| Nº | Qué pasó | Qué faltaba | Sección |
|----|----------|-------------|---------|
| 1 | La raíz tiene cerca de ochenta entradas, sesenta de ellas archivos de Python de tres módulos del curso, y ninguna guía de cuáles son del servicio. | Qué hay en cada carpeta. | Estructura |
| 2 | El README solo decía "docker compose up". No supe si necesitaba Docker, qué versión de Python ni qué puertos. | Lo que hay que tener antes de empezar. | Requisitos |
| 3 | Con un entorno nuevo y "requirements.txt" instalado, pytest dijo "No module named pytest". | Los pasos de instalación. | Instalación |
| 4 | Instalé pytest a mano y tres archivos de pruebas no cargaron por librerías que faltaban. Hay dos archivos de requisitos y nada dice cuál. El de desarrollo instaló más de cien paquetes, con los de los módulos anteriores. | Qué archivo instalar, para qué y qué trae. | Instalación |
| 5 | Sin Docker no supe cómo arrancar. Lo encontré leyendo la última línea del Dockerfile. | El comando para arrancar sin contenedor. | Cómo arrancar |
| 6 | "/salud" respondió "ok", con "sin clave" y "ninguno". No supe si eso era un error ni qué debía ver. | Qué debe verse cuando todo va bien. | Cómo comprobar |
| 7 | Pedí un análisis y dio 503: faltaba GEMINI_API_KEY. El README no decía que hace falta una clave de Gemini ni de dónde sale. | Que hace falta una clave y conexión a internet. | Requisitos |
| 8 | El archivo ".env.example" estaba oculto, y de sus variables ninguna decía si es obligatoria ni cuál es su valor por omisión. | Cada variable, si es secreto y su valor por omisión. | Configuración |
| 9 | Escribí la clave en ".env", arranqué con el mismo comando y "/salud" siguió diciendo "sin clave". El servicio no lee ese archivo por su cuenta. | Cómo se le entrega el archivo .env al servicio. | Cómo arrancar |
| 10 | Pedí el análisis de la alerta 1 y dio 422. El formato A-000 solo aparecía en el mensaje de error. | Las operaciones y el formato del identificador. | Descripción |
| 11 | Envié la decisión de A-001 y dio 404, aunque la alerta existe. No supe que antes hay que pedir su análisis. | El orden en que se usan las operaciones. | Descripción |
| 12 | Pedí "/alertas?ruta=urgente" y llegaron las diez alertas, también las de ruta normal y baja. No supe si era un error. | Lo que se sabe que no hace. | Limitaciones |
| 13 | Aprobé el bloqueo y la respuesta dijo "aprobado" con "vence_en" 60. Nada explicaba si la dirección queda bloqueada de verdad. | Por qué fuera del laboratorio el bloqueo solo se anota. | Decisiones |
| 14 | Un análisis dio 503 con "Gemini no respondio" y un nombre de error entre paréntesis. No supe si era la clave, la cuota o la conexión. | Qué significa cada error del modelo y qué hacer. | Problemas frecuentes |
| 15 | Con el puerto ocupado, uvicorn dijo "address already in use". | Qué hacer cuando el puerto está ocupado. | Problemas frecuentes |
