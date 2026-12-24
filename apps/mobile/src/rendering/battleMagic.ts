import { PaintStyle, Skia, type SkCanvas, type SkPaint, type SkPathBuilder } from '@shopify/react-native-skia';
import { box, ink, type Gun } from './battleWeapons';
import { rgba, type Rgba } from './effects/battleFx';

/**
 * MAGIE IM KAMPF: Aus Kristall oder Zauberbuch fliegt ein Stern zum Ziel. Beim Aufprall
 * läuft ein Ring über den Boden und kleine Goldsterne fliegen auseinander — so sieht man,
 * dass der Zauber alles ringsum trifft. Reine Optik (den Schaden rechnet der Server),
 * kein Aufblitzen, keine Zahlen.
 */

/** Weltpixel je ms: etwas ruhiger als ein Pfeil. */
export const STAR_SPEED = 0.36;
/** So hoch steigt der Stern unterwegs über die gerade Linie (Weltpixel): über den Hut hinweg, nicht vor dem Gesicht vorbei. */
export const STAR_LIFT = 40;
const RING_MS = 560;
/** Halbe Breite des Rings am Boden (Weltpixel): gut anderthalb Felder, damit viele Magier nicht alles zudecken. */
const RING_R = 54;
const TRAIL = 7;
/** Der Treffpunkt liegt so weit über dem Boden (wie BODY_Y in battleUnits). */
const GROUND = 16;

const BLUE: Rgba = rgba('#3F86F2');
const SKY: Rgba = rgba('#9CD0FF');
const CORE: Rgba = rgba('#F1F8FF');
const NAVY: Rgba = rgba('#173A78');
const GOLD: Rgba = rgba('#FFD76A');

/** Vierzackigen Stern an den Pfad anhängen; `turn` in Bogenmaß. */
function addStar(path: SkPathBuilder, x: number, y: number, r: number, turn: number): void {
  'worklet';
  for (let i = 0; i < 8; i++) {
    const q = i % 2 === 0 ? r : r * 0.34;
    const a = turn + (i * Math.PI) / 4;
    if (i === 0) path.moveTo(x + Math.cos(a) * q, y + Math.sin(a) * q);
    else path.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q);
  }
  path.close();
}

function drawStarAt(canvas: SkCanvas, paint: SkPaint, x: number, y: number, r: number, turn: number, c: Rgba, a: number): void {
  'worklet';
  const path = Skia.PathBuilder.Make();
  addStar(path, x, y, r, turn);
  canvas.drawPath(path.build(), ink(paint, c, a));
}

/** Fliegender Zauberstern und sein Aufprall (Weltkoordinaten). */
export function drawMagic(canvas: SkCanvas, paint: SkPaint, g: Gun, t: number): void {
  'worklet';
  const dt = t - g.t0;
  const hit = dt - g.fly;
  if (dt < 0 || hit >= RING_MS) return;
  const [x0, y0] = g.from;
  const [x1, y1] = g.to;
  const [cx, cy] = g.bend ?? [0, 0];

  // --- Flug: Schweif aus Licht, davor der drehende Stern; am Ziel läuft der Schweif noch hinein ---
  if (hit < TRAIL * 20) {
    for (let i = TRAIL; i >= 0; i--) {
      const p = (dt - i * 20) / g.fly;
      if (p < 0 || p > 1) continue;
      const arc = 2 * p * (1 - p);
      const x = x0 + (x1 - x0) * p + cx * arc;
      const y = y0 + (y1 - y0) * p + cy * arc;
      const s = 1 - i / (TRAIL + 1);
      if (i > 0) {
        canvas.drawCircle(x, y, 5.6 * s, ink(paint, i % 3 === 0 ? GOLD : i % 3 === 1 ? SKY : BLUE, 0.25 + 0.6 * s));
        continue;
      }
      const turn = dt / 110;
      canvas.drawCircle(x, y, 13, ink(paint, BLUE, 0.22));
      canvas.drawCircle(x, y, 8.6, ink(paint, BLUE, 0.5));
      drawStarAt(canvas, paint, x, y, 13.4, turn, NAVY, 0.85);
      drawStarAt(canvas, paint, x, y, 11.6, turn, SKY, 1);
      drawStarAt(canvas, paint, x, y, 6.4, turn, CORE, 1);
    }
  }
  if (hit < 0) return;

  // --- Aufprall: Ring am Boden, der Stern schrumpft, Goldsterne springen im Bogen nach außen ---
  const q = hit / RING_MS;
  const open = 1 - (1 - q) ** 3;
  const floor = y1 + GROUND;
  const r = 10 + (RING_R - 10) * open;
  const fade = (1 - q) ** 0.8;
  canvas.drawOval(box(x1 - r, floor - r / 2, 2 * r, r), ink(paint, BLUE, 0.16 * fade));
  paint.setStyle(PaintStyle.Stroke);
  paint.setStrokeWidth(5 * (1 - q) + 1);
  canvas.drawOval(box(x1 - r, floor - r / 2, 2 * r, r), ink(paint, BLUE, 0.6 * fade));
  paint.setStrokeWidth(2 * (1 - q) + 0.5);
  canvas.drawOval(box(x1 - r, floor - r / 2, 2 * r, r), ink(paint, SKY, 0.95 * fade));
  paint.setStyle(PaintStyle.Fill);
  if (q < 0.4) drawStarAt(canvas, paint, x1, y1, 15 * (1 - q / 0.4), hit / 160, SKY, 1);
  const edge = Skia.PathBuilder.Make();
  const fill = Skia.PathBuilder.Make();
  for (let i = 0; i < 7; i++) {
    const a = i * 0.9 + (g.t0 % 7);
    const far = (RING_R * 0.86 - ((i * 5) % 13)) * open;
    const size = (i % 3 === 0 ? 5.4 : 4) * (1 - q ** 3);
    const x = x1 + Math.cos(a) * far;
    const y = floor + Math.sin(a) * far * 0.5 - Math.sin(Math.PI * Math.min(1, q * 1.15)) * (15 + ((i * 5) % 9)) - 5 * (1 - q);
    addStar(edge, x, y, size * 1.34, a + q * 2.4);
    addStar(fill, x, y, size, a + q * 2.4);
  }
  canvas.drawPath(edge.build(), ink(paint, NAVY, 0.75));
  canvas.drawPath(fill.build(), ink(paint, GOLD, 1));
}
