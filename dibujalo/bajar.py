"""Baja lo necesario de las dos fuentes. Lo que ya está no se vuelve a pedir."""
import random
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import duckdb

from .tipos import TIPOS

ABO = "https://amazon-berkeley-objects.s3.amazonaws.com"
QUICKDRAW = "https://storage.googleapis.com/quickdraw_dataset/full/simplified"
TINYCLIP = ("https://huggingface.co/onnx-community/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M-ONNX/resolve/"
            "9463a9c508a344c837ffefe9d724f3827bf2dc79/onnx/model_quantized.onnx")
POR_TIPO = 130  # fotos a bajar; después se descartan las que no tienen fondo blanco


def bajar(url: str, destino: Path, bytes_maximos: int | None = None) -> None:
    if destino.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    pedido = urllib.request.Request(url, headers={"Range": f"bytes=0-{bytes_maximos}"} if bytes_maximos else {})
    parcial = destino.with_suffix(".parcial")
    parcial.write_bytes(urllib.request.urlopen(pedido, timeout=60).read())
    parcial.replace(destino)  # un corte no deja un archivo a medias que parezca completo


def elegir(carpeta: Path) -> list[tuple]:
    """(id de imagen, ruta, número de tipo, marca), al azar con semilla fija."""
    con = duckdb.connect()
    con.execute("create table tipos (n integer, codigo varchar)")
    con.executemany("insert into tipos values (?, ?)", [(n, c) for n, (_, cs, _) in enumerate(TIPOS) for c in cs])
    filas = con.execute("""
        with productos as (
          select main_image_id as id, product_type[1].value as codigo,
                 coalesce(list_filter(brand, lambda b: starts_with(b.language_tag, 'en'))[1].value, brand[1].value) as marca
          from read_json(?, format = 'newline_delimited', columns = {
            main_image_id: 'VARCHAR', product_type: 'STRUCT("value" VARCHAR)[]',
            brand: 'STRUCT(language_tag VARCHAR, "value" VARCHAR)[]'})
        )
        select p.id, any_value(i.path), t.n, min(p.marca)
        from productos p join tipos t using (codigo) join read_csv(?) i on i.image_id = p.id
        group by p.id, t.n qualify count(*) over (partition by p.id) = 1  -- una foto con dos tipos no sirve
        order by t.n, p.id""", [str(carpeta / "listings_*.json.gz"), str(carpeta / "images.csv.gz")]).fetchall()
    azar = random.Random(7)
    por_tipo = ([f for f in filas if f[2] == n] for n in range(len(TIPOS)))
    return [f for grupo in por_tipo for f in azar.sample(grupo, min(POR_TIPO, len(grupo)))]


def todo(datos: Path) -> None:
    tareas = [(f"{ABO}/images/metadata/images.csv.gz", datos / "abo/images.csv.gz"), (TINYCLIP, datos / "tinyclip.onnx")]
    tareas += [(f"{ABO}/listings/metadata/listings_{i}.json.gz", datos / f"abo/listings_{i}.json.gz") for i in "0123456789abcdef"]
    tareas += [(f"{QUICKDRAW}/{quote(q)}.ndjson", datos / f"garabatos/{q}.ndjson", 7_000_000) for _, _, q in TIPOS]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda t: bajar(*t), tareas))
        list(ex.map(lambda f: bajar(f"{ABO}/images/small/{f[1]}", datos / f"fotos/{f[0]}.jpg"), elegir(datos / "abo")))
