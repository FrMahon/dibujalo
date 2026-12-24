# Dibujalo y lo encuentro: diseño

Aprobado el 2026-12-22. Pieza de portafolio: quien entra dibuja un producto y lo encuentra en un catálogo real.

- **Costo cero.** Sin API, sin claves y sin servidor. Página estática.
- **Eficiencia.** Las fotos se procesan una vez, acá. En el navegador corre solo una red convolucional propia para el
  dibujo, en JavaScript sin dependencias. Meta: menos de 1 MB en la primera carga.
- **Carga.** El CSS va dentro de `index.html`, con su sha256 en la CSP, para ahorrar un viaje. Las tipografías están
  recortadas a las letras y signos del español: la de títulos no tiene números y la de texto no tiene kerning. No se precargan:
  sube unos puntos en Lighthouse, pero la búsqueda queda lista 180 ms más tarde en un celular con 4G lento.
- **Versiones.** Al publicar, `dibujalo/sellar.py` agrega `?v=` a los archivos de la copia que se sube, para que nadie mezcle
  los guardados con los nuevos. En el repo quedan sin sellar.
- **Búsqueda en dos pasos.** La red dice qué es (18 tipos); después se ordena por parecido de forma con cada foto.
- **Datos.** Fotos de Amazon Berkeley Objects y garabatos de Quick, Draw!, ambos CC BY 4.0.
- **Medición honesta.** Dibujos que la red no vio. El orden por forma no tiene respuesta correcta y se dice.
- **Look.** Hoja blanca y birome azul. Las fotos tienen fondo blanco, así que flotan sin recuadros. El fondo en
  movimiento es el catálogo completo como mapa (parecidos cerca) y la cámara viaja a lo que dibujás.
- **Lo azul lo dibujó alguien; lo que tiene color es una foto.** El trazo se calca en vivo sobre la primera foto, con el
  mismo encuadre (y espejado) con que se compara. Los errores por tipo van en palitos de truco junto a un garabato real.
- **Sin dibujar también se puede.** Ejemplos con teclado; movimiento reducido y botón de pausa.

Alternativa descartada: TinyCLIP en el navegador. En la prueba con 12 tipos acertó 18 % sin entrenar y 69 % con una capa
entrenada, con 8,9 MB de modelo más el motor. Queda solo para armar el mapa.
