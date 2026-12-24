"""Uso: python -m dibujalo bajar | entrenar | catalogo | medir | graficos | todo"""
import sys
from pathlib import Path

DATOS, SITIO, DOCS = Path("datos"), Path("site"), Path("docs")


def bajar() -> None:
    from .bajar import todo
    todo(DATOS)


def entrenar() -> None:
    import torch

    from . import red
    r = red.entrenar(DATOS / "garabatos")
    torch.save(r.state_dict(), DATOS / "red.pt")
    red.exportar(r, SITIO / "red.bin.gz")


def catalogo() -> None:
    from .catalogo import armar
    print(len(armar(DATOS, SITIO)["tipo"]), "productos")


def medir() -> None:
    from .medir import medir as m
    r = m(DATOS, SITIO)
    print(f"acierto {r['primero']:.1%} con {r['dibujos']} dibujos")


def graficos() -> None:
    from .graficos import graficos as g
    g(DATOS, SITIO, DOCS)


PASOS = {f.__name__: f for f in (bajar, entrenar, catalogo, medir, graficos)}

if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) == 2 else ""
    if orden not in (*PASOS, "todo"):
        raise SystemExit(__doc__)
    for nombre, paso in PASOS.items():
        if orden in (nombre, "todo"):
            paso()
