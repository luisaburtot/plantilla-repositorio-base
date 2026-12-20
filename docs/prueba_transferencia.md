# Prueba de transferencia

Fecha: 2026-12-20
Lector: el propio autor, en autoevaluación, en Linux Mint
Meta: llegar a la primera respuesta en 30 minutos o menos y sin preguntas.
Huella del registro: acc5db07e557

## Pasadas

| Pasada | Minutos | Preguntas al autor | Resultado |
|--------|---------|--------------------|-----------|
| 1 | 32 | 3 | no cumple |
| 2 | 10 | 2 | no cumple |
| 3 | 2 | 0 | cumple |

## Observaciones

| ID | Pasada | Momento | Que paso | Causa | Arreglo | Estado |
|----|--------|---------|----------|-------|---------|--------|
| T-01 | 1 | empezar | Con el proyecto recién clonado pasó 12 minutos sin escribir ningún comando del proyecto. Escribió "sigue" y recibió "command not found". Preguntó al autor qué tenía que hacer. | documentacion | Sección "Inicio rápido" al principio del README: los pasos en orden, cada uno con el comando que se copia. | resuelta |
| T-02 | 1 | empezar | Pidió al autor los comandos exactos de las cinco tareas, y el autor se los dictó. | documentacion | El inicio rápido trae los comandos exactos para arrancar, comprobar, pedir un análisis y consultar su bloqueo, y una tabla con lo que debe responder cada alerta de prueba. | resuelta |
| T-03 | 1 | pedir un análisis | Pegó los comandos que le dictó el autor en otra terminal, donde no existía la ayuda de la sesión que escribe la clave, y levantó la solución con el .env recién copiado del ejemplo. /salud respondió "sin clave" y los análisis respondieron 503: "Falta la variable de entorno GEMINI_API_KEY". No siguió y envió la salida al autor. | entorno | El inicio rápido dice cómo escribir la clave a mano, con un editor, y qué hacer si /salud dice "sin clave": escribirla y repetir el paso que levanta la solución. | resuelta |
| T-04 | 2 | empezar | Con la sesión recién abierta, pidió al autor que le dijera qué escribir en la terminal. El autor no dictó los comandos: respondió que estaban en el inicio rápido del README. Pasaron siete minutos y medio hasta la primera línea, y las dos primeras, "P-01" y "P-02", no eran comandos. | expectativa | El inicio rápido aclara que todo lo que hay que escribir en la terminal está en sus pasos y que no hace falta pedir ningún otro dato. | resuelta |
| T-05 | 2 | empezar | Insistió en que el autor especificara qué comandos. El autor le indicó cuáles eran, sin escribirlos: los recuadros del inicio rápido, en orden, menos el del editor, y al final el de la alerta que no existe. | expectativa | El inicio rápido dice que sus pasos se hacen en orden, del 1 al 6, copiando el comando de cada uno. | resuelta |
| T-06 | 2 | crear el archivo de configuración | Al pegar el primer comando entraron caracteres de más delante y detrás, y la terminal respondió que no era un comando. Lo pegó otra vez, cinco segundos después, y funcionó. | entorno | El inicio rápido dice con qué teclas se pega en las terminales de Linux. | resuelta |
| T-07 | 2 | escribir la clave | Abrió el archivo .env con el editor, como dice el paso 2, cuando la sesión ya había escrito la clave. A los 34 segundos la ventana de la sesión se cerró con el editor abierto y la pasada quedó sin terminar. | entorno | El paso 2 dice que no hace falta si el archivo ya tiene la clave. | resuelta |
| T-08 | 3 | cerrar | Hizo los seis pasos numerados del inicio rápido y cerró la pasada. No pidió el análisis de una alerta que no existe ni el de otras dos alertas, que el README traía después de los pasos, sin número. La sesión le avisó de lo que faltaba y confirmó el cierre. | documentacion | El inicio rápido presenta lo que viene después del paso 6 como dos pruebas más: analizar otra alerta y pedir una que no existe. | resuelta |
