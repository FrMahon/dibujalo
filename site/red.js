// La misma cuenta que dibujalo/garabatos.py y dibujalo/red.py, sin bibliotecas.
const LADO = 32, UTIL = 26, ANCHO = 1.9, CANALES = [1, 24, 48, 96];

// trazos: [[xs, ys], ...]
export function rasterizar(trazos) {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [xs, ys] of trazos) {
    for (const x of xs) { if (x < x0) x0 = x; if (x > x1) x1 = x; }
    for (const y of ys) { if (y < y0) y0 = y; if (y > y1) y1 = y; }
  }
  const escala = UTIL / Math.max(x1 - x0, y1 - y0, 1), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const r = new Float32Array(LADO * LADO), alcance = ANCHO / 2 + 0.5;
  for (const [xs, ys] of trazos) {
    for (let i = 0; i < Math.max(xs.length - 1, 1); i++) {
      const j = Math.min(i + 1, xs.length - 1);
      const ax = (xs[i] - cx) * escala + LADO / 2, ay = (ys[i] - cy) * escala + LADO / 2;
      const dx = (xs[j] - xs[i]) * escala, dy = (ys[j] - ys[i]) * escala, largo = Math.max(dx * dx + dy * dy, 1e-6);
      // Solo los píxeles que el tramo puede tocar.
      const f1 = Math.min(LADO, Math.ceil(Math.max(ay, ay + dy) + alcance));
      const c1 = Math.min(LADO, Math.ceil(Math.max(ax, ax + dx) + alcance));
      for (let f = Math.max(0, Math.floor(Math.min(ay, ay + dy) - alcance)); f < f1; f++) {
        for (let c = Math.max(0, Math.floor(Math.min(ax, ax + dx) - alcance)); c < c1; c++) {
          const px = c + 0.5 - ax, py = f + 0.5 - ay;
          const t = Math.min(1, Math.max(0, (px * dx + py * dy) / largo));
          const v = Math.min(1, alcance - Math.hypot(px - t * dx, py - t * dy));
          if (v > r[f * LADO + c]) r[f * LADO + c] = v;
        }
      }
    }
  }
  return r;
}

export function forma(r) {
  const v = new Float32Array(256);
  for (let f = 0; f < LADO; f++) {
    for (let c = 0; c < LADO; c++) {
      const x = r[f * LADO + c];
      if (!x) continue;
      for (let i = Math.max(0, f - 2); i <= Math.min(LADO - 1, f + 2); i++) {
        for (let j = Math.max(0, c - 2); j <= Math.min(LADO - 1, c + 2); j++) v[(i >> 1) * 16 + (j >> 1)] += x;
      }
    }
  }
  const largo = Math.max(Math.hypot(...v), 1e-6);
  return v.map((x) => x / largo);
}

function convolucion(x, lado, entran, { pesos, escala, sesgo }) {
  const salen = escala.length, mitad = lado / 2, ancho = lado + 2;
  // Con un borde de ceros, los nueve pesos se aplican juntos sin mirar los límites.
  const borde = new Float32Array(entran * ancho * ancho), salida = new Float32Array(salen * mitad * mitad), mapa = new Float32Array(ancho * ancho);
  for (let e = 0; e < entran; e++) {
    for (let f = 0; f < lado; f++) borde.set(x.subarray((e * lado + f) * lado, (e * lado + f + 1) * lado), (e * ancho + f + 1) * ancho + 1);
  }
  for (let s = 0; s < salen; s++) {
    mapa.fill(0);
    for (let e = 0; e < entran; e++) {
      const k = (s * entran + e) * 9, base = e * ancho * ancho;
      const a = pesos[k], b = pesos[k + 1], c = pesos[k + 2], d = pesos[k + 3], g = pesos[k + 4], h = pesos[k + 5], l = pesos[k + 6], m = pesos[k + 7], n = pesos[k + 8];
      for (let f = 1; f <= lado; f++) {
        for (let o = f * ancho + 1, i = base + o; o <= f * ancho + lado; o++, i++) {
          mapa[o] += a * borde[i - ancho - 1] + b * borde[i - ancho] + c * borde[i - ancho + 1] + d * borde[i - 1] + g * borde[i] + h * borde[i + 1]
            + l * borde[i + ancho - 1] + m * borde[i + ancho] + n * borde[i + ancho + 1];
        }
      }
    }
    for (let f = 0; f < mitad; f++) {
      for (let c = 0; c < mitad; c++) {
        const i = (f * 2 + 1) * ancho + c * 2 + 1;
        salida[(s * mitad + f) * mitad + c] = Math.max(0, Math.max(mapa[i], mapa[i + 1], mapa[i + ancho], mapa[i + ancho + 1]) * escala[s] + sesgo[s]);
      }
    }
  }
  return salida;
}

export function crearRed(buffer) {
  const rasgos = CANALES.at(-1) * 16;
  // El archivo trae primero los números reales (escalas y sesgos) y después los pesos de 8 bits.
  const convs = CANALES.slice(1).map((s, i) => [s, CANALES[i] * 9]);
  const fijos = convs.reduce((a, [s, n]) => a + 8 * s + s * n, 0);
  const capas = [...convs, [(buffer.byteLength - fijos) / (8 + rasgos), rasgos]];
  let real = 0, entero = capas.reduce((a, [s]) => a + 8 * s, 0);
  const partes = capas.map(([s, n]) => {
    const p = {
      escala: new Float32Array(buffer, real, s), sesgo: new Float32Array(buffer, real + 4 * s, s),
      pesos: new Int8Array(buffer, entero, s * n),
    };
    real += 8 * s; entero += s * n;
    return p;
  });
  return (raster) => {
    let x = raster, lado = LADO;
    for (let i = 0; i < 3; i++, lado /= 2) x = convolucion(x, lado, CANALES[i], partes[i]);
    const { escala, sesgo, pesos } = partes[3];
    const u = Array.from(escala, (e, s) => {
      let t = 0;
      for (let i = 0; i < rasgos; i++) t += pesos[s * rasgos + i] * x[i];
      return t * e + sesgo[s];
    });
    const tope = Math.max(...u), exp = u.map((v) => Math.exp(v - tope)), total = exp.reduce((a, b) => a + b);
    return exp.map((v) => v / total);
  };
}

// Parecido de la silueta con la de la foto n: derecha y espejada.
export function parecido(huella, formas, n) {
  let a = 0, b = 0;
  for (let i = 0, j = n * 256; i < 256; i++, j++) { a += huella[i] * formas[j]; b += huella[(i & ~15) + 15 - (i & 15)] * formas[j]; }
  return [a, b];
}

// Primero qué es (la red) y después cuánto se parece la silueta, también espejada. Devuelve índices, mejor primero.
export function buscar(probs, huella, tipo, formas, cuantos) {
  const puntaje = tipo.map((t, n) => probs[t] + 0.35 * Math.max(...parecido(huella, formas, n)));
  return tipo.map((_, n) => n).sort((a, b) => puntaje[b] - puntaje[a]).slice(0, cuantos);
}

// Dos valores de 4 bits por byte → huellas de largo 1.
export function abrirFormas(bytes) {
  const f = new Float32Array(bytes.length * 2);
  for (let i = 0; i < bytes.length; i++) { f[i * 2] = bytes[i] >> 4; f[i * 2 + 1] = bytes[i] & 15; }
  for (let n = 0; n < f.length; n += 256) {
    const v = f.subarray(n, n + 256), largo = Math.hypot(...v) || 1;
    for (let i = 0; i < 256; i++) v[i] /= largo;
  }
  return f;
}
