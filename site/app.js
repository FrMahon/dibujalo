import { abrirFormas, buscar, crearRed, forma, rasterizar } from './red.js';
import { crearMapa } from './mapa.js';

const $ = (id) => document.getElementById(id);
const UN = { sillón: 'un', zapato: 'un', sombrero: 'un', paraguas: 'un', reloj: 'un', auriculares: 'unos', ventilador: 'un' };
const con = (t) => `${UN[t] ?? 'una'} ${t}`;
const pct = (p) => `${Math.round(p * 100)} %`;
const quieto = matchMedia('(prefers-reduced-motion: reduce)');

function crear(tag, texto = '', clase = '') {
  const e = document.createElement(tag);
  e.textContent = texto;
  e.className = clase;
  return e;
}

function barra(nombre, valor, nota) {
  const li = crear('li', '', 'barra'), i = crear('i');
  i.style.scale = `${valor} 1`;
  li.append(crear('span', nombre), i, crear('span', pct(valor)));
  if (nota) li.append(crear('small', nota));
  return li;
}

// Hoja: guarda los trazos y avisa cuando cambian.
function crearHoja(canvas, alCambiar) {
  const ctx = canvas.getContext('2d');
  let trazos = [], actual = null, turno = 0;

  function lapiz() {
    Object.assign(ctx, { strokeStyle: '#2036D6', fillStyle: '#2036D6', lineWidth: 5, lineCap: 'round', lineJoin: 'round' });
  }
  function pintar([xs, ys], desde = 0) {
    ctx.beginPath();
    ctx.moveTo(xs[desde], ys[desde]);
    for (let i = desde; i < xs.length; i++) ctx.lineTo(xs[i], ys[i]);
    ctx.stroke();
  }
  function repintar() {
    ctx.clearRect(0, 0, canvas.clientWidth, canvas.clientHeight);
    trazos.forEach((t) => pintar(t));
  }
  function cambiar(terminado) {
    for (const b of ['deshacer', 'borrar']) $(b).hidden = !trazos.length;
    $('consigna').hidden = trazos.length > 0;
    alCambiar(trazos, terminado);
  }
  function limpiar() { turno++; trazos = []; actual = null; repintar(); }

  let deEjemplo = false;
  canvas.addEventListener('pointerdown', (e) => {
    if (e.button || actual) return;
    if (deEjemplo) { limpiar(); deEjemplo = false; }
    turno++;
    canvas.setPointerCapture(e.pointerId);
    actual = { id: e.pointerId, t: [[e.offsetX], [e.offsetY]] };
    trazos.push(actual.t);
    pintar(actual.t);
    cambiar(false);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (e.pointerId !== actual?.id) return;
    const [xs, ys] = actual.t;
    if (Math.hypot(e.offsetX - xs.at(-1), e.offsetY - ys.at(-1)) < 3) return;
    xs.push(e.offsetX); ys.push(e.offsetY);
    pintar(actual.t, xs.length - 2);
    cambiar(false);
  });
  const soltar = (e) => { if (e.pointerId === actual?.id) { actual = null; cambiar(true); } };
  canvas.addEventListener('pointerup', soltar);
  canvas.addEventListener('pointercancel', soltar);

  let ancho = 0, alto = 0;
  new ResizeObserver(() => {
    const escala = Math.min(devicePixelRatio, 2), w = canvas.clientWidth, h = canvas.clientHeight;
    // Al girar el celular, el dibujo se achica o agranda con la hoja.
    const k = ancho ? Math.min(w / ancho, h / alto) : 1;
    for (const t of trazos) {
      t[0].forEach((x, i) => { t[0][i] = (x - ancho / 2) * k + w / 2; });
      t[1].forEach((y, i) => { t[1][i] = (y - alto / 2) * k + h / 2; });
    }
    ancho = w; alto = h;
    canvas.width = w * escala; canvas.height = h * escala;
    ctx.setTransform(escala, 0, 0, escala, 0, 0);
    lapiz();
    repintar();
  }).observe(canvas);

  return {
    vacia: () => !trazos.length,
    borrar() { limpiar(); deEjemplo = false; cambiar(true); },
    deshacer() { turno++; trazos.pop(); repintar(); cambiar(true); },
    // Dibuja solo, a mano alzada, un garabato de otra persona.
    async mostrar(ejemplo) {
      limpiar();
      deEjemplo = true;
      const mio = turno, w = canvas.clientWidth, h = canvas.clientHeight;
      const lado = Math.min(w * 0.62, h * 0.42), xs = ejemplo.flatMap((t) => t[0]), ys = ejemplo.flatMap((t) => t[1]);
      const x1 = Math.max(...xs), y1 = Math.max(...ys), k = lado / Math.max(x1, y1), puntos = xs.length;
      for (const [ex, ey] of ejemplo) {
        const t = [[], []];
        trazos.push(t);
        for (let i = 0; i < ex.length; i++) {
          t[0].push(ex[i] * k + (w - x1 * k) / 2);
          t[1].push(ey[i] * k + h * 0.6 - y1 * k / 2);
          pintar(t, Math.max(0, i - 1));
          if (quieto.matches) continue;
          await new Promise((r) => setTimeout(r, 1500 / puntos));
          if (turno !== mio) return; // alguien empezó a dibujar o pidió otro
        }
        cambiar(false);
      }
      cambiar(true);
    },
  };
}

async function traer(ruta, tipo) {
  const r = await fetch(ruta);
  if (!r.ok) throw new Error(`${ruta} respondió ${r.status}`);
  return r[tipo]();
}

try {
  const formasListas = traer('formas.bin.gz', 'blob').then(async (b) => abrirFormas(new Uint8Array(
    await new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())));
  const imagen = Object.assign(new Image(), { src: 'mosaico.webp' });
  const [catalogo, medidas, pesos, formas] = await Promise.all([
    traer('catalogo.json', 'json'), traer('medidas.json', 'json'), traer('red.bin', 'arrayBuffer'), formasListas, imagen.decode(),
  ]);
  const { tipos, tipo, marca, marcas } = catalogo;
  const red = crearRed(pesos), mapa = crearMapa($('mapa'), $('pausa'), catalogo, imagen);
  const pixeles = $('pixeles').getContext('2d'), estante = document.querySelector('.estante');
  let mostrados = '', espera = 0;

  function responder(trazos) {
    espera = 0;
    estante.classList.toggle('con-resultados', trazos.length > 0);
    if (!trazos.length) {
      mostrados = '';
      $('respuesta').textContent = '';
      $('resultados').replaceChildren();
      $('dudas').replaceChildren();
      pixeles.clearRect(0, 0, 32, 32);
      return mapa.ir(null);
    }
    const r = rasterizar(trazos), probs = red(r);
    const orden = tipos.map((_, i) => i).sort((a, b) => probs[b] - probs[a]);
    const elegidos = buscar(probs, forma(r), tipo, formas, 6);

    const datos = pixeles.createImageData(32, 32);
    r.forEach((v, i) => datos.data.set([32, 54, 214, v * 255], i * 4));
    pixeles.putImageData(datos, 0, 0);
    $('dudas').replaceChildren(...orden.slice(0, 3).map((i) => barra(tipos[i], probs[i])));

    const frase = probs[orden[0]] > 0.5 ? ['Parece ', con(tipos[orden[0]])]
      : ['No estoy seguro: ¿', `${con(tipos[orden[0]])} o ${con(tipos[orden[1]])}`, '?'];
    if ($('respuesta').textContent !== frase.join('')) {
      $('respuesta').replaceChildren(frase[0], crear('mark', frase[1]), frase[2] ?? '');
    }
    if (elegidos.join() === mostrados) return;
    mostrados = elegidos.join();
    $('resultados').replaceChildren(...elegidos.map((n, i) => {
      const li = crear('li'), img = crear('img'), nombre = tipos[tipo[n]];
      li.style.setProperty('--i', i);
      Object.assign(img, { src: `fotos/${n}.webp`, width: 256, height: 256, alt: '' });
      li.append(img, crear('span', `${nombre[0].toUpperCase()}${nombre.slice(1)}${marcas[marca[n]] ? `, ${marcas[marca[n]]}` : ''}`));
      return li;
    }));
    mapa.ir(elegidos[0]);
  }

  const hoja = crearHoja($('dibujo'), (trazos, terminado) => {
    // Mientras se dibuja busca hasta seis veces por segundo; al soltar, enseguida.
    clearTimeout(terminado ? espera : 0);
    if (terminado) responder(trazos);
    else espera ||= setTimeout(responder, 160, trazos);
  });
  let turno = 0;
  const vueltas = medidas.ejemplos.map((_, i) => (i * 7) % medidas.ejemplos.length); // recorre todos, salteado
  const ejemplo = () => hoja.mostrar(medidas.ejemplos[vueltas[turno++ % vueltas.length]]);
  $('ejemplo').addEventListener('click', ejemplo);
  $('borrar').addEventListener('click', () => { hoja.borrar(); $('ejemplo').focus(); });
  $('deshacer').addEventListener('click', () => { hoja.deshacer(); if (hoja.vacia()) $('ejemplo').focus(); });

  $('peso').textContent = Math.round(pesos.byteLength / 1000);
  $('acierto').textContent = `Con ${medidas.dibujos.toLocaleString('es-AR')} dibujos que la red nunca había visto, el primer producto es del tipo correcto el ${pct(medidas.primero)} de las veces. Eligiendo al azar sería el ${pct(1 / tipos.length)}.`;
  $('tipos').replaceChildren(...medidas.por_tipo.map((m, i) => ({ ...m, i })).sort((a, b) => b.acierto - a.acierto)
    .map(({ i, acierto, confunde }) => barra(tipos[i], acierto, `Cuando falla, suele ver ${con(tipos[confunde])}`)));
  $('notas').hidden = false;
  if (!quieto.matches) setTimeout(() => { if (hoja.vacia() && !turno) ejemplo(); }, 900);
} catch (e) {
  console.error(e);
  $('ejemplo').hidden = $('pausa').hidden = $('consigna').hidden = true;
  $('respuesta').textContent = 'No se pudo cargar el catálogo. Revisá tu conexión y recargá la página.';
}
