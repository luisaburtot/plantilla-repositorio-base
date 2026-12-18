"""Pruebas parciales de las reglas de fundamentación de un análisis, con
análisis, fragmentos y apoyo escritos a mano."""
from servicio.fundamentacion import problemas_de_respaldo

FRAGMENTOS = [{"fuente": "P-01.md", "texto": "Acción: bloquear"}]
# Texto que recibió el modelo: datos de la alerta, plazo y procedimiento.
APOYO = (
    "firma: 1000001\ndireccion de origen: 172.31.250.10\n60\n"
    "Acción: bloquear"
)


def codigos(resumen, fragmentos=FRAGMENTOS, accion="bloquear"):
    """Devuelve los códigos de los problemas de un resumen."""
    analisis = {
        "gravedad": "alta",
        "accion": accion,
        "resumen": resumen,
        "fuentes": [],
    }
    problemas = problemas_de_respaldo(analisis, fragmentos, APOYO)
    return [codigo for codigo, _ in problemas]


def test_un_resumen_con_los_datos_de_la_alerta_no_tiene_problemas():
    resumen = (
        "Acceso al panel desde la dirección 172.31.250.10. Según "
        "P-01.md se bloquea por 60 segundos."
    )
    assert codigos(resumen) == []


def test_una_cifra_que_no_esta_en_el_apoyo_se_detecta():
    assert codigos("Se bloquea durante 24 horas.") == ["cifra_inventada"]


def test_una_direccion_que_no_es_la_de_la_alerta_se_detecta():
    resumen = "Se bloquea la dirección 172.31.250.99."
    assert codigos(resumen) == ["cifra_inventada"]


def test_un_documento_que_no_se_recupero_se_detecta():
    assert codigos("Se bloquea según P-07.md.") == ["fuente_inventada"]


def test_las_cifras_del_nombre_de_un_documento_no_cuentan():
    resumen = "Se bloquea según procedimientos_2024.md."
    assert codigos(resumen) == ["fuente_inventada"]


def test_proponer_un_bloqueo_sin_procedimiento_se_detecta():
    resumen = "Se bloquea la dirección de origen."
    assert codigos(resumen, fragmentos=[]) == ["sin_respaldo"]


def test_escalar_sin_procedimiento_es_correcto():
    resumen = "No hay procedimiento para esta firma: se escala."
    assert codigos(resumen, fragmentos=[], accion="escalar") == []


def test_contrato_cada_problema_es_codigo_y_detalle_de_texto():
    analisis = {"accion": "bloquear", "resumen": "Bloquear 24 horas."}
    problemas = problemas_de_respaldo(analisis, [], APOYO)
    assert problemas
    for problema in problemas:
        assert len(problema) == 2
        assert all(isinstance(parte, str) for parte in problema)


def test_limite_no_ve_una_cifra_escrita_con_letras():
    assert codigos("Se bloquea durante dos horas.") == []
