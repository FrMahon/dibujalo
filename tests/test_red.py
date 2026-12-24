import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
import torch

from dibujalo.garabatos import forma, rasterizar
from dibujalo.graficos import hasta
from dibujalo.red import Red, exportar, redondear

SITIO = Path(__file__).parent.parent / "site"
CASA = [[[0, 100, 200, 0, 0, 200, 200], [100, 0, 100, 100, 220, 220, 100]], [[80, 80], [220, 150]]]
PUNTO = [[[50], [70]]]
RAYA = [[[0, 300], [10, 10]]]


def test_el_dibujo_se_centra_y_no_depende_del_tamano_ni_del_lugar():
    a = rasterizar(CASA)
    b = rasterizar([[[x * 3 + 40 for x in xs], [y * 3 - 7 for y in ys]] for xs, ys in CASA])
    assert a.shape == (32, 32) and a.min() == 0 and a.max() == 1
    assert np.allclose(a, b, atol=1e-5)
    filas, cols = np.where(a > 0.5)
    assert abs((filas.min() + filas.max()) / 2 - 15.5) <= 0.5 and abs((cols.min() + cols.max()) / 2 - 15.5) <= 0.5


def test_un_punto_y_una_raya_no_rompen():
    for t in (PUNTO, RAYA):
        assert np.isfinite(rasterizar(t)).all() and rasterizar(t).max() > 0
        assert np.isfinite(forma(rasterizar(t))).all()


def test_un_dibujo_a_medio_hacer():
    ele = [[[0, 100], [0, 0]], [[100, 100], [0, 100]]]
    assert hasta(ele, 0.25) == [[[0, 50], [0, 0]]]
    assert hasta(ele, 0.75) == [ele[0], [[100, 100], [0, 50]]]
    assert hasta(ele, 1) == ele


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
def test_el_navegador_calcula_lo_mismo(tmp_path):
    torch.manual_seed(0)
    red = redondear(Red()).eval()
    exportar(red, tmp_path / "red.bin.gz")
    codigo = (SITIO / "red.js").read_text(encoding="utf-8") + f"""
import {{ readFileSync }} from 'node:fs';
import {{ gunzipSync }} from 'node:zlib';
const b = gunzipSync(readFileSync({json.dumps(str(tmp_path / 'red.bin.gz'))}));
const red = crearRed(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
console.log(JSON.stringify({json.dumps([CASA, PUNTO, RAYA])}.map((t) => {{
  const r = rasterizar(t); return [[...r], [...forma(r)], [...red(r)]]; }})));"""
    r = subprocess.run(["node", "--input-type=module", "-"], input=codigo, capture_output=True, text=True,
                       encoding="utf-8", check=True)
    for trazos, (raster, f, p) in zip((CASA, PUNTO, RAYA), json.loads(r.stdout), strict=True):
        x = rasterizar(trazos)
        assert np.allclose(raster, x.ravel(), atol=1e-4)
        assert np.allclose(f, forma(x), atol=1e-4)
        with torch.no_grad():
            esperado = red(torch.tensor(x)[None, None]).softmax(1)[0].numpy()
        assert np.allclose(p, esperado, atol=1e-4)
        assert sum(p) == pytest.approx(1, abs=1e-5)
