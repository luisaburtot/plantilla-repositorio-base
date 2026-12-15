"""Comprueba las reglas del Dockerfile sin construir la imagen.

Lee el Dockerfile y el .dockerignore de la carpeta actual y revisa siete
reglas: imagen base con versión fija, dependencias antes del código,
servicio que escucha hacia afuera, usuario sin privilegios, ningún secreto
en ENV ni ARG, .dockerignore con lo sensible y comprobación de salud.
Imprime una línea por regla, con PASA o FALLA y la evidencia.

Ejecutar desde la raíz del repositorio:
    python verificar_dockerfile.py                  (revisa Dockerfile)
    python verificar_dockerfile.py otro/Dockerfile  (revisa otro archivo)
Termina con código 0 si se cumplen las siete reglas y con 1 si falta alguna.
"""
import re
import sys

# Palabras que delatan un secreto en el nombre de una variable.
SECRETOS = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)
# Líneas que el .dockerignore debe tener como mínimo.
IGNORAR_MINIMO = (".env", ".git", ".venv")


def leer(ruta):
    """Devuelve el texto del archivo, o None si no existe."""
    try:
        with open(ruta, encoding="utf-8") as archivo:
            return archivo.read()
    except FileNotFoundError:
        return None


def instrucciones(texto):
    """Devuelve [(INSTRUCCION, argumentos)] sin comentarios."""
    # Une las líneas que continúan con una barra invertida.
    unido = texto.replace("\\\n", " ")
    resultado = []
    for linea in unido.splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#"):
            # La primera palabra es la instrucción; el resto, sus argumentos.
            nombre, _, resto = linea.partition(" ")
            resultado.append((nombre.upper(), resto.strip()))
    return resultado


def base_fija(ins):
    """DF-1: el FROM nombra una etiqueta, y no es latest."""
    desde = [r for n, r in ins if n == "FROM"]
    if not desde:
        return False, "no hay instruccion FROM"
    imagen = desde[0].split()[0]
    etiqueta = imagen.partition(":")[2]
    if not etiqueta or etiqueta == "latest":
        return False, f"{imagen} no fija una version"
    return True, f"imagen base {imagen}"


def dependencias_antes(ins):
    """DF-2: copia requirements, instala y después copia el código."""
    # Posición de la primera instrucción de cada tipo.
    pos = {"req": None, "pip": None, "codigo": None}
    for i, (nombre, resto) in enumerate(ins):
        if nombre == "COPY" and "requirements" in resto:
            clave = "req"
        elif nombre == "RUN" and "pip install" in resto:
            clave = "pip"
        elif nombre == "COPY":
            clave = "codigo"
        else:
            continue
        if pos[clave] is None:
            pos[clave] = i
    if pos["pip"] is None:
        return False, "no hay RUN pip install"
    if pos["codigo"] is not None and pos["codigo"] < pos["pip"]:
        return False, "se copia el codigo antes de instalar librerias"
    if pos["req"] is None or pos["req"] > pos["pip"]:
        return False, "requirements.txt no se copia antes de pip"
    return True, "requirements, pip install y despues el codigo"


def escucha_afuera(ins):
    """DF-3: el comando de arranque usa la dirección 0.0.0.0."""
    for nombre, resto in ins:
        if nombre in ("CMD", "ENTRYPOINT") and "0.0.0.0" in resto:
            return True, "el comando escucha en 0.0.0.0"
    return False, "ningun CMD escucha en 0.0.0.0"


def usuario_comun(ins):
    """DF-4: hay una instrucción USER y la última no es root."""
    usuarios = [r.split()[0] for n, r in ins if n == "USER"]
    if not usuarios:
        return False, "no hay USER: corre como root"
    if usuarios[-1] in ("root", "0"):
        return False, "el ultimo USER es root"
    return True, f"corre como {usuarios[-1]}"


def sin_secretos(ins):
    """DF-5: ningún ENV ni ARG tiene nombre de secreto."""
    nombres = []
    for nombre, resto in ins:
        if nombre in ("ENV", "ARG"):
            # El nombre va antes del signo igual o del espacio.
            clave = re.split(r"[= ]", resto, maxsplit=1)[0]
            if SECRETOS.search(clave):
                nombres.append(clave)
    if nombres:
        return False, f"nombres sospechosos: {nombres}"
    return True, "ningun ENV ni ARG con nombre de secreto"


def ignora_lo_sensible(_):
    """DF-6: el .dockerignore excluye .env, .git y .venv."""
    texto = leer(".dockerignore")
    if texto is None:
        return False, "no existe .dockerignore"
    lineas = {ln.strip() for ln in texto.splitlines()}
    faltan = [e for e in IGNORAR_MINIMO if e not in lineas]
    if faltan:
        return False, f"el .dockerignore no excluye {faltan}"
    return True, "excluye .env, .git y .venv"


def con_salud(ins):
    """DF-7: el Dockerfile declara un HEALTHCHECK."""
    ok = any(n == "HEALTHCHECK" for n, _ in ins)
    return ok, "HEALTHCHECK declarado" if ok else "falta HEALTHCHECK"


# Cada regla: identificador, descripción y la función que la comprueba.
COMPROBACIONES = [
    ("DF-1", "imagen base con version fija", base_fija),
    ("DF-2", "dependencias antes del codigo", dependencias_antes),
    ("DF-3", "el servicio escucha hacia afuera", escucha_afuera),
    ("DF-4", "usuario sin privilegios", usuario_comun),
    ("DF-5", "sin secretos en la imagen", sin_secretos),
    ("DF-6", ".dockerignore con lo sensible", ignora_lo_sensible),
    ("DF-7", "comprobacion de salud", con_salud),
]


def ejecutar(ruta):
    """Revisa el archivo; devuelve True si se cumplen todas las reglas."""
    texto = leer(ruta)
    if texto is None:
        print(f"No se encontro {ruta}.")
        return False
    ins = instrucciones(texto)
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba(ins)
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} reglas cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    # El archivo a revisar es el primer argumento; si no se da, Dockerfile.
    ruta = sys.argv[1] if len(sys.argv) > 1 else "Dockerfile"
    sys.exit(0 if ejecutar(ruta) else 1)
