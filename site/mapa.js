// El catálogo entero como fondo: la cámara pasea sola y viaja a lo que se dibuja.
const quieto = matchMedia('(prefers-reduced-motion: reduce)');

export function crearMapa(canvas, boton, { x, y, columnas, mosaico }, hoja) {
  const ctx = canvas.getContext('2d', { alpha: false });
  const camara = { x: 0, y: 0, z: 46 };
  let ancho = 0, alto = 0, destino = null, pausado = quieto.matches, visible = true, cuadro = 0, antes = 0, reloj = 0;

  function dibujar() {
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, ancho, alto);
    ctx.globalCompositeOperation = 'multiply'; // el fondo blanco de una foto no tapa a la vecina
    const { z } = camara, lado = z * 0.96, dx = ancho / 2 - camara.x * z - lado / 2, dy = alto / 2 - camara.y * z - lado / 2;
    for (let i = 0; i < x.length; i++) {
      const px = x[i] * z + dx, py = y[i] * z + dy;
      if (px < -lado || py < -lado || px > ancho || py > alto) continue;
      ctx.drawImage(hoja, i % columnas * mosaico, (i / columnas | 0) * mosaico, mosaico, mosaico, px, py, lado, lado);
    }
    ctx.globalCompositeOperation = 'source-over';
  }

  function paso(t) {
    cuadro = requestAnimationFrame(paso);
    // El paseo va a 30 cuadros por segundo: a esa velocidad no se nota y gasta la mitad.
    if (!destino && t - antes < 30) return;
    const dt = Math.min((t - antes) / 1000, 0.1);
    antes = t;
    reloj += dt;
    const meta = destino ?? { x: Math.cos(reloj * 0.07) * 14, y: Math.sin(reloj * 0.11) * 11, z: 46 };
    const k = 1 - Math.exp(-dt * (destino ? 4 : 1.2));
    for (const c of ['x', 'y', 'z']) camara[c] += (meta[c] - camara[c]) * k;
    dibujar();
    // Cuando llegó no hay nada que mover: se apaga hasta el próximo pedido.
    if (destino && Math.hypot(meta.x - camara.x, meta.y - camara.y) < 0.02) parar();
  }
  function parar() { cancelAnimationFrame(cuadro); cuadro = 0; }
  function andar() {
    if (cuadro || pausado || !visible) return;
    antes = performance.now();
    cuadro = requestAnimationFrame(paso);
  }

  function estado() {
    boton.textContent = pausado ? 'Mover el fondo' : 'Pausar el fondo';
    if (pausado) parar(); else andar();
  }
  boton.addEventListener('click', () => { pausado = !pausado; estado(); });
  quieto.addEventListener('change', () => { pausado = quieto.matches; estado(); });
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) andar(); else parar(); }).observe(canvas);
  new ResizeObserver(() => {
    const escala = Math.min(devicePixelRatio, 2);
    ancho = canvas.clientWidth; alto = canvas.clientHeight;
    canvas.width = ancho * escala; canvas.height = alto * escala;
    ctx.setTransform(escala, 0, 0, escala, 0, 0);
    dibujar();
  }).observe(canvas);
  estado();

  return {
    ir(i) {
      destino = i === null ? null : { x: x[i], y: y[i], z: 78 };
      if (pausado && destino) { Object.assign(camara, destino); dibujar(); }
      andar();
    },
  };
}
