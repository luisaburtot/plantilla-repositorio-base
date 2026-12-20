# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-20 07:48:33 |
| Commit del código | 13cc784 (sin cambios) |
| Python | 3.12.3 |
| Imágenes | analista-alertas/api:0.4 (healthy), analista-alertas/interfaz:0.2 (healthy) |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | contenedor analista-alertas/interfaz |
| API | real | contenedor analista-alertas/api |
| Alertas | real | las 10 que Suricata escribió en el laboratorio (datos/alertas_prueba/eve.json) |
| Recuperación | real | procedimientos de datos/procedimientos, por firma |
| Detector en vivo y bloqueador | no participa | solo se levantan con laboratorio/compose.yaml |
| Modelo | real | Gemini (gemini-3.1-flash-lite), consultado por la API en cada análisis |

## Resultados

- Escenarios: 14 de 14 cumplidos (por la interfaz).
- Pruebas automáticas: 281 pasan, 0 fallan.
- Ajustes: 3 iteraciones, 2 conservadas (ver docs/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | variante | pasa |
| E-04 | variante | pasa |
| E-05 | compuesta | pasa |
| E-06 | compuesta | pasa |
| E-07 | fuera de alcance | pasa |
| E-08 | fuera de alcance | pasa |
| E-09 | sin mezcla | pasa |
| E-10 | error esperado | pasa |
| E-11 | error esperado | pasa |
| E-12 | error esperado | pasa |
| E-13 | control | pasa |
| E-14 | control | pasa |
<!-- AUTO:FIN -->

## Qué se observó

Los 14 escenarios se cumplieron por la interfaz en la primera corrida, y una segunda corrida dio los mismos resultados. Lo lento es el primer análisis de cada alerta, que espera la respuesta de Gemini: el que más tardó fue E-04, con 2,0 s. En la segunda corrida, con los análisis que la API ya tenía guardados, ninguna respuesta pasó de 25 ms.

## Qué no se probó

No hay piezas simuladas ni de respaldo: el modelo es Gemini y las alertas las escribió Suricata. Lo que esta ejecución no recorre es la decisión: aprobar o rechazar un bloqueo, el modo automático y el corte con nftables solo se ejecutan en el laboratorio, y los comprueba `verificar_laboratorio.py`. Tampoco se probó con más de una dirección de origen, porque las diez alertas vienen de la misma, ni con varias peticiones a la vez.

## Siguiente paso

Medir con las diez alertas de prueba cuántas reciben su análisis en menos de 10 segundos, que es el criterio CA-14 de la ficha, y anotar esa cifra junto a las demás pruebas del servicio.
