"""Agrega ?v= a los archivos que pide la página, para que tras publicar nadie mezcle versiones guardadas.

Corre al publicar (sitio.yml), sobre la copia que se sube: python dibujalo/sellar.py site VERSION
"""
import re
import sys
from pathlib import Path

# Quedan afuera las tipografías y los .svg: van en los estilos, y tocarlos cambiaría su sha256.
PEDIDOS = re.compile(r"[\w{}$]+\.(?:json|js|bin\.gz|avif|webp)\b")


def sellar(sitio: Path, version: str) -> None:
    for f in [sitio / "index.html", *sitio.glob("*.js")]:
        f.write_bytes(PEDIDOS.sub(rf"\g<0>?v={version}", f.read_bytes().decode()).encode())


if __name__ == "__main__":
    sellar(Path(sys.argv[1]), sys.argv[2])
