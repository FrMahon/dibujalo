# Dibujalo y lo encuentro

Dibujás un producto con el mouse o el dedo y una red neuronal que corre en tu navegador lo busca entre 1.574 fotos reales. Sin servidor, sin claves y sin costo por visita.

**[Probalo acá: frmahon.github.io/dibujalo](https://frmahon.github.io/dibujalo/)**

![A la izquierda, el dibujo de una silla en birome azul; a la derecha, las sillas más parecidas, con el dibujo calcado sobre la primera](docs/silla.webp)

1. [Cómo se usa](#1-cómo-se-usa)
2. [Cuánto acierta](#2-cuánto-acierta)
3. [Cómo funciona](#3-cómo-funciona)
4. [Correrlo en tu PC](#4-correrlo-en-tu-pc)
5. [Qué hay en cada carpeta](#5-qué-hay-en-cada-carpeta)
6. [Límites](#6-límites)
7. [Créditos y licencia](#7-créditos-y-licencia)

## 1. Cómo se usa

- **Dibujá en la hoja blanca.** Busca mientras dibujás, no hace falta terminar.
- **Mirá el catálogo.** Dice qué le parece y muestra los seis productos más parecidos, con tu dibujo calcado sobre el primero.
- **Si no querés dibujar,** tocá «Ver un ejemplo» y se dibuja solo.

| Al entrar | En el celular |
|---|---|
| <img src="docs/inicio.webp" width="560" alt="La hoja vacía a la izquierda y el catálogo completo a la derecha, con los productos parecidos cerca unos de otros"> | <img src="docs/celular.webp" width="210" alt="En el celular, la hoja con el dibujo de una gorra arriba y los sombreros encontrados abajo"> |

## 2. Cuánto acierta

| | |
|---|---|
| El primer producto es del tipo que se dibujó | **94 %** de 9.000 dibujos nuevos que el juego de Google había reconocido |
| Lo mismo con los que el juego no reconoció (7 % del total) | 36 % |
| Eligiendo al azar | 6 % |

La página muestra los errores de cada tipo en palitos de truco: cada palito es un dibujo errado de cada cien.

![Garabatos de cada tipo con sus errores en palitos: el paraguas falla 1 de cada 100 y el zapato, 5](docs/aciertos.webp)

**No hace falta terminar el dibujo.** Con la mitad del trazo ya acierta casi una de cada dos veces, y con el 80 %, 87 de cada 100.

![Aciertos según la parte del dibujo ya hecha: 8 % con la décima parte, 48 % con la mitad y 94 % con el dibujo entero](docs/avance.svg)

**Se equivoca entre cosas parecidas.** El error más común es tomar una valija por una cartera: pasa con 7 de cada 100.

![Matriz de confusión de los 18 tipos: los errores más comunes son valija por cartera, 7 de cada 100; cama por mesa, 5, y cartera por valija, 4](docs/confusion.svg)

- **Lo que peor sale** es la cama (88 %), que se confunde con la mesa.
- **Lo que no está medido** es el orden dentro de cada tipo. Se decide por parecido de siluetas y no hay una respuesta correcta contra la cual compararlo.

## 3. Cómo funciona

![El dibujo de la silla reducido a 32 por 32 píxeles, y lo que opina la red: silla 97 %, cama 1 %](docs/red.webp)

**Cuando dibujás, en el navegador:**

1. El dibujo se achica a 32 × 32 píxeles.
2. La red dice qué tipo de producto es.
3. Se compara la silueta del dibujo con la de cada foto, y se muestran las que mejor combinan tipo y silueta.

**Antes, una sola vez, en la PC:**

1. **Catálogo.** DuckDB lee Amazon Berkeley Objects y se bajan 130 fotos por tipo. Quedan hasta 100: se descartan las que no tienen fondo blanco y las casi repetidas o mal etiquetadas (medias cargadas como sombreros).
2. **Red.** Tres capas convolucionales entrenadas con PyTorch, en CPU, con 108.000 garabatos de Quick, Draw! También practica con dibujos sin terminar.
3. **Fondo.** TinyCLIP describe cada foto y t-SNE ubica cerca las parecidas.

**Para que sea liviano:**

- La red tiene 80.226 parámetros. Cada peso se redondea a uno de 15 valores y el archivo va comprimido: pesa 42 KB.
- Está reescrita en JavaScript sin bibliotecas ([`site/red.js`](site/red.js)) y corre en un hilo aparte para no frenar el lápiz. Una prueba compara sus números con los de PyTorch.
- La primera carga pesa unos 320 KB con compresión gzip, como la de GitHub Pages. En Lighthouse, en mi PC, el rendimiento da 100 en escritorio y una mediana de 95 en celular.

Antes de esto probé buscar directo con TinyCLIP, sin entrenar nada: acertaba el 18 % entre 12 tipos. Por eso hay una red propia.

## 4. Correrlo en tu PC

La página ya está armada en `site/`. Solo hace falta Python:

```sh
python -m http.server -d site
```

Después abrí <http://localhost:8000>.

Para rehacer todo desde cero hace falta Python 3.12 o más nuevo. Baja unos 260 MB y tarda alrededor de media hora en una PC común:

```sh
pip install -e ".[dev]"
python -m dibujalo todo
python -m pytest
```

## 5. Qué hay en cada carpeta

- [`site/`](site): la página, tal como se publica.
- [`dibujalo/`](dibujalo): lo que baja los datos, arma el catálogo, entrena la red y la mide.
- [`tests/`](tests): las pruebas. Algunas necesitan Node o Chrome.
- [`docs/`](docs): las decisiones de diseño, estas capturas y los gráficos.

## 6. Límites

- Conoce 18 tipos de producto. Si dibujás otra cosa, igual elige uno.
- El catálogo trae algunas etiquetas equivocadas: entre los paraguas hay un gazebo.
- Los ejemplos de la página están elegidos entre los dibujos que salen bien.

## 7. Créditos y licencia

- Fotos: [Amazon Berkeley Objects](https://amazon-berkeley-objects.s3.amazonaws.com/index.html), CC BY 4.0, recortadas y achicadas.
- Garabatos: [Quick, Draw! Dataset](https://github.com/googlecreativelab/quickdraw-dataset) de Google, CC BY 4.0.
- [TinyCLIP](https://github.com/wkcn/TinyCLIP), MIT. Tipografías Shantell Sans y Schibsted Grotesk, OFL.
- El código de este repositorio es [MIT](LICENSE). No es una tienda ni tiene relación con Amazon ni Google.
