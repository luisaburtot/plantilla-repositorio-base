# Prueba de transferencia

Fecha: 2026-12-20
Lector: el propio autor, en autoevaluación, en Linux Mint
Meta: llegar a la primera respuesta en 30 minutos o menos y sin preguntas.
Huella del registro: 4e9decc3847e

## Pasadas

| Pasada | Minutos | Preguntas al autor | Resultado |
|--------|---------|--------------------|-----------|
| 1 | 32 | 3 | no cumple |

## Observaciones

| ID | Pasada | Momento | Que paso | Causa | Arreglo | Estado |
|----|--------|---------|----------|-------|---------|--------|
| T-01 | 1 | empezar | Con el proyecto recién clonado pasó 12 minutos sin escribir ningún comando del proyecto. Escribió "sigue" y recibió "command not found". Preguntó al autor qué tenía que hacer. | documentacion | Sección "Inicio rápido" al principio del README: los pasos en orden, cada uno con el comando que se copia. | resuelta |
| T-02 | 1 | empezar | Pidió al autor los comandos exactos de las cinco tareas, y el autor se los dictó. | documentacion | El inicio rápido trae los comandos exactos para arrancar, comprobar, pedir un análisis y consultar su bloqueo, y una tabla con lo que debe responder cada alerta de prueba. | resuelta |
| T-03 | 1 | pedir un análisis | Pegó los comandos que le dictó el autor en otra terminal, donde no existía la ayuda de la sesión que escribe la clave, y levantó la solución con el .env recién copiado del ejemplo. /salud respondió "sin clave" y los análisis respondieron 503: "Falta la variable de entorno GEMINI_API_KEY". No siguió y envió la salida al autor. | entorno | El inicio rápido dice cómo escribir la clave a mano, con un editor, y qué hacer si /salud dice "sin clave": escribirla y repetir el paso que levanta la solución. | resuelta |
