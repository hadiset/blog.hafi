// Wireframe globe for the Contact section: CRT-style parallels and meridians, a pulsing marker
// on Semarang and arcs flowing out to other cities ("open to remote"). Plain canvas 2D, no
// library. Loaded with a dynamic import() by ContactGlobe.astro only when the section is near
// the viewport. It runs at ~30 fps while visible, pauses off-screen or in a hidden tab, and
// draws a single still frame under prefers-reduced-motion.

type Vec3 = [number, number, number];

const RAD = Math.PI / 180;
const HOME: [number, number] = [-6.97, 110.42]; // Semarang
const CITIES: [number, number][] = [
  [1.35, 103.82], // Singapore
  [-33.87, 151.21], // Sydney
  [35.68, 139.69], // Tokyo
  [52.37, 4.9], // Amsterdam
  [37.77, -122.42], // San Francisco
  [25.2, 55.27], // Dubai
];

const vec = (lat: number, lon: number): Vec3 => [
  Math.cos(lat * RAD) * Math.sin(lon * RAD),
  Math.sin(lat * RAD),
  -Math.cos(lat * RAD) * Math.cos(lon * RAD),
];

/** Great-circle arc from a to b, lifted off the surface in the middle. */
function arc(a: Vec3, b: Vec3, n = 40): Vec3[] {
  const w = Math.acos(Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
  const out: Vec3[] = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const s1 = Math.sin((1 - t) * w) / Math.sin(w);
    const s2 = Math.sin(t * w) / Math.sin(w);
    const lift = 1 + 0.11 * w * Math.sin(Math.PI * t);
    out.push([(a[0] * s1 + b[0] * s2) * lift, (a[1] * s1 + b[1] * s2) * lift, (a[2] * s1 + b[2] * s2) * lift]);
  }
  return out;
}

// Parallels and meridians every 20 degrees, as polylines on the unit sphere.
const LINES: Vec3[][] = [];
for (let lat = -60; lat <= 60; lat += 20) {
  const l: Vec3[] = [];
  for (let lon = 0; lon <= 360; lon += 4) l.push(vec(lat, lon));
  LINES.push(l);
}
for (let lon = 0; lon < 360; lon += 20) {
  const l: Vec3[] = [];
  for (let lat = -90; lat <= 90; lat += 4) l.push(vec(lat, lon));
  LINES.push(l);
}
const HOME_V = vec(...HOME);
const ARCS = CITIES.map((c) => arc(HOME_V, vec(...c)));

export function mountGlobe(canvas: HTMLCanvasElement) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const root = document.documentElement;
  let size = 0;
  let last = 0;

  function resize() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    size = canvas.clientWidth;
    canvas.width = canvas.height = Math.round(size * dpr);
    ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function draw(t: number) {
    const c = ctx!;
    const style = getComputedStyle(root);
    const mauve = style.getPropertyValue("--ctp-mauve").trim();
    const dim = style.getPropertyValue("--ctp-surface1").trim();
    const peach = style.getPropertyValue("--ctp-peach").trim();
    const mid = size / 2;
    const r = size * 0.4;

    // Sway around Semarang instead of spinning, so the marker stays in view.
    const yaw = (-HOME[1] + 38 * Math.sin(t * 0.00025)) * RAD;
    const tilt = -0.32;
    const cy = Math.cos(yaw), sy = Math.sin(yaw), ct = Math.cos(tilt), st = Math.sin(tilt);
    const project = ([x, y, z]: Vec3): Vec3 => {
      const x1 = x * cy - z * sy;
      const z1 = x * sy + z * cy;
      return [mid + x1 * r, mid - (y * ct - z1 * st) * r, y * st + z1 * ct];
    };

    c.clearRect(0, 0, size, size);
    c.lineWidth = 1;
    c.strokeStyle = mauve;
    c.globalAlpha = 0.5;
    c.beginPath();
    c.arc(mid, mid, r, 0, Math.PI * 2);
    c.stroke();

    // Back half first (dim, no glow), then the front half with a CRT glow.
    for (const front of [false, true]) {
      c.strokeStyle = front ? mauve : dim;
      c.shadowColor = mauve;
      c.shadowBlur = front ? 6 : 0;
      c.globalAlpha = front ? 0.9 : 0.5;
      c.beginPath();
      for (const line of LINES) {
        let prev: Vec3 | null = null;
        for (const v of line) {
          const p = project(v);
          if (prev && p[2] < 0 === front && prev[2] < 0 === front) {
            c.moveTo(prev[0], prev[1]);
            c.lineTo(p[0], p[1]);
          }
          prev = p;
        }
      }
      c.stroke();
    }
    c.globalAlpha = 1;

    // Arcs grow out of Semarang one after another; hidden where the globe covers them.
    c.strokeStyle = peach;
    c.shadowColor = peach;
    c.shadowBlur = 5;
    c.lineWidth = 1.4;
    c.beginPath();
    ARCS.forEach((points, k) => {
      const phase = (t * 0.00035 + k / ARCS.length) % 1;
      const head = Math.floor(Math.min(1, phase * 1.6) * (points.length - 1));
      const tail = Math.floor(Math.max(0, phase * 1.6 - 0.6) * (points.length - 1));
      for (let i = tail; i < head; i++) {
        const a = project(points[i]);
        if (a[2] > 0 && Math.hypot(a[0] - mid, a[1] - mid) < r) continue;
        const b = project(points[i + 1]);
        c.moveTo(a[0], a[1]);
        c.lineTo(b[0], b[1]);
      }
    });
    c.stroke();

    // Semarang marker with a pulse ring.
    const h = project(HOME_V);
    if (h[2] < 0) {
      const pulse = still ? 0.35 : (t * 0.0008) % 1;
      c.shadowBlur = 0;
      c.lineWidth = 1.2;
      c.globalAlpha = 1 - pulse;
      c.beginPath();
      c.arc(h[0], h[1], 4 + pulse * 14, 0, Math.PI * 2);
      c.stroke();
      c.globalAlpha = 1;
      c.fillStyle = peach;
      c.shadowBlur = 8;
      c.beginPath();
      c.arc(h[0], h[1], 3.5, 0, Math.PI * 2);
      c.fill();
    }
    c.shadowBlur = 0;
  }

  resize();
  // Redraw when the theme toggle flips data-theme, or the canvas changes size.
  new MutationObserver(() => draw(last)).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
  new ResizeObserver(() => {
    resize();
    draw(last);
  }).observe(canvas);

  if (still) {
    last = 4000;
    draw(last);
    return;
  }

  let visible = true;
  let raf = 0;
  const loop = (t: number) => {
    raf = requestAnimationFrame(loop);
    if (t - last < 33) return; // ~30 fps is plenty for a slow sway
    last = t;
    draw(t);
  };
  const sync = () => {
    cancelAnimationFrame(raf);
    if (visible && !document.hidden) raf = requestAnimationFrame(loop);
  };
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    sync();
  }).observe(canvas);
  document.addEventListener("visibilitychange", sync);
}
