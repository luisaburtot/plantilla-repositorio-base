# Decision de personalizacion

## 1. El problema
El paso de clasificacion de enrutamiento.py debe responder siempre con una sola palabra exacta: pregunta, queja o sugerencia. Clasifique 20 mensajes reales de soporte (7 preguntas, 7 quejas y 6 sugerencias): el modelo eligio la categoria correcta en los 20. Antes de normalizar, 19 de 20 respuestas venian con mayuscula inicial ("Queja" en vez de "queja"); despues de la normalizacion .strip().lower() que ya hace el codigo, 0 de 20 quedaron fuera de formato.

## 2. Resultado del metodo de decision
- RAG: 2 puntos
- PEFT: 1 puntos
- Fine-tuning completo: 0 puntos

Gano RAG, sin empate. Respuestas usadas, con su evidencia:
- informacion_cambia_seguido: False. Las 3 categorias son fijas; 0 fuentes cambiaron en los ultimos 3 meses.
- problema_de_formato_o_tono: False. 0 de 20 respuestas fuera de formato despues de normalizar (umbral: 3 o mas).
- dataset_grande_y_de_calidad: False. Tengo 12 ejemplos etiquetados en dataset_tuning.py, menos de 200.
- presupuesto_limitado_o_iterar_rapido: True. Uso el plan gratuito de Gemini; no puedo pagar mas de 2 entrenamientos.
- necesita_multiples_variantes: False. Un solo clasificador para todo el sistema.

## 3. Tecnica elegida y por que
El puntaje da RAG, pero no lo elijo: sus 2 puntos vienen solo de la pregunta de presupuesto, y al clasificador no le falta ninguna informacion que indexar. Revise las cinco respuestas por si alguna estaba mal evaluada, y la evidencia se sostiene: el unico desvio observado (la mayuscula inicial) ya lo resuelve una linea de codigo, sin entrenar nada. Mi decision es no personalizar el modelo por ahora y mantener la normalizacion actual.

Sensibilidad: la respuesta que cambia el resultado es problema_de_formato_o_tono. Si en una muestra futura de 20 mensajes fallan 3 o mas despues de normalizar, el metodo da PEFT 3, RAG 2, Fine-tuning 1, y la tecnica elegida pasaria a ser PEFT.

## 4. Que necesitarias para ejecutarla
Hoy no hace falta ejecutar ninguna personalizacion: 0 documentos por indexar y 0 entrenamientos. Lo que si queda planificado es repetir la muestra de 20 mensajes cada vez que cambie el modelo o el prompt de clasificacion. Si esa muestra llega a 3 o mas fallas y paso a PEFT: tengo 12 ejemplos etiquetados (4 por categoria) y quiero al menos 30 por categoria (90 en total), asi que me faltan 78 ejemplos, unas 6,5 horas de etiquetado a 5 minutos por ejemplo.
