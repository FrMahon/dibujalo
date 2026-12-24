"""Los dos gráficos del README, en SVG: cuánto hay que dibujar para que acierte y qué confunde con qué."""
from pathlib import Path

import numpy as np

from .garabatos import PRUEBA, a_bytes, leer, rasterizar
from .medir import crear_buscador
from .tipos import TIPOS

TINTA, GRIS, LINEA, BIROME = "#161A38", "#5B5F7A", "#E3E5EE", "#2036D6"
PARTES = range(10, 101, 10)


def hasta(trazos: list, parte: float) -> list:
    """El dibujo a medio hacer: la parte pedida del largo total, en el orden en que se dibujó."""
    recorridos = [np.r_[0, np.cumsum(np.hypot(np.diff(t[0]), np.diff(t[1])))] for t in trazos]
    falta, salida = parte * sum(r[-1] for r in recorridos), []
    for t, r in zip(trazos, recorridos):
        if falta < r[-1]:
            n = np.searchsorted(r, falta, "right")
            return [*salida, [[*t[i][:n], np.interp(falta, r, t[i])] for i in (0, 1)]]
        salida.append(t[:2])
        falta -= r[-1]
    return salida


def texto(x: float, y: float, t: str, ancla: str = "start", color: str = GRIS, mas: str = "") -> str:
    return f'<text x="{x:g}" y="{y:g}" text-anchor="{ancla}" fill="{color}" {mas}>{t}</text>'


def svg(ancho: int, alto: int, titulo: str, bajada: str, partes: list) -> str:
    # Fondo blanco propio: se lee igual en el modo claro y el oscuro de GitHub.
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" '
        'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif" font-size="14">',
        f'<rect width="{ancho}" height="{alto}" fill="#fff"/>',
        texto(24, 38, titulo, color=TINTA, mas='font-size="20" font-weight="700"'), texto(24, 62, bajada), *partes, "</svg>\n"])


def avance(aciertos: list) -> str:
    x, y = (lambda p: 70 + (p - 10) / 90 * 650), (lambda a: 340 - a * 240)
    partes = []
    for a in (0, 0.25, 0.5, 0.75, 1):
        partes += [f'<path d="M70 {y(a):g}H720" stroke="{LINEA}"/>', texto(58, y(a) + 5, f"{a:.0%}".replace("%", " %"), "end")]
    partes += [texto(x(p), 364, f"{p} %", "middle") for p in PARTES]
    partes.append(texto(395, 392, "Parte del dibujo ya hecha", "middle"))
    total = f"{PRUEBA * len(TIPOS):,}".replace(",", ".")
    puntos = [(x(p), y(a)) for p, a in zip(PARTES, aciertos)]
    partes.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in puntos)}" fill="none" stroke="{BIROME}" '
                  'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
    for i, ((a, b), v) in enumerate(zip(puntos, aciertos)):
        partes.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4.5" fill="{BIROME}" stroke="#fff" stroke-width="2"/>')
        if i in (0, 4, 9):  # principio, mitad y final
            partes.append(texto(a, b + (26 if i == 9 else -14), f"{v:.0%}".replace("%", " %"), "middle", TINTA, 'font-weight="700"'))
    return svg(760, 412, "Cuánto hay que dibujar para que acierte",
               f"Veces que el primer producto es del tipo correcto, con {total} dibujos nuevos", partes)


def confusion(cuenta: np.ndarray) -> str:
    """Filas: lo que se dibujó. Columnas: lo que salió. En porcentaje de cada fila; el color marca solo los errores."""
    nombres, lado, x0, y0 = [t[0] for t in TIPOS], 34, 120, 184
    p = cuenta / cuenta.sum(1, keepdims=True) * 100
    tope = (p - np.diag(np.diag(p))).max()
    partes = [texto(x0 - 12, y0 - 14, "Se dibujó ↓", "end", TINTA), texto(x0, 92, "Salió primero →", color=TINTA)]
    for i, nombre in enumerate(nombres):
        cx = x0 + i * lado + lado / 2
        partes += [texto(x0 - 12, y0 + i * lado + 22, nombre, "end"),
                   texto(cx + 5, y0 - 10, nombre, mas=f'transform="rotate(-55 {cx + 5:g} {y0 - 10})"')]
        for j, v in enumerate(p[i]):
            fuerza = v / tope
            fondo = "#F3F4F8" if i == j else mezcla(fuerza)
            partes.append(f'<rect x="{x0 + j * lado + 1}" y="{y0 + i * lado + 1}" width="{lado - 2}" height="{lado - 2}" rx="4" fill="{fondo}"/>')
            if i == j or v >= 1:
                partes.append(texto(x0 + j * lado + lado / 2, y0 + i * lado + 22, f"{v:.0f}", "middle",
                                    "#fff" if i != j and fuerza > 0.5 else TINTA, 'font-size="13"'))
    return svg(x0 + len(TIPOS) * lado + 44, y0 + len(TIPOS) * lado + 24, "Qué confunde con qué",
               "De cada 100 dibujos de un tipo, cuántos salen como otro. En gris, los aciertos.", partes)


def mezcla(fuerza: float) -> str:
    """Del blanco al azul birome."""
    return "#" + "".join(f"{round(255 + (int(BIROME[i:i + 2], 16) - 255) * fuerza):02X}" for i in (1, 3, 5))


def graficos(datos: Path, sitio: Path, docs: Path) -> None:
    primeros = crear_buscador(datos, sitio)
    dibujos = [t for _, _, clase in TIPOS for t in leer(datos / f"garabatos/{clase}.ndjson", PRUEBA)]
    y, aciertos = np.repeat(np.arange(len(TIPOS)), PRUEBA), []
    for parte in PARTES:
        sale = primeros(np.stack([a_bytes(rasterizar(hasta(t, parte / 100))) for t in dibujos]))[1][:, 0]
        aciertos.append(float((sale == y).mean()))
    cuenta = np.zeros((len(TIPOS), len(TIPOS)), int)
    np.add.at(cuenta, (y, sale), 1)  # la última vuelta es con el dibujo entero
    (docs / "avance.svg").write_text(avance(aciertos), encoding="utf-8", newline="\n")
    (docs / "confusion.svg").write_text(confusion(cuenta), encoding="utf-8", newline="\n")
