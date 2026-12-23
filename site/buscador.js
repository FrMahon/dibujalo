// Corre en un hilo aparte: buscar no frena el lápiz ni en un celular lento.
import { abrirFormas, buscar, crearRed, forma, parecido, rasterizar } from './red.js';

let red, formas, tipo;
onmessage = ({ data }) => {
  if (data.pesos) {
    red = crearRed(data.pesos);
    formas = abrirFormas(new Uint8Array(data.formas));
    tipo = data.tipo;
    return;
  }
  const r = rasterizar(data.trazos), probs = red(r), huella = forma(r);
  const elegidos = buscar(probs, huella, tipo, formas, 6), [derecho, espejado] = parecido(huella, formas, elegidos[0]);
  postMessage({ r, probs, elegidos, espejo: espejado > derecho });
};
postMessage('listo');
