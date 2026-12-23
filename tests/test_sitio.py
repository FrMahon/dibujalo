"""Los archivos publicados coinciden entre sí y el navegador busca igual que la medición."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from dibujalo.garabatos import forma, rasterizar
from dibujalo.medir import abrir_formas, buscar
from dibujalo.tipos import TIPOS

SITIO = Path(__file__).parent.parent / "site"
CATALOGO = json.loads((SITIO / "catalogo.json").read_text(encoding="utf-8"))
MEDIDAS = json.loads((SITIO / "medidas.json").read_text(encoding="utf-8"))


def test_los_archivos_coinciden():
    n = len(CATALOGO["tipo"])
    assert {len(CATALOGO[k]) for k in ("tipo", "marca", "x", "y")} == {n}
    assert abrir_formas(SITIO / "formas.bin.gz").shape == (n, 256)
    assert {f.stem for f in (SITIO / "fotos").glob("*.webp")} == {str(i) for i in range(n)}
    assert set(CATALOGO["tipo"]) == set(range(len(TIPOS)))
    assert len(MEDIDAS["por_tipo"]) == len(MEDIDAS["ejemplos"]) == len(TIPOS)


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
def test_los_ejemplos_encuentran_su_tipo_y_node_busca_igual_que_python():
    codigo = (SITIO / "red.js").read_text(encoding="utf-8") + f"""
import {{ readFileSync }} from 'node:fs';
import {{ gunzipSync }} from 'node:zlib';
const leer = (f) => readFileSync({json.dumps(SITIO.as_posix() + "/")} + f);
const b = leer('red.bin'), {{ tipo }} = JSON.parse(leer('catalogo.json')), {{ ejemplos }} = JSON.parse(leer('medidas.json'));
const red = crearRed(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), formas = abrirFormas(gunzipSync(leer('formas.bin.gz')));
console.log(JSON.stringify(ejemplos.map((t) => {{
  const r = rasterizar(t), p = red(r); return [[...p], buscar(p, forma(r), tipo, formas, 6)]; }})));"""
    r = subprocess.run(["node", "--input-type=module", "-"], input=codigo, capture_output=True, text=True,
                       encoding="utf-8", check=True)
    tipo, formas = np.array(CATALOGO["tipo"]), abrir_formas(SITIO / "formas.bin.gz")
    for n, (trazos, (probs, elegidos)) in enumerate(zip(MEDIDAS["ejemplos"], json.loads(r.stdout), strict=True)):
        assert elegidos == buscar(np.array([probs]), forma(rasterizar(trazos))[None], tipo, formas)[0, :6].tolist()
        assert set(tipo[elegidos]) == {n}


def test_el_readme_dice_los_aciertos_medidos():
    readme, dificiles = (SITIO.parent / "README.md").read_text(encoding="utf-8"), MEDIDAS["no_reconocidos"]
    assert f"**{MEDIDAS['primero']:.0%}".replace("%", " %**") in readme
    assert f"({dificiles['parte']:.0%} del total) | {dificiles['primero']:.0%} |".replace("%", " %") in readme


def test_la_descripcion_dice_cuantos_productos_hay():
    assert f"{len(CATALOGO['tipo']):,} fotos".replace(",", ".") in (SITIO / "index.html").read_text(encoding="utf-8")
