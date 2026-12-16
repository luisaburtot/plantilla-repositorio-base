"""Contratos entre los componentes de la cadena, escritos como código.

Fragmento describe lo que entrega recuperar y exigir comprueba un valor
contra un tipo. Si el valor no cumple, la excepción nombra al componente y
a los campos, sin incluir lo que se recibió.
"""
from pydantic import BaseModel, ConfigDict, TypeAdapter
from pydantic import ValidationError


class ContratoIncumplido(Exception):
    """Un componente entrego algo distinto de lo que prometio."""


class Fragmento(BaseModel):
    """Fragmento de un procedimiento: dos textos y ningún campo de más."""

    model_config = ConfigDict(extra="forbid")

    fuente: str
    texto: str


def exigir(tipo, valor, componente):
    """Comprueba que valor cumple el tipo o falla nombrando al culpable."""
    try:
        TypeAdapter(tipo).validate_python(valor)
    except ValidationError as error:
        # Cada problema se describe con su ubicación y su mensaje, nunca
        # con el valor recibido.
        problemas = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'valor'}: {e['msg']}"
            for e in error.errors()
        )
        mensaje = f"{componente} no cumple su contrato: {problemas}"
        raise ContratoIncumplido(mensaje) from None
