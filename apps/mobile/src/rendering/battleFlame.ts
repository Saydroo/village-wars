import { PaintStyle, Skia, type SkCanvas, type SkPaint, type SkPathBuilder } from '@shopify/react-native-skia';
import { box, ink, type Gun } from './battleWeapons';
import { rgba, type Rgba } from './effects/battleFx';

/**
 * HEILIGES FEUER IM KAMPF: Vom Flammenschwert des Erzengels löst sich eine Sichel aus Feuer
 * und fliegt zum Ziel. Dort läuft ein Kranz aus Flammen über den Boden — so sieht man, dass
 * der Hieb alles ringsum trifft. Reine Optik (den Schaden rechnet der Server), kein
 * Aufblitzen, keine Zahlen.
 */

/** Weltpixel je ms: schneller als ein Zauberstern, langsamer als ein Pfeil. */
export const FLAME_SPEED = 0.42;
const RING_MS = 680;
/** Halbe Breite des Flammenkranzes am Boden (Weltpixel). */
const RING_R = 50;
const TONGUES = 11;
/** Der Treffpunkt liegt so weit über dem Boden (wie BODY_Y in battleUnits). */
const GROUND = 16;

const EMBER: Rgba = rgba('#B8400C');
const ORANGE: Rgba = rgba('#F58A1E');
const YELLOW: Rgba = rgba('#FFC53A');
const CORE: Rgba = rgba('#FFF3C4');

/**
 * Sichel an den Pfad anhängen: Mitte (x, y), Flugrichtung (ux, uy), halbe Länge `h`, Dicke `d`.
 * Vorn eine glatte Schneide, hinten drei Flammenzungen, die mit `t` züngeln.
 */
function addCrescent(path: SkPathBuilder, x: number, y: number, ux: number, uy: number, h: number, d: number, tail: number, t: number): void {
  'worklet';
  // p(vor, quer): Punkt in Flugrichtung und quer dazu; quer wird im Blick von schräg oben gestaucht.
  const px = (f: number, q: number) => x + ux * f - uy * q;
  const py = (f: number, q: number) => y + uy * f + ux * q * 0.8;
  const steps = 10;
  path.moveTo(px(-h * 0.55, -h), py(-h * 0.55, -h));
  for (let i = 1; i <= steps; i++) {
    const a = -1 + (2 * i) / steps;
    path.lineTo(px(h * 0.45 - h * a * a, h * a), py(h * 0.45 - h * a * a, h * a));
  }
  for (let i = steps * 2 - 1; i > 0; i--) {
    const a = -1 + i / steps;
    const edge = 1 - a * a;
    const lick = i % 2 === 0 ? 0 : tail * edge * (0.75 + 0.25 * Math.sin(t / 45 + i * 1.7));
    const f = h * 0.45 - h * a * a - d * edge - lick;
    path.lineTo(px(f, h * a), py(f, h * a));
  }
  path.close();
}

/** Flammenzunge am Boden: Fußpunkt (x, y), Höhe `h`, Breite `b`, Neigung `lean`. */
function addTongue(path: SkPathBuilder, x: number, y: number, h: number, b: number, lean: number): void {
  'worklet';
  // Bauchiger Fuß, der in eine zur Seite gebogene Spitze ausläuft.
  path.moveTo(x, y + b * 0.5);
  path.quadTo(x - b * 1.25, y + b * 0.35, x - b * 0.95, y - h * 0.26);
  path.quadTo(x - b * 0.72 + lean * 0.2, y - h * 0.6, x + lean, y - h);
  path.quadTo(x + b * 0.25 + lean * 0.5, y - h * 0.62, x + b * 0.78, y - h * 0.36);
  path.quadTo(x + b * 1.35, y + b * 0.25, x, y + b * 0.5);
  path.close();
}

function fill(canvas: SkCanvas, paint: SkPaint, c: Rgba, a: number, draw: (p: SkPathBuilder) => void): void {
  'worklet';
  const path = Skia.PathBuilder.Make();
  draw(path);
  canvas.drawPath(path.build(), ink(paint, c, a));
}

/** Fliegende Flammensichel und ihr Einschlag (Weltkoordinaten). */
export function drawFlame(canvas: SkCanvas, paint: SkPaint, g: Gun, t: number): void {
  'worklet';
  const dt = t - g.t0;
  const hit = dt - g.fly;
  if (dt < 0 || hit >= RING_MS) return;
  const [x0, y0] = g.from;
  const [x1, y1] = g.to;

  if (hit < 0) {
    const dx = x1 - x0;
    const dy = y1 - y0;
    const far = Math.max(1, Math.hypot(dx, dy));
    const ux = dx / far;
    const uy = dy / far;
    const p = dt / g.fly;
    const x = x0 + dx * p;
    const y = y0 + dy * p;
    // Die Sichel öffnet sich beim Abflug und wächst bis zum Ziel noch etwas.
    const h = (13 + 6 * p) * Math.min(1, 0.45 + dt / 110);
    // Glut bleibt zurück und verlischt.
    for (let i = 1; i <= 6; i++) {
      const q = p - (i * 26) / g.fly;
      if (q <= 0) break;
      const side = Math.sin(i * 2.4 + g.t0) * h * 0.6;
      canvas.drawCircle(x0 + dx * q - uy * side, y0 + dy * q + ux * side * 0.8 - i * 0.8, 3.3 * (1 - i / 7), ink(paint, i % 2 ? ORANGE : YELLOW, 0.9 - i * 0.11));
    }
    fill(canvas, paint, EMBER, 0.95, (k) => addCrescent(k, x, y, ux, uy, h * 1.14, h * 0.5, h * 1.15, t));
    fill(canvas, paint, ORANGE, 1, (k) => addCrescent(k, x, y, ux, uy, h, h * 0.42, h * 0.95, t));
    fill(canvas, paint, YELLOW, 1, (k) => addCrescent(k, x + ux * h * 0.02, y + uy * h * 0.02, ux, uy, h * 0.8, h * 0.26, h * 0.5, t + 90));
    fill(canvas, paint, CORE, 1, (k) => addCrescent(k, x + ux * h * 0.06, y + uy * h * 0.06, ux, uy, h * 0.58, h * 0.13, h * 0.16, t));
    return;
  }

  // --- Einschlag: Glutkreis am Boden, darauf ein Kranz aus Flammen, der nach außen läuft und niederbrennt ---
  const q = hit / RING_MS;
  const open = 1 - (1 - q) ** 3;
  const floor = y1 + GROUND;
  const r = 10 + (RING_R - 10) * open;
  const fade = (1 - q) ** 0.8;
  canvas.drawOval(box(x1 - r, floor - r / 2, 2 * r, r), ink(paint, ORANGE, 0.2 * fade));
  paint.setStyle(PaintStyle.Stroke);
  paint.setStrokeWidth(4.5 * (1 - q) + 1);
  canvas.drawOval(box(x1 - r, floor - r / 2, 2 * r, r), ink(paint, ORANGE, 0.75 * fade));
  paint.setStyle(PaintStyle.Fill);
  // Hinten stehende Flammen zuerst, dann die vorderen darüber; je Farbe ein Pfad.
  const tall = Math.min(1, q * 7) * (1 - q) ** 0.9;
  for (let front = 0; front < 2; front++) {
    for (let layer = 0; layer < 3; layer++) {
      const k = 1 - layer * 0.3;
      fill(canvas, paint, layer === 0 ? EMBER : layer === 1 ? ORANGE : YELLOW, 1, (path) => {
        for (let i = 0; i < TONGUES; i++) {
          const a = (i / TONGUES) * 2 * Math.PI + (g.t0 % 7);
          const s = Math.sin(a);
          if (s >= 0 !== (front === 1)) continue;
          const lick = 0.78 + 0.22 * Math.sin(t / 48 + i * 2.3);
          addTongue(path, x1 + Math.cos(a) * r * 0.92, floor + s * r * 0.46, (15 + ((i * 7) % 8)) * tall * lick * k, 4.6 * Math.min(1, tall * 1.6) * k, Math.cos(a) * 3.4 + Math.sin(t / 70 + i) * 1.6);
        }
      });
    }
  }
  // Funken steigen auf.
  for (let i = 0; i < 6; i++) {
    const a = i * 1.05 + (g.t0 % 5);
    const up = Math.min(1, q * 1.25);
    canvas.drawCircle(x1 + Math.cos(a) * r * 0.55, floor + Math.sin(a) * r * 0.26 - up * (20 + ((i * 5) % 12)), 2.2 * (1 - q), ink(paint, i % 2 ? YELLOW : ORANGE, fade));
  }
}
