"""Pruebas parciales del programa que descarga la documentación
(descargar_documentacion.py).

No usan la red: las páginas las entrega una función escrita en la prueba.
"""
import json
from pathlib import Path

import pytest

import descargar_documentacion as d

# Página de documentación con tres secciones, la segunda con una parte
# interior.
PAGINA = (
    "Palabras de prueba\n"
    "==================\n"
    "\n"
    "uno\n"
    "---\n"
    "\n"
    "Texto de uno.\n"
    "\n"
    "dos\n"
    "---\n"
    "\n"
    "Texto de dos.\n"
    "\n"
    "Detalle\n"
    "~~~~~~~\n"
    "\n"
    "Texto del detalle.\n"
    "\n"
    "tres\n"
    "----\n"
    "\n"
    "Texto de tres.\n"
)

REGLA_WEB = (
    'alert http any any -> any any (msg:"prueba; con punto y coma"; '
    'flow:established,to_server; http.uri; content:"/admin"; priority:1; '
    "sid:1000001; rev:1;)"
)
REGLA_PING = (
    'alert icmp any any -> any any (msg:"prueba"; itype:8; priority:3; '
    "sid:1000002; rev:1;)"
)


def pagina_de(*titulos):
    """Devuelve una página con una sección por cada título."""
    partes = []
    for titulo in titulos:
        partes.append(f"{titulo}\n{'-' * len(titulo)}\n\nTexto de {titulo}.\n")
    return "\n".join(partes)


def obtener(pagina):
    """Entrega una página de prueba con las secciones que se piden de ella."""
    titulos = [t for _, (p, t) in d.SECCIONES.items() if p == pagina]
    titulos += [t for _, (p, t) in d.GENERALES.items() if p == pagina]
    return pagina_de(*titulos)


def test_un_punto_y_coma_entre_comillas_no_separa():
    partes = d.separar('msg:"a; b"; sid:5; rev:1;')
    assert partes == ['msg:"a; b"', "sid:5", "rev:1"]


def test_un_punto_y_coma_escapado_no_separa():
    assert d.separar("content:a\\;b; sid:5;") == ["content:a\\;b", "sid:5"]


def test_de_una_regla_salen_su_numero_y_sus_palabras_clave():
    reglas = d.leer_reglas(f"# comentario\n\n{REGLA_WEB}\n")
    assert len(reglas) == 1
    assert reglas[0]["sid"] == 1000001
    assert reglas[0]["palabras"] == [
        "msg", "flow", "http.uri", "content", "priority", "sid", "rev",
    ]
    assert reglas[0]["regla"] == REGLA_WEB


def test_una_regla_sin_numero_se_salta():
    assert d.leer_reglas('alert icmp any any -> any any (msg:"x";)') == []


def test_las_reglas_del_laboratorio_tienen_sus_siete_firmas():
    texto = d.REGLAS.read_text(encoding="utf-8")
    assert [r["sid"] for r in d.leer_reglas(texto)] == [
        1000001, 1000002, 1000009, 1000003, 1000004, 1000005, 1000006,
    ]


def test_una_seccion_llega_hasta_el_siguiente_titulo_de_su_nivel():
    texto = d.seccion(PAGINA, "dos")
    assert texto.startswith("dos\n---\n")
    assert "Texto del detalle." in texto
    assert "Texto de tres." not in texto
    assert "Texto de uno." not in texto


def test_la_ultima_seccion_llega_hasta_el_final():
    assert d.seccion(PAGINA, "tres").endswith("Texto de tres.\n")


def test_una_seccion_que_no_esta_da_none():
    assert d.seccion(PAGINA, "cuatro") is None


def test_el_nombre_del_archivo_no_lleva_puntos_ni_mayusculas():
    assert d.nombre_de("http.uri") == "suricata-http-uri.txt"
    assert d.nombre_de("Flow") == "suricata-flow.txt"


def test_armar_entrega_los_textos_de_cada_firma():
    reglas = d.leer_reglas(f"{REGLA_WEB}\n{REGLA_PING}\n")
    archivos, indice, sin_seccion = d.armar(reglas, obtener, "2026-01-01")
    assert indice["version"] == d.VERSION
    assert indice["firmas"]["1000001"]["textos"] == [
        "suricata-flow.txt",
        "suricata-http-uri.txt",
        "suricata-content.txt",
        "suricata-priority.txt",
        "suricata-alerta.txt",
    ]
    assert indice["firmas"]["1000002"]["textos"] == [
        "suricata-itype.txt",
        "suricata-priority.txt",
        "suricata-alerta.txt",
    ]
    assert indice["firmas"]["1000001"]["regla"] == REGLA_WEB
    # Un texto que usan dos firmas se guarda una sola vez.
    assert len(archivos) == 6
    assert archivos["suricata-itype.txt"].startswith("itype\n")
    assert sin_seccion == ["msg", "sid", "rev"]


def test_armar_falla_si_una_pagina_no_trae_la_seccion():
    reglas = d.leer_reglas(REGLA_PING)
    with pytest.raises(d.DescargaFallida) as error:
        d.armar(reglas, lambda pagina: pagina_de("otra"), "2026-01-01")
    assert "itype" in str(error.value)


def test_escribir_deja_los_textos_y_quita_los_que_sobran(tmp_path):
    (tmp_path / "suricata-viejo.txt").write_text("x", encoding="utf-8")
    (tmp_path / ".gitkeep").write_text("", encoding="utf-8")
    reglas = d.leer_reglas(REGLA_PING)
    archivos, indice, _ = d.armar(reglas, obtener, "2026-01-01")
    d.escribir(tmp_path, archivos, indice)
    nombres = sorted(p.name for p in tmp_path.iterdir())
    assert nombres == [
        ".gitkeep",
        "indice.json",
        "suricata-alerta.txt",
        "suricata-itype.txt",
        "suricata-priority.txt",
    ]
    leido = json.loads((tmp_path / "indice.json").read_text("utf-8"))
    assert leido["firmas"]["1000002"]["regla"] == REGLA_PING


def test_comprobar_sin_descarga_lo_dice(tmp_path):
    assert d.comprobar(tmp_path, []) == ["no hay documentacion descargada"]


def test_comprobar_acepta_lo_recien_descargado(tmp_path):
    reglas = d.leer_reglas(f"{REGLA_WEB}\n{REGLA_PING}\n")
    archivos, indice, _ = d.armar(reglas, obtener, "2026-01-01")
    d.escribir(tmp_path, archivos, indice)
    assert d.comprobar(tmp_path, reglas) == []


def test_comprobar_ve_una_regla_nueva_una_cambiada_y_un_archivo_que_falta(
    tmp_path,
):
    reglas = d.leer_reglas(f"{REGLA_WEB}\n{REGLA_PING}\n")
    archivos, indice, _ = d.armar(reglas[:1], obtener, "2026-01-01")
    d.escribir(tmp_path, archivos, indice)
    (tmp_path / "suricata-flow.txt").unlink()
    cambiada = dict(reglas[0], regla=reglas[0]["regla"] + " ")
    problemas = d.comprobar(tmp_path, [cambiada, reglas[1]])
    assert "la regla de la firma 1000001 cambio" in problemas
    assert "falta el archivo suricata-flow.txt" in problemas
    assert "falta la firma 1000002" in problemas


def test_las_paginas_que_se_piden_son_del_repositorio_oficial():
    direccion = d.DESCARGA.format(version=d.VERSION, pagina="rules/meta.rst")
    assert direccion.startswith(
        "https://raw.githubusercontent.com/OISF/suricata/suricata-"
    )
    assert Path(direccion).name == "meta.rst"
