# Verificación cruzada del despliegue
Revisor: Luis Aburto (autorrevisión)
Repositorio revisado: plantilla-repositorio-base (rama main)
Fecha: 2026-12-15
Se siguió únicamente: README.md

## Resultado por criterio
- VC-1 (clon limpio): PASA - git clone https://github.com/luisaburtot/plantilla-repositorio-base.git en la carpeta nueva /home/pc/revision-limpia; docker compose up -d --build construyó analista-alertas/api:0.3 y analista-alertas/interfaz:0.1 solo con los archivos del clon (23 pasos, con las capas tomadas de la caché de construcción).
- VC-2 (configuración documentada): PASA - cp .env.example .env, como indica el README, que explica las cuatro variables y de dónde sale la clave; con la copia sin editar la solución arrancó y /salud respondió "sin clave".
- VC-3 (arranque con un comando): PASA - docker compose up -d --build terminó con "up 5/5": las dos imágenes, la red, api en Healthy e interfaz en Started.
- VC-4 (servicios sanos y alcanzables): PASA - docker compose ps mostró api e interfaz en healthy, con los puertos 8000 y 8080; curl -s http://127.0.0.1:8000/salud devolvió {"estado":"ok","entorno":"desarrollo","modelo":"sin clave"}; verificar_stack.py confirmó que la interfaz llega a la API (STK-5, estado 200).
- VC-5 (comportamiento verificable): PASA - python verificar_stack.py terminó con "7 de 7 comprobaciones cumplidas", con 18 de 18 casos de la tabla contra la API.
- VC-6 (sin secretos y apagado limpio): PASA - python buscar_secretos.py analista-alertas/api:0.3 terminó con "5 de 5 comprobaciones cumplidas"; después de docker compose down, docker compose ps -a no mostró ningún contenedor.

## Hallazgos
- Hallazgo 1 (VC-4): el primer docker compose ps, ejecutado justo después de arrancar, mostró la interfaz en "health: starting"; el README dice que debe aparecer en healthy y no avisa que hay que esperar unos segundos. Al repetirlo medio minuto después, los dos servicios estaban en healthy.
  Decisión: aplazado - la espera es de pocos segundos y no impide seguir; la aclaración se agrega en la próxima revisión del README.
