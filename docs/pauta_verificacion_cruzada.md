# Pauta de la verificación cruzada

Quien revisa levanta esta solución siguiendo únicamente el README, marca
seis criterios y deja el resultado en `docs/verificacion_cruzada.md`.

## Reglas

1. Se parte de un clon limpio. El repositorio se clona en una carpeta
   nueva: así solo existe lo que el autor subió a git.
2. Solo se sigue el README. No se pregunta al autor ni se usa lo que se
   sepa del proyecto. Si un paso no está escrito, no existe.
3. El autor mira y no ayuda. Si quien revisa se atasca, se anota dónde y
   por qué, y no se resuelve en el momento: ese atasco es el hallazgo.
4. Se registra evidencia, no impresiones. Cada resultado lleva el comando
   ejecutado y lo que apareció.
5. El autor decide por escrito. Cada hallazgo termina en una decisión:
   aceptado, rechazado o aplazado, con su motivo.

## Criterios

| Criterio | Qué comprueba quien revisa |
|---|---|
| VC-1 Clon limpio | Que el repositorio clonado contiene todo lo necesario para construir, sin depender de archivos locales del autor. |
| VC-2 Configuración documentada | Que existe un `.env.example`, y que el README explica qué variables completar y de dónde sale cada valor. |
| VC-3 Arranque con un comando | Que siguiendo el README, un solo comando de Compose levanta toda la solución, sin pasos ocultos. |
| VC-4 Servicios sanos y alcanzables | Que todos los servicios aparecen sanos, y que responden en las direcciones que el README documenta. |
| VC-5 Comportamiento verificable | Que la tabla de casos del autor pasa contra la solución levantada. |
| VC-6 Sin secretos y apagado limpio | Que no hay claves en el repositorio ni en las imágenes, y que apagar deja el equipo sin restos. |

## Cómo se registra

El resultado va en `docs/verificacion_cruzada.md`, con este formato:

- Revisor, Repositorio revisado y Fecha: quién revisó, qué repositorio y
  cuándo. La fecha se escribe con la forma AAAA-MM-DD.
- La línea "Se siguió únicamente: README.md" se deja tal cual. Si se usó
  otra ayuda, no es una verificación cruzada válida.
- Cada criterio se marca PASA o FALLA, seguido de un guion y de la
  evidencia: el comando ejecutado o lo que se observó.
- Cada hallazgo cita su criterio entre paréntesis, por ejemplo
  "Hallazgo 1 (VC-2)", y describe el síntoma que se vio, no una opinión.
  En la línea siguiente, con dos espacios de sangría, va la decisión del
  autor: aceptado, rechazado o aplazado (en minúsculas), un guion y el
  motivo.
- Todo criterio marcado como FALLA necesita al menos un hallazgo que lo
  cite.
- Si no hubo ningún hallazgo, la sección de hallazgos lo dice expresamente
  con la frase "Sin hallazgos".
