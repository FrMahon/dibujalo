"""Los archivos publicados coinciden entre sí y el navegador busca igual que la medición."""
import json
import os
import re
import shutil
import subprocess
from base64 import b64encode
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import numpy as np
import pytest
from PIL import Image

from dibujalo.garabatos import forma, rasterizar
from dibujalo.medir import abrir_formas, buscar
from dibujalo.sellar import sellar
from dibujalo.tipos import TIPOS

SITIO = Path(__file__).parent.parent / "site"
CATALOGO = json.loads((SITIO / "catalogo.json").read_text(encoding="utf-8"))
MEDIDAS = json.loads((SITIO / "medidas.json").read_text(encoding="utf-8"))
CHROME = shutil.which("google-chrome") or shutil.which("chrome", path=r"C:\Program Files\Google\Chrome\Application")


def test_los_archivos_coinciden():
    n = len(CATALOGO["tipo"])
    assert {len(CATALOGO[k]) for k in ("tipo", "marca", "x", "y")} == {n}
    assert abrir_formas(SITIO / "formas.bin.gz").shape == (n, 64)
    assert {f.stem for f in (SITIO / "fotos").glob("*.webp")} == {str(i) for i in range(n)}
    assert set(CATALOGO["tipo"]) == set(range(len(TIPOS)))
    assert len(MEDIDAS["por_tipo"]) == len(MEDIDAS["ejemplos"]) == len(TIPOS)


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
def test_los_ejemplos_encuentran_su_tipo_y_node_busca_igual_que_python():
    codigo = (SITIO / "red.js").read_text(encoding="utf-8") + f"""
import {{ readFileSync }} from 'node:fs';
import {{ gunzipSync }} from 'node:zlib';
const leer = (f) => readFileSync({json.dumps(SITIO.as_posix() + "/")} + f);
const b = gunzipSync(leer('red.bin.gz')), {{ tipo }} = JSON.parse(leer('catalogo.json')), {{ ejemplos }} = JSON.parse(leer('medidas.json'));
const red = crearRed(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), formas = abrirFormas(gunzipSync(leer('formas.bin.gz')));
console.log(JSON.stringify(ejemplos.map((t) => {{
  const r = rasterizar(t), p = red(r); return [[...p], buscar(p, forma(r), tipo, formas, 6)]; }})));"""
    r = subprocess.run(["node", "--input-type=module", "-"], input=codigo, capture_output=True, text=True,
                       encoding="utf-8", check=True)
    tipo, formas = np.array(CATALOGO["tipo"]), abrir_formas(SITIO / "formas.bin.gz")
    for n, (trazos, (probs, elegidos)) in enumerate(zip(MEDIDAS["ejemplos"], json.loads(r.stdout), strict=True)):
        assert elegidos == buscar(np.array([probs]), forma(rasterizar(trazos))[None], tipo, formas)[0, :6].tolist()
        assert set(tipo[elegidos]) == {n}


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
def test_el_calco_entra_en_la_foto_y_los_palitos_se_cuentan():
    codigo = (SITIO / "garabato.js").read_text(encoding="utf-8") + """
const t = [[[10, 210], [5, 105]], [[60], [55]]];
console.log(JSON.stringify([calcar(t), calcar(t, true), calcar([[[7], [7]]]), [0, 5, 11].map((n) => palitos(n).split('M').length - 1)]));"""
    r = subprocess.run(["node", "--input-type=module", "-"], input=codigo, capture_output=True, text=True,
                       encoding="utf-8", check=True)
    assert json.loads(r.stdout) == ["M0.028 0.264L0.972 0.736h0M0.264 0.500h0", "M0.972 0.264L0.028 0.736h0M0.736 0.500h0",
                                    "M0.500 0.500h0", [0, 5, 11]]


@pytest.fixture
def modulos(tmp_path):
    """Copia de los .js con un package.json: sin él, Node no los lee como módulos."""
    for f in SITIO.glob("*.js"):
        shutil.copy(f, tmp_path)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    return tmp_path


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
def test_el_buscador_responde_a_un_dibujo(modulos):
    codigo = f"""
import {{ readFileSync }} from 'node:fs';
import {{ gunzipSync }} from 'node:zlib';
const leer = (f) => readFileSync({json.dumps(SITIO.as_posix() + "/")} + f), mensajes = [];
Object.assign(globalThis, {{ onmessage: null, postMessage: (m) => mensajes.push(m) }});
await import('./buscador.js');
const {{ tipo }} = JSON.parse(leer('catalogo.json')), trazos = JSON.parse(leer('medidas.json')).ejemplos[0];
onmessage({{ data: {{ pesos: new Uint8Array(gunzipSync(leer('red.bin.gz'))).buffer, formas: gunzipSync(leer('formas.bin.gz')), tipo }} }});
onmessage({{ data: {{ trazos }} }});
const [listo, {{ r, probs, elegidos, espejo }}] = mensajes;
console.log(JSON.stringify([listo, r.length, probs.length, elegidos.map((n) => tipo[n]), typeof espejo]));"""
    (modulos / "prueba.js").write_text(codigo, encoding="utf-8")
    r = subprocess.run(["node", "prueba.js"], cwd=modulos, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["listo", 32 * 32, len(TIPOS), [0] * 6, "boolean"]


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
@pytest.mark.parametrize("archivo", ["app.js", "mapa.js"])
def test_no_hay_errores_de_sintaxis(modulos, archivo):
    r = subprocess.run(["node", "--check", archivo], cwd=modulos, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr


# En GitHub no se saltea: si un día falta Chrome, tiene que fallar.
@pytest.mark.skipif(not CHROME and not os.environ.get("CI"), reason="hace falta Chrome")
def test_la_pagina_carga_en_un_navegador_tal_como_se_publica(tmp_path):
    sitio, pedidos = tmp_path / "site", []
    shutil.copytree(SITIO, sitio)
    sellar(sitio, "abc1234")

    class Servidor(SimpleHTTPRequestHandler):
        def log_request(self, *_):
            pedidos.append(self.path)

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Servidor, directory=sitio)) as servidor:
        Thread(target=servidor.serve_forever, daemon=True).start()
        try:
            r = subprocess.run([CHROME, "--headless=new", f"--user-data-dir={tmp_path / 'chrome'}", "--virtual-time-budget=8000", "--dump-dom",
                                f"http://127.0.0.1:{servidor.server_port}/"], capture_output=True, text=True, encoding="utf-8", timeout=60)
        finally:
            servidor.shutdown()
    assert r.stdout.count("de cada 100: suele ver") == len(TIPOS), r.stderr
    # Uno sin sellar se bajaría dos veces o quedaría viejo después de publicar.
    sellados = {p.removesuffix("?v=abc1234") for p in pedidos if p.endswith("?v=abc1234")}
    assert {"/app.js", "/red.js", "/buscador.js", "/catalogo.json", "/red.bin.gz", "/mosaico.avif"} <= sellados
    assert [p for p in pedidos if re.search(r"\.(js|json|gz|avif|webp)$", p)] == []


def test_el_readme_dice_los_aciertos_medidos():
    readme, dificiles = (SITIO.parent / "README.md").read_text(encoding="utf-8"), MEDIDAS["no_reconocidos"]
    assert f"**{MEDIDAS['primero']:.0%}".replace("%", " %**") in readme
    assert f"({dificiles['parte']:.0%} del total) | {dificiles['primero']:.0%} |".replace("%", " %") in readme


def test_los_graficos_son_de_la_ultima_medicion():
    avance, confusion = ((SITIO.parent / f"docs/{n}.svg").read_text(encoding="utf-8") for n in ("avance", "confusion"))
    assert f">{MEDIDAS['primero']:.0%}</text>".replace("%", " %") in avance
    aciertos = re.findall('fill="#F3F4F8"/>\n<text [^>]*>(\\d+)<', confusion)
    assert aciertos == [f"{m['acierto'] * 100:.0f}" for m in MEDIDAS["por_tipo"]]


def test_la_pagina_permite_sus_propios_estilos():
    """Con otro sha256 el navegador ignora los estilos sin avisar."""
    pagina = (SITIO / "index.html").read_text(encoding="utf-8")
    estilos = re.search("<style>(.*)</style>", pagina, re.S)[1]
    assert f"style-src 'sha256-{b64encode(sha256(estilos.encode()).digest()).decode()}'" in pagina


def test_lo_que_se_precarga_existe():
    rutas = re.findall('rel="(?:module)?preload" href="([^"]+)"', (SITIO / "index.html").read_text(encoding="utf-8"))
    assert rutas and [r for r in rutas if not (SITIO / r).exists()] == []


def test_la_imagen_para_compartir_existe_y_mide_lo_que_dice():
    pagina = (SITIO / "index.html").read_text(encoding="utf-8")
    archivo = re.search('og:image" content="https://frmahon.github.io/dibujalo/([^"]+)"', pagina)[1]
    medidas = tuple(int(re.search(f'og:image:{m}" content="(\\d+)"', pagina)[1]) for m in ("width", "height"))
    with Image.open(SITIO / archivo) as imagen:
        assert imagen.size == medidas


def test_la_descripcion_dice_cuantos_productos_hay():
    assert f"{len(CATALOGO['tipo']):,} fotos".replace(",", ".") in (SITIO / "index.html").read_text(encoding="utf-8")
