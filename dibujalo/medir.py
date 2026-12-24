"""Mide con dibujos que la red no vio y guarda lo que muestra la página: aciertos y ejemplos."""
import gzip
import json
from pathlib import Path

import numpy as np
import torch

from .garabatos import PRUEBA, de_prueba, forma, leer
from .red import Red, predecir
from .tipos import TIPOS


def buscar(probs: np.ndarray, huellas: np.ndarray, tipo: np.ndarray, formas: np.ndarray) -> np.ndarray:
    """Igual que buscar() en site/red.js, para muchos dibujos a la vez."""
    espejo = huellas.reshape(-1, 8, 8)[:, :, ::-1].reshape(-1, 64)
    puntaje = probs[:, tipo] + 0.35 * np.maximum(huellas @ formas.T, espejo @ formas.T)
    return np.argsort(-puntaje, 1, kind="stable")


def abrir_formas(ruta: Path) -> np.ndarray:
    b = np.frombuffer(gzip.decompress(ruta.read_bytes()), np.uint8)
    f = np.stack([b >> 4, b & 15], 1).reshape(-1, 64).astype(np.float32)
    return f / np.linalg.norm(f, axis=1, keepdims=True)


def crear_buscador(datos: Path, sitio: Path):
    """Función que da, para cada dibujo, lo que opina la red y el tipo de los seis primeros productos."""
    red = Red()
    red.load_state_dict(torch.load(datos / "red.pt", weights_only=True))
    tipo = np.array(json.loads((sitio / "catalogo.json").read_text(encoding="utf-8"))["tipo"])
    formas = abrir_formas(sitio / "formas.bin.gz")

    def primeros(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        probs = predecir(red, x)
        return probs, tipo[buscar(probs, np.stack([forma(i / 255) for i in x]), tipo, formas)[:, :6]]
    return primeros


def medir(datos: Path, sitio: Path) -> dict:
    primeros = crear_buscador(datos, sitio)

    def probar(reconocidos: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        x, y = de_prueba(datos / "garabatos", reconocidos)
        probs, salen = primeros(x)
        return y, probs, salen == y[:, None]

    y, probs, bien = probar(True)
    crudos = [(datos / f"garabatos/{clase}.ndjson").read_bytes() for _, _, clase in TIPOS]
    parte = sum(c.count(b'"recognized":false') for c in crudos) / sum(c.count(b'"recognized":') for c in crudos)
    dice = probs.argmax(1)
    por_tipo = []
    for n in range(len(TIPOS)):
        errores = np.bincount(dice[(y == n) & (dice != n)], minlength=len(TIPOS))
        por_tipo.append({"acierto": round(float(bien[y == n, 0].mean()), 3), "confunde": int(errores.argmax())})

    # Un ejemplo por tipo: el primer dibujo de prueba que sale bien y con detalle razonable.
    ejemplos = []
    for n, (_, _, clase) in enumerate(TIPOS):
        g = leer(datos / f"garabatos/{clase}.ndjson", PRUEBA)
        i = next(i for i in range(PRUEBA) if bien[n * PRUEBA + i].all() and probs[n * PRUEBA + i, n] > 0.9
                 and sum(len(t[0]) for t in g[i]) > 25)
        ejemplos.append([t[:2] for t in g[i]])
    medidas = {"dibujos": len(y), "primero": round(float(bien[:, 0].mean()), 3),
               "no_reconocidos": {"parte": round(parte, 4), "primero": round(float(probar(False)[2][:, 0].mean()), 3)},
               "por_tipo": por_tipo, "ejemplos": ejemplos}
    (sitio / "medidas.json").write_text(json.dumps(medidas, separators=(",", ":")), encoding="utf-8")
    return medidas
