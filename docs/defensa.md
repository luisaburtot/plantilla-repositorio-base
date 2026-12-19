# Guion de la defensa técnica

Duración total: 8 minutos, más las preguntas. Se habla a 130 palabras por
minuto; la demo se hace, no se lee. Es el guion del analista de alertas:
problema, arquitectura, riesgos y límites, demostración y cierre.

## 1. Problema (1 min)

Una empresa de seguridad privada vigila el tráfico de sus instalaciones con
Suricata, y cada alerta que salta la mira una persona: busca el
procedimiento de la firma y decide si bloquea el origen. Son muchas, la
respuesta tarda y cambia según quién esté de turno, y de noche no hay nadie.
Construí un analista que lista las alertas y se las entrega a un agente:
consulta a Gemini con el procedimiento de la firma, lo cita y lleva la
decisión de bloqueo. Lo que más pesa no es la velocidad: es que no invente.
Si la firma no tiene procedimiento, escala en vez de bloquear sola. A
propósito es pequeño: un laboratorio en Docker con tráfico real y bloqueo
con nftables; los procedimientos y las alertas son de ejemplo.

## 2. Arquitectura (2 min)

El servicio es una API con FastAPI y diez operaciones: salud, listar,
analizar, decidir, explicar, el modo y las respuestas. La interfaz web corre
en otro contenedor y solo habla con la API; los dos arrancan con Docker
Compose. El agente es un grafo de LangGraph: recupera el procedimiento de la
firma, consulta a Gemini, comprueba que el resumen se apoya en la alerta y
en el procedimiento, y propone la decisión. La acción no la decide el
modelo: para bloquear hacen falta que Gemini lo proponga, que cite el
procedimiento y que el procedimiento lo autorice (D-02). Hay dos modos: en
supervisado decide una persona y en automático decide el agente (D-03). Lo
que escribe quien ataca, la dirección pedida y el agente de usuario, no se
envía al modelo (D-04). Por diseño no hay modelo de respaldo: sin Gemini el
servicio responde 503 y lo dice (D-01). El agente también explica cada
alerta con la documentación oficial de Suricata, que se descarga aparte y no
decide nada (D-07). En el laboratorio, Suricata ve el tráfico real y el
bloqueador corta el origen con nftables durante 60 segundos (D-05). En total
hay 281 pruebas automáticas, y las que piden un análisis consultan a Gemini
de verdad.

## 3. Riesgos y límites (2 min)

La matriz tiene 12 riesgos, y quiero empezar por los que siguen más altos
después de mitigar. R-06: el resumen puede traer un dato que ni la alerta ni
el procedimiento respaldan; una comprobación descarta las cifras y las
fuentes sin respaldo, pero no ve una afirmación agregada ni una cifra
escrita con letras (LIM-03). R-12: en cada análisis las dos direcciones y el
procedimiento salen hacia el proveedor del modelo; al modelo se le manda lo
justo, nunca la dirección pedida ni el agente de usuario. R-11: si Gemini no
responde, las alertas quedan sin analizar, porque no hay modelo de respaldo;
el servicio responde 503 y /salud dice qué modelo atiende. R-01, la
inyección de prompt: un nombre de firma con una orden disfrazada con guiones
evade las reglas y llega al modelo (LIM-02), pero solo puede cambiar el
resumen, no el bloqueo. Hay dos límites más declarados: no se puede revocar
un bloqueo ya aprobado (LIM-04) y la lista no se filtra por ruta de triaje
(LIM-01). En total son 4 limitaciones, cada una con su riesgo y lo que se
decidió.

## 4. Demo (2 min)

- PASO-1 Servicio vivo
- PASO-2 Una alerta con su fuente
- PASO-3 Una firma sin procedimiento se escala
- PASO-4 Un error uniforme
- PASO-5 El agente decide en automático
- PASO-6 La decisión la tomó el agente
- PASO-7 Una falla honesta sin modelo

## 5. Cierre (1 min)

Lo que entrego funciona de punta a punta, está probado y dice con claridad
lo que no hace. Con una semana más, atacaría primero el riesgo R-06: una
comprobación que vea también las afirmaciones agregadas y las cifras
escritas con letras. Lo que no cambiaría es la decisión de que el servicio
falle a la vista, con un 503, en vez de contestar con algo inventado: en una
operación de seguridad una respuesta inventada es peor que ninguna. Quedo
abierto a preguntas sobre cualquier decisión: las 7 decisiones están en
docs/decisiones.md, cada una con sus alternativas y su costo.

## Diapositivas

| N | Sección | Qué muestra |
|---|---|---|
| 1 | Problema | El costo de hoy: muchas alertas y el turno de noche sin nadie |
| 2 | Arquitectura | Dos contenedores, el laboratorio y el camino de una alerta |
| 3 | Arquitectura | Las seis decisiones citadas y lo que cuesta cada una |
| 4 | Riesgos | Los riesgos de mayor residual y las cuatro limitaciones |
| 5 | Demo | Los siete pasos contra el servicio |
| 6 | Cierre | Qué sigue y preguntas |
