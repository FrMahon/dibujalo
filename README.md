# Dibujalo y lo encuentro

Dibujás un producto con el mouse o el dedo y una red neuronal que corre en tu navegador lo busca entre 1.574 fotos reales. Sin servidor, sin claves y sin costo por visita.

![La página: a la izquierda un dibujo de un zapato, a la derecha los zapatos más parecidos, con el dibujo calcado sobre el primero](docs/captura.png)

## Resultados

| | |
|---|---|
| El primer producto es del tipo que se dibujó | **94 %** de 9.000 dibujos nuevos que el juego de Google había reconocido |
| Lo mismo con los que el juego no reconoció (7 % del total) | 36 % |
| Eligiendo al azar | 6 % |
| Tamaño de la red | 81 KB, 80.226 parámetros |
| Primera carga de la página | unos 510 KB |

El tipo que peor sale es la cama (89 %), que se confunde con la mesa. El orden dentro de cada tipo se decide por parecido de siluetas y **no está medido**: no hay una respuesta correcta contra la cual compararlo.

## Cómo funciona

1. **Datos.** DuckDB lee el catálogo de Amazon Berkeley Objects y elige 130 productos por tipo. Se descartan fotos sin fondo blanco, casi repetidas o mal etiquetadas (medias cargadas como sombreros).
2. **Red.** Tres capas convolucionales entrenadas con PyTorch, en CPU, con 108.000 garabatos de Quick, Draw! También practica con dibujos sin terminar, para responder mientras dibujás.
3. **Navegador.** Los pesos se guardan en 8 bits y la red está reescrita en JavaScript sin bibliotecas (`site/red.js`), en un hilo aparte para no frenar el lápiz. Una prueba compara sus números con los de PyTorch.
4. **Búsqueda.** La red decide el tipo; después se compara la silueta del dibujo con la de cada foto.
5. **Fondo.** TinyCLIP describe cada foto una sola vez, en la PC, y t-SNE ubica cerca las parecidas.

Antes de esto probé buscar directo con TinyCLIP, sin entrenar nada: acertaba el 18 % entre 12 tipos. Por eso hay una red propia.

## Correrlo

La página ya está armada en `site/`:

```sh
python -m http.server -d site
```

Para rehacer todo desde cero (baja unos 260 MB y tarda alrededor de media hora en una PC común):

```sh
pip install -e ".[dev]"
python -m dibujalo todo
python -m pytest
```

## Límites

- Conoce 18 tipos de producto. Si dibujás otra cosa, igual elige uno.
- Los ejemplos de la página están elegidos entre los dibujos que salen bien.

## Créditos

- Fotos: [Amazon Berkeley Objects](https://amazon-berkeley-objects.s3.amazonaws.com/index.html), CC BY 4.0, recortadas y achicadas.
- Garabatos: [Quick, Draw! Dataset](https://github.com/googlecreativelab/quickdraw-dataset) de Google, CC BY 4.0.
- [TinyCLIP](https://github.com/wkcn/TinyCLIP), MIT. Tipografías Shantell Sans y Schibsted Grotesk, OFL.
- El código de este repositorio es MIT. No es una tienda ni tiene relación con Amazon ni Google.
