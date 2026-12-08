"""Clasifica 20 mensajes reales con el paso de clasificación de enrutamiento.py
y cuenta cuántas respuestas no cumplen el formato esperado.

Criterios fijos para cada respuesta:
  1. Texto crudo del modelo: exactamente "pregunta", "queja" o "sugerencia",
     sin mayúsculas, puntos, espacios ni saltos de línea.
  2. Texto ya normalizado con .strip().lower() (lo que recibe la bifurcación):
     exactamente una de las tres palabras.

Uso: python muestra_formato.py
"""

import time

from langchain_core.output_parsers import StrOutputParser

from enrutamiento import modelo, plantilla_clasificacion

CATEGORIAS = {"pregunta", "queja", "sugerencia"}

mensajes = [
    "¿Cómo recupero mi cuenta si olvidé el correo con el que me registré?",
    "¿La app tiene versión para tablet?",
    "¿Qué métodos de pago aceptan?",
    "¿Puedo cambiar el idioma de las notificaciones?",
    "¿Cada cuánto se actualiza el saldo que muestra la app?",
    "¿Se puede usar la app sin crear una cuenta?",
    "¿Dónde veo el historial de mis compras?",
    "La app se queda en blanco al abrir el menú de configuración.",
    "Me llegó un cobro que no reconozco y nadie me da una explicación.",
    "El soporte tardó una semana en contestar mi último correo.",
    "Cada vez que actualizo la app pierdo mis preferencias guardadas.",
    "El botón de pagar no funciona desde ayer.",
    "Las fotos que subo se ven pixeladas, esto es muy molesto.",
    "Me cerraron la sesión tres veces hoy sin motivo.",
    "Sería bueno poder programar recordatorios dentro de la app.",
    "Podrían agregar inicio de sesión con huella.",
    "Me gustaría que la app avisara cuando baja un precio.",
    "Estaría bueno exportar los reportes en PDF.",
    "Propongo que el chat de soporte funcione también los fines de semana.",
    "Ojalá se pudiera ordenar la lista por fecha.",
]

clasificacion_cruda = plantilla_clasificacion | modelo | StrOutputParser()

fallas_crudas = 0
fallas_normalizadas = 0
for i, mensaje in enumerate(mensajes, start=1):
    crudo = clasificacion_cruda.invoke({"mensaje": mensaje})
    normalizado = crudo.strip().lower()
    falla_cruda = crudo not in CATEGORIAS
    falla_normalizada = normalizado not in CATEGORIAS
    fallas_crudas += falla_cruda
    fallas_normalizadas += falla_normalizada
    marca = "FALLA" if falla_normalizada else ("cruda" if falla_cruda else "ok")
    print(f"{i:2}. {marca:5} {crudo!r:20} <- {mensaje}")
    time.sleep(4)  # respeta el límite de peticiones por minuto del plan gratuito

print()
print(f"Respuestas crudas fuera de formato: {fallas_crudas} de {len(mensajes)}")
print(f"Respuestas normalizadas fuera de formato: {fallas_normalizadas} de {len(mensajes)}")
