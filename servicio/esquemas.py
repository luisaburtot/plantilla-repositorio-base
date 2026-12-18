"""Modelos de lo que entra y sale de los endpoints del servicio.

Cada modelo describe la forma de un JSON. Todos los campos llevan una
descripción, que FastAPI publica en la documentación. El campo de entrada
lleva además su regla y un ejemplo, y los dos últimos modelos describen la
forma común de los errores.
"""
from pydantic import BaseModel, ConfigDict, Field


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
    # Los espacios del principio y del final se quitan antes de validar.
    model_config = ConfigDict(str_strip_whitespace=True)

    decision: str = Field(
        pattern=r"^(aprobar|rechazar)$",
        description="Decision de la persona: aprobar o rechazar.",
        examples=["aprobar"],
    )


class Bloqueo(BaseModel):
    alerta_id: str = Field(description="Alerta que origino el bloqueo.")
    direccion: str = Field(description="Direccion de origen a bloquear.")
    estado: str = Field(
        description="Estado: pendiente, aprobado o rechazado."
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


class Explicacion(BaseModel):
    explicacion: str = Field(
        description="Como detecto Suricata la alerta, segun su "
        "documentacion."
    )
    documentacion: list[str] = Field(
        description="Archivos de documentacion que cita; vacia si la "
        "explicacion no se muestra."
    )
    version: str = Field(
        description="Version de Suricata de esa documentacion."
    )


class Alerta(BaseModel):
    id: str = Field(description="Identificador de la alerta en el servicio.")
    firma: int = Field(description="Numero de la firma que la produjo.")
    nombre: str = Field(description="Nombre de la firma que la produjo.")
    fecha: str = Field(description="Fecha y hora en que se detecto.")
    severidad: int = Field(
        description="Severidad que indica la firma; 1 es la mas alta."
    )
    origen: str = Field(description="Direccion de origen del trafico.")
    destino: str = Field(description="Direccion de destino del trafico.")
    ruta: str = Field(
        description="Ruta de triaje asignada: urgente, normal o baja."
    )
    analisis: Analisis | None = Field(
        description="Analisis del agente; nulo si aun no se analiza."
    )
    bloqueo: Bloqueo | None = Field(
        description="Bloqueo de su direccion de origen; nulo si no tiene."
    )
    explicacion: Explicacion | None = Field(
        default=None,
        description="Explicacion con la documentacion de Suricata; nula "
        "si aun no se explica.",
    )
    igual_a: str | None = Field(
        default=None,
        description="Alerta igual que el agente ya habia atendido, por lo "
        "que esta no se analizo sola; nulo en las demas.",
    )


class Documentacion(BaseModel):
    version: str = Field(
        description="Version de Suricata descargada; vacia si no hay."
    )
    descargado: str = Field(
        description="Fecha y hora de la descarga; vacia si no hay."
    )
    textos: list[str] = Field(
        description="Archivos de documentacion descargados."
    )
    firmas: list[int] = Field(
        description="Firmas que tienen documentacion."
    )


class Modo(BaseModel):
    modo: str = Field(
        description="Modo de decision vigente: supervisado o automatico."
    )
    decidido_por: str = Field(
        description="Quien lo fijo: configuracion o persona."
    )
    fecha: str = Field(
        description="Fecha y hora del cambio; vacia si viene de la "
        "configuracion."
    )


class CambioDeModo(BaseModel):
    # Los espacios del principio y del final se quitan antes de validar.
    model_config = ConfigDict(str_strip_whitespace=True)

    modo: str = Field(
        pattern=r"^(supervisado|automatico)$",
        description="Modo de decision pedido: supervisado o automatico.",
        examples=["automatico"],
    )


class Respuesta(BaseModel):
    tipo: str = Field(
        description="Que se decidio: bloqueo o modo."
    )
    fecha: str = Field(description="Fecha y hora de la decision.")
    decidido_por: str = Field(
        description="Quien decidio: persona o agente."
    )
    alerta_id: str = Field(
        description="Alerta del bloqueo; vacia en un cambio de modo."
    )
    direccion: str = Field(
        description="Direccion del bloqueo; vacia en un cambio de modo."
    )
    estado: str = Field(
        description="Estado del bloqueo: aprobado o rechazado; vacio en "
        "un cambio de modo."
    )
    vence_en: int = Field(
        description="Segundos que dura el bloqueo; 0 en un cambio de modo."
    )
    modo: str = Field(
        description="Modo en que se propuso el bloqueo, o modo al que se "
        "cambio."
    )
    anterior: str = Field(
        description="Modo anterior al cambio; vacio en un bloqueo."
    )


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla.")
    problema: str = Field(description="Que regla incumple.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Codigo estable del error.")
    mensaje: str = Field(description="Explicacion legible del error.")
    campos: list[CampoInvalido] | None = Field(
        default=None, description="Detalle por campo, si aplica."
    )
