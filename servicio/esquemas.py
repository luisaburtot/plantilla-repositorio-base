"""Modelos de lo que entra y sale de los endpoints del servicio.

Cada modelo describe la forma de un JSON. Todos los campos llevan una
descripción, que FastAPI publica en la documentación, y el campo de entrada
lleva además un ejemplo.
"""
from pydantic import BaseModel, Field


class Alerta(BaseModel):
    id: str = Field(description="Identificador de la alerta en el servicio.")
    firma: int = Field(description="Numero de la firma que la produjo.")
    severidad: int = Field(
        description="Severidad que indica la firma; 1 es la mas alta."
    )
    origen: str = Field(description="Direccion de origen del trafico.")
    destino: str = Field(description="Direccion de destino del trafico.")
    ruta: str = Field(
        description="Ruta de triaje asignada: urgente, normal o baja."
    )


class Analisis(BaseModel):
    gravedad: str = Field(description="Gravedad: alta, media o baja.")
    accion: str = Field(
        description="Accion recomendada: bloquear o escalar."
    )
    resumen: str = Field(description="Explicacion breve del analisis.")
    fuentes: list[str] = Field(
        description="Procedimientos que lo respaldan; vacia si no hay."
    )


class Decision(BaseModel):
    decision: str = Field(
        description="Decision de la persona: aprobar o rechazar.",
        examples=["aprobar"],
    )


class Bloqueo(BaseModel):
    alerta_id: str = Field(description="Alerta que origino el bloqueo.")
    direccion: str = Field(description="Direccion de origen a bloquear.")
    estado: str = Field(
        description="Estado: pendiente, aprobado, rechazado o sin bloqueo."
    )
    modo: str = Field(
        description="Modo de decision: supervisado o automatico."
    )
    decidido_por: str = Field(
        description="Quien decidio: persona o agente; vacio si falta."
    )
    fecha: str = Field(
        description="Fecha y hora de la decision; vacia si falta."
    )
    vence_en: int = Field(
        description="Segundos que dura el bloqueo una vez aplicado."
    )
