import duckdb
import numpy as np
import pytest
from PIL import Image

from dibujalo.catalogo import armar, distintas, limpiar, marca_legible


@pytest.mark.parametrize("marca, queda", [("Rivet", "Rivet"), ("Amazonベーシック(AmazonBasics)", "AmazonBasics"),
                                          ("Eono(イオーノ)", "Eono"), ("ベーシック", ""), (None, "")])
def test_la_marca_queda_en_letras_latinas(marca, queda):
    assert marca_legible(marca) == queda


def test_saca_la_repetida_pero_no_la_misma_forma_en_otro_color():
    v, h = np.eye(3)[[0, 0, 1]], np.eye(3)[[0, 0, 0]]
    assert distintas(v, h).tolist() == [0, 2]


def test_solo_pasan_fotos_con_fondo_blanco_y_el_producto_queda_centrado(tmp_path):
    foto = Image.new("RGB", (256, 256), "white")
    foto.paste("navy", (10, 20, 130, 220))
    foto.save(tmp_path / "a.png")
    a = np.asarray(limpiar(tmp_path / "a.png"))
    filas, cols = np.where(a[..., 0] < 100)
    assert a.shape[0] == a.shape[1] and abs(cols.min() + cols.max() + 1 - a.shape[1]) <= 1 and len(filas) == 120 * 200
    Image.new("RGB", (256, 256), "gray").save(tmp_path / "b.png")
    assert limpiar(tmp_path / "b.png") is None


def test_si_faltan_los_datos_no_se_pierden_las_fotos_publicadas(tmp_path):
    foto = tmp_path / "site/fotos/0.webp"
    foto.parent.mkdir(parents=True)
    foto.touch()
    with pytest.raises(duckdb.IOException):
        armar(tmp_path / "datos", tmp_path / "site")
    assert foto.exists()
