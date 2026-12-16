"""Introduce un defecto en una copia y comprueba si una prueba lo ve.

Uso:
  python verificar_defectos.py ARCHIVO "TEXTO_ACTUAL" "TEXTO_NUEVO" PRUEBA

Se ejecuta desde la raíz del repositorio. El cambio se hace en una copia
temporal del proyecto: el código de esta carpeta no se modifica. Termina
con código 0 si alguna prueba detecta el defecto, con 1 si ninguna lo
detecta y con 2 si los argumentos no sirven.
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Lo que no se copia: cachés, el historial de git, los entornos virtuales,
# el archivo con las variables reales y el índice vectorial.
IGNORAR = shutil.ignore_patterns(
    "__pycache__",
    ".pytest_cache",
    ".git",
    ".venv",
    ".venv-viejo",
    ".env",
    "vectorstore",
)


def main(archivo, viejo, nuevo, prueba):
    origen = Path(archivo)
    if not origen.exists() or not Path(prueba).exists():
        print("ERROR no existe el archivo o la prueba indicada")
        return 2
    # El texto a cambiar tiene que aparecer exactamente una vez.
    veces = origen.read_text(encoding="utf-8").count(viejo)
    if veces != 1:
        print(f"ERROR el texto aparece {veces} veces en {archivo}; ")
        print("      usa un fragmento que aparezca exactamente una vez")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        # Se copia el proyecto y el cambio se aplica solo en la copia.
        copia = Path(tmp) / "copia"
        shutil.copytree(".", copia, ignore=IGNORAR)
        destino = copia / archivo
        texto = destino.read_text(encoding="utf-8")
        destino.write_text(
            texto.replace(viejo, nuevo), encoding="utf-8"
        )
        # Solo se ejecuta el archivo de pruebas indicado, dentro de la copia.
        r = subprocess.run(
            [sys.executable, "-m", "pytest", prueba, "-q", "--tb=no"],
            cwd=copia,
            capture_output=True,
            text=True,
        )
    fallan = re.findall(r"^FAILED (\S+)", r.stdout, re.MULTILINE)
    print(f"defecto en {archivo}: {viejo!r} -> {nuevo!r}")
    if fallan:
        print(f"DETECTADO: fallan {len(fallan)} prueba(s) de {prueba}")
        for nombre in fallan:
            print("  ", nombre.split("::")[-1])
        return 0
    print(f"NO DETECTADO: todas las pruebas de {prueba} siguen pasando")
    return 1


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
