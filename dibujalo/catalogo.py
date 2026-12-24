"""Fotos limpias, huella de forma, lugar en el mapa y los archivos que lee la página."""
import gzip
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

from .bajar import elegir
from .garabatos import LADO, UTIL, forma
from .tipos import TIPOS

POR_TIPO, MOSAICO = 100, 40
MEDIA, DESVIO = np.array([.48145466, .4578275, .40821073]), np.array([.26862954, .26130258, .27577711])


def limpiar(ruta: Path) -> Image.Image | None:
    """Recorta el producto y lo centra en un cuadrado blanco. None si el fondo no es blanco o casi no hay nada."""
    im = Image.open(ruta).convert("RGB")
    borde = np.asarray(im)
    borde = np.concatenate([borde[0], borde[-1], borde[:, 0], borde[:, -1]])
    if (borde.min(1) > 240).mean() < 0.9:
        return None
    caja = im.convert("L").point(lambda v: 255 if v < 243 else 0).getbbox()
    if not caja or max(caja[2] - caja[0], caja[3] - caja[1]) < 90:
        return None
    im = im.crop(caja)
    n = round(max(im.size) * 1.06)
    fondo = Image.new("RGB", (n, n), "white")
    fondo.paste(im, ((n - im.width) // 2, (n - im.height) // 2))
    return fondo


def trazos(foto: Image.Image) -> np.ndarray:
    """La foto como si fuera un dibujo de 32×32: contorno fuerte y líneas internas más suaves."""
    lado = UTIL * 4
    gris = foto.convert("L").resize((lado, lado), Image.LANCZOS)
    silueta = gris.point(lambda v: 255 if v < 240 else 0).filter(ImageFilter.MedianFilter(5))
    contorno = ImageChops.difference(silueta.filter(ImageFilter.MaxFilter(5)), silueta.filter(ImageFilter.MinFilter(3)))
    interior = ImageChops.difference(gris.filter(ImageFilter.GaussianBlur(1)), gris.filter(ImageFilter.GaussianBlur(4)))
    r = np.maximum(np.asarray(contorno, np.float32) / 255, np.clip(np.asarray(interior, np.float32) / 60, 0, 1) * 0.6)
    margen = (LADO * 4 - lado) // 2
    return np.pad(r, margen).reshape(LADO, 4, LADO, 4).mean((1, 3))


def describir(fotos: list[Image.Image], modelo: Path) -> np.ndarray:
    """Un vector por foto, con TinyCLIP: fotos parecidas dan vectores parecidos."""
    import onnxruntime

    s = onnxruntime.InferenceSession(str(modelo), providers=["CPUExecutionProvider"])
    texto = np.ones((1, 1), np.int64)  # el modelo también pide un texto, que no cambia el vector de la foto
    v = []
    for i in range(0, len(fotos), 32):
        x = np.stack([(np.asarray(f.resize((224, 224), Image.BICUBIC)) / 255 - MEDIA) / DESVIO for f in fotos[i:i + 32]])
        v.append(s.run(["image_embeds"], {"pixel_values": x.transpose(0, 3, 1, 2).astype(np.float32),
                                          "input_ids": texto, "attention_mask": texto})[0])
    v = np.concatenate(v)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def distintas(v: np.ndarray, h: np.ndarray) -> np.ndarray:
    """Deja una sola de cada grupo de fotos casi idénticas. Otro color de lo mismo cuenta como distinto."""
    repetida = np.triu((v @ v.T > 0.97) & (h @ h.T > 0.99), 1).any(0)
    return np.where(~repetida)[0]


def marca_legible(marca: str | None) -> str:
    """Algunas vienen también en japonés, como «Amazonベーシック(AmazonBasics)»: queda la parte en letras latinas."""
    return next((p for p in re.split(r"[()]", marca or "") if p and max(p) < "\u0250"), "")


def tipicas(v: np.ndarray, tipo: np.ndarray) -> np.ndarray:
    """El catálogo trae medias como sombreros: de cada tipo queda el 80 % más parecido a su grupo, con un tope."""
    quedan = []
    for t in np.unique(tipo):
        i = np.where(tipo == t)[0]
        parecido = v[i] @ v[i].mean(0)
        quedan.append(i[np.argsort(-parecido)[:min(POR_TIPO, round(len(i) * 0.8))]])
    return np.sort(np.concatenate(quedan))


def mapa(v: np.ndarray) -> np.ndarray:
    """Lleva los vectores a dos dimensiones, con los parecidos cerca."""
    from sklearn.manifold import TSNE

    p = TSNE(perplexity=35, metric="cosine", init="pca", random_state=7).fit_transform(v)
    p = (p - p.mean(0)) / np.abs(p - p.mean(0)).max() * len(v) ** 0.5 * 0.62  # en unidades de una foto
    for _ in range(80):  # separa las que se pisan
        d = p[:, None] - p[None]
        dist = np.linalg.norm(d, axis=2) + np.eye(len(p)) * 9
        p += (d / dist[..., None] * np.clip(1.05 - dist, 0, None)[..., None]).sum(1) * 0.3
    return p


def armar(datos: Path, sitio: Path) -> dict:
    (sitio / "fotos").mkdir(parents=True, exist_ok=True)
    filas = [(t, marca_legible(marca), limpiar(datos / f"fotos/{imagen}.jpg")) for imagen, _, t, marca in elegir(datos / "abo")]
    filas = [f for f in filas if f[2]]
    vectores = describir([f[2] for f in filas], datos / "tinyclip.onnx")
    dibujos = [trazos(f[2]) for f in filas]
    unicas = distintas(vectores, np.stack([forma(d, 16) for d in dibujos]))  # más fina: acá importa el detalle
    quedan = unicas[tipicas(vectores[unicas], np.array([filas[i][0] for i in unicas]))]
    filas = [filas[i] for i in quedan]
    fotos = [f[2] for f in filas]
    for vieja in (sitio / "fotos").glob("*.webp"):
        vieja.unlink()
    for i, f in enumerate(fotos):
        f.resize((256, 256), Image.LANCZOS).save(sitio / f"fotos/{i}.webp", quality=68, method=6)
    huellas = np.stack([forma(dibujos[i]) for i in quedan])
    lugares = mapa(vectores[quedan])
    columnas = int(np.ceil(len(fotos) ** 0.5))
    hoja = Image.new("RGB", (columnas * MOSAICO, -(-len(fotos) // columnas) * MOSAICO), "white")
    for i, f in enumerate(fotos):
        hoja.paste(f.resize((MOSAICO, MOSAICO), Image.LANCZOS), (i % columnas * MOSAICO, i // columnas * MOSAICO))
    hoja.save(sitio / "mosaico.avif", quality=24, speed=0)

    # Huellas en 4 bits, dos valores por byte. Se guardan comprimidas: el navegador las abre con DecompressionStream.
    q = np.round(huellas / huellas.max(1, keepdims=True) * 15).astype(np.uint8)
    (sitio / "formas.bin.gz").write_bytes(gzip.compress((q[:, ::2] << 4 | q[:, 1::2]).tobytes(), 9, mtime=0))
    marcas = sorted({f[1] for f in filas})
    catalogo = {
        "tipos": [t[0] for t in TIPOS], "marcas": marcas, "columnas": columnas, "mosaico": MOSAICO,
        "tipo": [f[0] for f in filas], "marca": [marcas.index(f[1]) for f in filas],
        "x": lugares[:, 0].round(1).tolist(), "y": lugares[:, 1].round(1).tolist(),
    }
    (sitio / "catalogo.json").write_text(json.dumps(catalogo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return catalogo
