import { calcar, dibujito, palitos } from './garabato.js';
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

function barra(nombre, valor) {
  const li = crear('li', '', 'barra'), i = crear('i');
  i.style.scale = `${valor} 1`;
  li.append(crear('span', nombre), i, crear('span', pct(valor)));
  return li;
}

// Hoja: guarda los trazos y avisa cuando cambian.
function crearHoja(canvas, alCambiar) {
  // Sin aceleración gráfica: encenderla en el primer trazo traba la página, y para unas líneas no hace falta.
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  let trazos = [], pendientes = [], actual = null, turno = 0; // pendientes: lo que falta dibujar del ejemplo

  function lapiz() {
    Object.assign(ctx, { strokeStyle: '#2036D6', lineWidth: 5, lineCap: 'round', lineJoin: 'round' });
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
    // Al girar el celular, el dibujo sigue al lado corto de la hoja: así, al volver, recupera su tamaño.
    const k = ancho ? Math.min(w, h) / Math.min(ancho, alto) : 1;
    for (const t of [...trazos, ...pendientes]) {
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
    deshacer() { turno++; actual = null; trazos.pop(); repintar(); cambiar(true); },
    // Dibuja solo, a mano alzada, un garabato de otra persona.
    async mostrar(ejemplo) {
      limpiar();
      deEjemplo = true;
      const mio = turno, w = canvas.clientWidth, h = canvas.clientHeight;
      const lado = Math.min(w * 0.62, h * 0.42), xs = ejemplo.flatMap((t) => t[0]), ys = ejemplo.flatMap((t) => t[1]);
      const x1 = Math.max(...xs), y1 = Math.max(...ys), k = lado / Math.max(x1, y1), puntos = xs.length;
      pendientes = ejemplo.map(([ex, ey]) => [ex.map((x) => x * k + (w - x1 * k) / 2), ey.map((y) => y * k + h * 0.56 - y1 * k / 2)]);
      for (const [px, py] of pendientes) {
        const t = [[], []];
        trazos.push(t);
        for (let i = 0; i < px.length; i++) {
          t[0].push(px[i]); t[1].push(py[i]);
          pintar(t, Math.max(0, i - 1));
          if (quieto.matches) continue;
          cambiar(false);
          await new Promise((r) => setTimeout(r, 1500 / puntos));
          if (turno !== mio) return; // alguien empezó a dibujar o pidió otro
        }
      }
      cambiar(true);
    },
  };
}

// index.html precarga estos mismos archivos.
async function traer(ruta, tipo) {
  const r = await fetch(ruta, { priority: 'low' }); // primero la página, después los datos
  if (!r.ok) throw new Error(`${ruta} respondió ${r.status}`);
  return r[tipo]();
}
// Con arrayBuffer y no blob: en Chrome, leer como blob algo precargado falla de vez en cuando.
const abrir = async (bytes) => new Response(new Response(await bytes).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();

// La hoja anda desde el primer momento; lo que se dibuje antes de tiempo se busca apenas llegan los datos.
const buscador = new Worker('buscador.js', { type: 'module' });
const buscadorListo = new Promise((si, no) => { buscador.onmessage = si; buscador.onerror = no; });
const estante = document.querySelector('.estante'), pixeles = $('pixeles').getContext('2d');
const calco = dibujito('0 0 1 1', '', 'calco');
calco.setAttribute('preserveAspectRatio', 'xMinYMid meet'); // a la izquierda, como la foto
calco.prepend(calco.firstChild.cloneNode()); // el de abajo es un borde blanco, para que se lea sobre fotos oscuras
let listo = false, trazos = [], espera = 0, mostrados = [], mapa;

function pedir() {
  espera = 0;
  if (!listo) return;
  if (trazos.length) return buscador.postMessage({ trazos });
  mostrados = [];
  estante.classList.remove('con-resultados');
  $('respuesta').textContent = '';
  $('resultados').replaceChildren();
  $('dudas').replaceChildren();
  pixeles.clearRect(0, 0, 32, 32);
  mapa?.ir(null);
}

const hoja = crearHoja($('dibujo'), (nuevos, terminado) => {
  trazos = nuevos;
  // Mientras se dibuja busca hasta seis veces por segundo; al soltar, enseguida.
  if (terminado) { clearTimeout(espera); pedir(); } else espera ||= setTimeout(pedir, 160);
});
$('borrar').addEventListener('click', () => { hoja.borrar(); $('ejemplo').focus(); });
$('deshacer').addEventListener('click', () => { hoja.deshacer(); if (hoja.vacia()) $('ejemplo').focus(); });

try {
  const red = traer('red.bin.gz', 'arrayBuffer');
  const [catalogo, medidas, pesos, formas] = await Promise.all([
    traer('catalogo.json', 'json'), traer('medidas.json', 'json'), abrir(red), abrir(traer('formas.bin.gz', 'arrayBuffer')), buscadorListo,
  ]);
  const { tipos, tipo, marca, marcas } = catalogo;

  buscador.onmessage = ({ data: { r, probs, elegidos, espejo } }) => {
    if (!trazos.length) return; // se borró mientras buscaba
    estante.classList.add('con-resultados');
    const datos = pixeles.createImageData(32, 32);
    r.forEach((v, i) => datos.data.set([32, 54, 214, v * 255], i * 4));
    pixeles.putImageData(datos, 0, 0);
    const orden = tipos.map((_, i) => i).sort((a, b) => probs[b] - probs[a]);
    $('dudas').replaceChildren(...orden.slice(0, 3).map((i) => barra(tipos[i], probs[i])));

    const frase = probs[orden[0]] > 0.5 ? ['Parece ', con(tipos[orden[0]])]
      : ['No estoy seguro: ¿', `${con(tipos[orden[0]])} o ${con(tipos[orden[1]])}`, '?'];
    if ($('respuesta').textContent !== frase.join('')) {
      $('respuesta').replaceChildren(frase[0], crear('mark', frase[1]), frase[2] ?? '');
    }
    for (const p of calco.children) p.setAttribute('d', calcar(trazos, espejo));
    if (elegidos.join() === mostrados.join()) return;
    mostrados = elegidos;
    $('resultados').replaceChildren(...elegidos.map((n, i) => {
      const li = crear('li'), foto = crear('div', '', 'foto'), img = crear('img'), nombre = tipos[tipo[n]];
      li.style.setProperty('--i', i);
      Object.assign(img, { src: `fotos/${n}.webp`, width: 256, height: 256, alt: '' });
      foto.append(img);
      if (!i) foto.append(calco);
      li.append(foto, crear('span', `${nombre[0].toUpperCase()}${nombre.slice(1)}${marcas[marca[n]] ? `, ${marcas[marca[n]]}` : ''}`));
      return li;
    }));
    mapa?.ir(elegidos[0]);
  };
  buscador.postMessage({ pesos, formas, tipo });
  listo = true;
  pedir();

  // El fondo es un adorno: si tarda o falla, la búsqueda anda igual.
  const imagen = Object.assign(new Image(), { src: 'mosaico.avif' });
  imagen.decode().then(() => {
    mapa = crearMapa($('mapa'), $('pausa'), catalogo, imagen);
    $('pausa').hidden = false;
    if (mostrados.length) mapa.ir(mostrados[0]);
  }, console.error);

  let turno = 0;
  const vueltas = medidas.ejemplos.map((_, i) => (i * 7) % medidas.ejemplos.length); // recorre todos, salteado
  const ejemplo = () => hoja.mostrar(medidas.ejemplos[vueltas[turno++ % vueltas.length]]);
  $('ejemplo').addEventListener('click', ejemplo);
  $('ejemplo').hidden = false;

  $('peso').textContent = Math.round((await red).byteLength / 1000);
  $('acierto').textContent = `Con ${medidas.dibujos.toLocaleString('es-AR')} dibujos que la red nunca había visto y que el juego de Google sí había reconocido, el primer producto es del tipo correcto el ${pct(medidas.primero)} de las veces. Eligiendo al azar sería el ${pct(1 / tipos.length)}.`;
  $('parte').textContent = pct(medidas.no_reconocidos.parte);
  $('dificiles').textContent = pct(medidas.no_reconocidos.primero);
  $('tipos').replaceChildren(...medidas.por_tipo.map((m, i) => ({ ...m, i })).sort((a, b) => b.acierto - a.acierto)
    .map(({ i, acierto, confunde }) => {
      const li = crear('li'), boton = crear('button'), fallas = 100 - Math.round(acierto * 100);
      boton.type = 'button';
      boton.setAttribute('aria-label', `Dibujar arriba: ${tipos[i]}`);
      boton.append(dibujito('0 0 1 1', calcar(medidas.ejemplos[i]), 'garabato'), crear('span', tipos[i]));
      boton.addEventListener('click', () => {
        turno++;
        document.querySelector('.mesa').scrollIntoView({ behavior: quieto.matches ? 'auto' : 'smooth' });
        hoja.mostrar(medidas.ejemplos[i]);
      });
      li.append(boton, dibujito('0 0 82 23', palitos(fallas), 'palitos'), crear('p', `Falla ${fallas} de cada 100: suele ver ${con(tipos[confunde])}.`));
      return li;
    }));
  $('notas').hidden = false;
  if (!quieto.matches) setTimeout(() => { if (hoja.vacia() && !turno) ejemplo(); }, 300);
} catch (e) {
  console.error(e);
  $('consigna').hidden = true;
  $('respuesta').textContent = 'No se pudo cargar el catálogo. Revisá tu conexión y recargá la página.';
}
