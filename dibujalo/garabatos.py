"""De trazos a imagen de 32×32. site/red.js hace la misma cuenta; tests/test_red.py controla que coincidan."""
import json
import math
import random
from pathlib import Path

import numpy as np

from .tipos import TIPOS

LADO, UTIL, ANCHO = 32, 26, 1.9
PRUEBA = 500  # los primeros de cada clase no se usan para entrenar
POR_CLASE = 6_000
_Y, _X = (np.mgrid[0:LADO, 0:LADO] + 0.5).reshape(2, -1, 1).astype(np.float32)


def rasterizar(trazos: list, ancho: float = ANCHO) -> np.ndarray:
    """Centra el dibujo, lo lleva a 26 píxeles de lado mayor y lo pinta con borde suave."""
    xs, ys = (np.concatenate([np.asarray(t[i], np.float32) for t in trazos]) for i in (0, 1))
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    escala = UTIL / max(np.ptp(xs), np.ptp(ys), 1)
    tramos = []
    for tx, ty in (t[:2] for t in trazos):
        p = np.stack([(np.asarray(tx) - cx) * escala, (np.asarray(ty) - cy) * escala], 1) + LADO / 2
        tramos.append(np.concatenate([p[:-1], p[1:]], 1) if len(p) > 1 else np.concatenate([p, p], 1))
    ax, ay, bx, by = np.concatenate(tramos).astype(np.float32).T
    dx, dy = bx - ax, by - ay
    t = np.clip(((_X - ax) * dx + (_Y - ay) * dy) / np.maximum(dx * dx + dy * dy, 1e-6), 0, 1)
    d = np.sqrt((_X - ax - t * dx) ** 2 + (_Y - ay - t * dy) ** 2).min(1)
    return np.clip(0.5 + ancho / 2 - d, 0, 1).reshape(LADO, LADO)


def forma(raster: np.ndarray, lado: int = 8) -> np.ndarray:
    """Huella borrosa de 8×8 (o más fina) y largo 1, para comparar siluetas sin exigir que calcen justo."""
    b = np.pad(raster, 2)
    suave = sum(b[i:i + LADO, j:j + LADO] for i in range(5) for j in range(5))
    v = suave.reshape(lado, LADO // lado, lado, LADO // lado).sum((1, 3)).ravel()
    return v / max(np.linalg.norm(v), 1e-6)


def leer(ruta: Path, cuantos: int, reconocidos: bool = True) -> list:
    """Garabatos que el juego original reconoció, o los que no. La última línea puede estar cortada."""
    salida = []
    with ruta.open(encoding="utf-8") as f:
        for linea in f:
            if len(salida) == cuantos or not linea.endswith("\n"):
                break
            d = json.loads(linea)
            if d["recognized"] == reconocidos:
                salida.append(d["drawing"])
    return salida


def variar(trazos: list, azar: random.Random) -> list:
    """Gira, estira, espeja y a veces deja el dibujo a medio hacer: la búsqueda corre mientras se dibuja."""
    if len(trazos) > 2 and azar.random() < 0.2:
        trazos = trazos[:azar.randint(2, len(trazos) - 1)]
    a, sx, sy = azar.gauss(0, 0.12), azar.uniform(0.85, 1.18) * azar.choice([1, -1]), azar.uniform(0.85, 1.18)
    c, s = math.cos(a), math.sin(a)
    r = []
    for t in trazos:
        x, y = np.asarray(t[0], np.float32) * sx, np.asarray(t[1], np.float32) * sy
        r.append([x * c - y * s, x * s + y * c])
    return r


def de_prueba(carpeta: Path, reconocidos: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Los dibujos que la red no ve al entrenar, tal como son. Imágenes en bytes y número de tipo."""
    g = [(t, n) for n, (_, _, clase) in enumerate(TIPOS) for t in leer(carpeta / f"{clase}.ndjson", PRUEBA, reconocidos)]
    return np.stack([a_bytes(rasterizar(t)) for t, _ in g]), np.array([n for _, n in g])


def de_entrenamiento(carpeta: Path) -> tuple[np.ndarray, np.ndarray]:
    azar = random.Random(7)
    x, y = [], []
    for n, (_, _, clase) in enumerate(TIPOS):
        g = leer(carpeta / f"{clase}.ndjson", PRUEBA + POR_CLASE)[PRUEBA:]
        x += [a_bytes(rasterizar(variar(t, azar), azar.uniform(1.3, 2.7))) for t in g]
        y += [n] * len(g)
    return np.stack(x), np.array(y)


def a_bytes(raster: np.ndarray) -> np.ndarray:
    return (raster * 255).round().astype(np.uint8)
