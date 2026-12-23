// Corre en un hilo aparte: buscar no frena el lápiz ni en un celular lento.
import { abrirFormas, buscar, crearRed, forma, rasterizar } from './red.js';

let red, formas, tipo;
onmessage = ({ data }) => {
  if (data.pesos) {
    red = crearRed(data.pesos);
    formas = abrirFormas(new Uint8Array(data.formas));
    tipo = data.tipo;
    return;
  }
  const r = rasterizar(data.trazos), probs = red(r);
  postMessage({ r, probs, elegidos: buscar(probs, forma(r), tipo, formas, 6) });
};
postMessage('listo');
