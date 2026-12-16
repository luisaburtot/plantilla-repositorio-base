# Diagnósticos de fallos de integración

## Fallo 1: 500 al analizar una alerta

- Sintoma: la interfaz y la API responden 500 error_interno.
- Donde se rompio: recuperar entrego "contenido" en lugar de "texto".
- Causa: renombre de un campo sin actualizar el contrato.
- Arreglo: recuperar vuelve a devolver "texto".
- Que lo evita: exigir() en la frontera y test_contratos.py.
