// Lo que se dibuja en birome fuera de la hoja: garabatos calcados y palitos para contar errores.
const SVG = 'http://www.w3.org/2000/svg';

// Lleva el dibujo a un cuadrado de lado 1 con el mismo margen que las fotos (catalogo.py las recorta con 6 % de aire).
export function calcar(trazos, espejo = false) {
  const xs = trazos.flatMap((t) => t[0]), ys = trazos.flatMap((t) => t[1]);
  const medio = (v) => { let a = Infinity, b = -Infinity; for (const n of v) { a = Math.min(a, n); b = Math.max(b, n); } return [(a + b) / 2, b - a]; };
  const [cx, ancho] = medio(xs), [cy, alto] = medio(ys), k = 1 / 1.06 / Math.max(ancho, alto, 1), kx = espejo ? -k : k;
  // El h0 final hace visible un trazo de un solo punto.
  return trazos.map(([x, y]) => `M${x.map((v, i) => `${((v - cx) * kx + 0.5).toFixed(3)} ${((y[i] - cy) * k + 0.5).toFixed(3)}`).join('L')}h0`).join('');
}

// Como en el truco: cuatro palitos hacen un cuadrado y el quinto lo cruza.
export function palitos(n) {
  const lados = ['M3 21L2 3', 'M2 2L20 3', 'M21 2L20 20', 'M21 21L3 20', 'M4 19L19 4'];
  return Array.from({ length: n }, (_, i) => lados[i % 5].replace(/(\d+) (\d+)/g, (_, x, y) => `${+x + Math.floor(i / 5) * 29} ${y}`)).join('');
}

export function dibujito(caja, d, clase) {
  const svg = document.createElementNS(SVG, 'svg'), trazo = document.createElementNS(SVG, 'path');
  svg.setAttribute('viewBox', caja);
  svg.setAttribute('class', clase);
  svg.setAttribute('aria-hidden', 'true');
  trazo.setAttribute('d', d);
  svg.append(trazo);
  return svg;
}
