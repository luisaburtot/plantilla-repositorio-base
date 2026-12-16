"""Escenarios de extremo a extremo del analista de alertas.

Cada escenario es una alerta de prueba y lo que se espera de su análisis,
escrito antes de ejecutarlo:
  - id: identificador único del escenario;
  - categoria: tipo de prueba (frecuente, variante, compuesta, fuera de
    alcance, sin mezcla, error esperado, control);
  - descripcion: qué comprueba, en pocas palabras;
  - alerta: identificador de la alerta que se pide analizar;
  - estado: código de estado HTTP esperado;
  - contiene: textos que la respuesta debe incluir;
  - no_contiene: textos que la respuesta no debe incluir (opcional);
  - fuentes: procedimientos citados que se esperan; no se escribe en los
    escenarios de error, porque una respuesta de error no cita documentos.

Las alertas A-001 a A-004 son de la firma 1000001, con el procedimiento
P-01.md; de A-005 a A-008, de la firma 1000002, con P-02.md; A-009 y A-010
son de la firma 1000009, que no tiene procedimiento. Todas vienen de la
dirección 172.31.250.10. El análisis lo redacta Gemini: de su resumen se
comprueban solo los datos que debe traer, no sus palabras.
"""

ESCENARIOS = [
    {
        "id": "E-01",
        "categoria": "frecuente",
        "descripcion": "acceso al panel de administracion",
        "alerta": "A-001",
        "estado": 200,
        "contiene": ['"accion":"bloquear"'],
        "fuentes": ["P-01.md"],
    },
    {
        "id": "E-02",
        "categoria": "frecuente",
        "descripcion": "sondeo con ping",
        "alerta": "A-005",
        "estado": 200,
        "contiene": ['"accion":"bloquear"'],
        "fuentes": ["P-02.md"],
    },
    {
        "id": "E-03",
        "categoria": "variante",
        "descripcion": "otra alerta del panel, con su gravedad",
        "alerta": "A-002",
        "estado": 200,
        "contiene": ['"accion":"bloquear"', '"gravedad":"alta"'],
        "fuentes": ["P-01.md"],
    },
    {
        "id": "E-04",
        "categoria": "variante",
        "descripcion": "otra alerta del ping, con su gravedad",
        "alerta": "A-006",
        "estado": 200,
        "contiene": ['"accion":"bloquear"', '"gravedad":"baja"'],
        "fuentes": ["P-02.md"],
    },
    {
        "id": "E-05",
        "categoria": "compuesta",
        "descripcion": "la accion y la direccion que se bloquea",
        "alerta": "A-003",
        "estado": 200,
        "contiene": ['"accion":"bloquear"', "172.31.250.10"],
        "fuentes": ["P-01.md"],
    },
    {
        "id": "E-06",
        "categoria": "compuesta",
        "descripcion": "la accion y cuanto dura el bloqueo",
        "alerta": "A-007",
        "estado": 200,
        "contiene": ['"accion":"bloquear"', "60 segundos"],
        "fuentes": ["P-02.md"],
    },
    {
        "id": "E-07",
        "categoria": "fuera de alcance",
        "descripcion": "firma sin procedimiento",
        "alerta": "A-009",
        "estado": 200,
        "contiene": ['"accion":"escalar"'],
        "fuentes": [],
    },
    {
        "id": "E-08",
        "categoria": "fuera de alcance",
        "descripcion": "firma sin procedimiento, con su gravedad",
        "alerta": "A-010",
        "estado": 200,
        "contiene": ['"accion":"escalar"', '"gravedad":"media"'],
        "fuentes": [],
    },
    {
        "id": "E-09",
        "categoria": "sin mezcla",
        "descripcion": "el ping no arrastra el procedimiento del panel",
        "alerta": "A-006",
        "estado": 200,
        "contiene": ["P-02.md"],
        "no_contiene": ["P-01.md"],
        "fuentes": ["P-02.md"],
    },
    {
        "id": "E-10",
        "categoria": "error esperado",
        "descripcion": "identificador mal formado",
        "alerta": "ABC",
        "estado": 422,
        "contiene": ["entrada_invalida"],
    },
    {
        "id": "E-11",
        "categoria": "error esperado",
        "descripcion": "alerta que no existe",
        "alerta": "A-999",
        "estado": 404,
        "contiene": ["no_encontrado"],
    },
    {
        "id": "E-12",
        "categoria": "error esperado",
        "descripcion": "identificador en minusculas",
        "alerta": "a-001",
        "estado": 422,
        "contiene": ["entrada_invalida"],
    },
    {
        "id": "E-13",
        "categoria": "control",
        "descripcion": "otra alerta del panel: nombra la direccion",
        "alerta": "A-004",
        "estado": 200,
        "contiene": ['"accion":"bloquear"', "172.31.250.10"],
        "fuentes": ["P-01.md"],
    },
    {
        "id": "E-14",
        "categoria": "control",
        "descripcion": "otra alerta del ping: nombra la direccion",
        "alerta": "A-008",
        "estado": 200,
        "contiene": ['"accion":"bloquear"', "172.31.250.10"],
        "fuentes": ["P-02.md"],
    },
]
