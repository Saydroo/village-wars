import { PaintStyle, type SkCanvas, type SkPaint } from '@shopify/react-native-skia';
import { box, ink, type Gun } from './battleWeapons';
import { rgba, type Rgba } from './effects/battleFx';

/**
 * HEILUNG IM KAMPF: Von Stab oder Trank fliegt ein goldenes Licht zum Verletzten, dort
 * weitet sich ein Ring am Boden und kleine Plus-Zeichen steigen auf. Reine Optik (die
 * Lebenspunkte rechnet der Server), kein Aufblitzen, keine Zahlen.
 * Das Licht fliegt über allem, Ring und Plus-Zeichen gehören zum Verletzten: Steht er
 * hinter einem Gebäude, verdeckt es auch sie.
 */

/** Weltpixel je ms: ruhiger als ein Pfeil, damit man dem Licht folgen kann. */
export const HEAL_SPEED = 0.34;
/** So hoch steigt das Licht unterwegs über die gerade Linie (Weltpixel). */
export const HEAL_LIFT = 34;
/** So lange ist die Heilung am Ziel zu sehen. */
const GLOW_MS = 820;
const TRAIL = 6;

const GOLD: Rgba = rgba('#F2B93C');
const LIGHT: Rgba = rgba('#FFE08A');
const CORE: Rgba = rgba('#FFF7DC');
const EDGE: Rgba = rgba('#8A5A12');
const BLUE: Rgba = rgba('#6FA8F0');

/** Plus-Zeichen mit dunklem Rand; `r` = halbe Länge. */
function plus(canvas: SkCanvas, paint: SkPaint, x: number, y: number, r: number, a: number): void {
  'worklet';
  const b = r * 0.36;
  for (let pass = 0; pass < 2; pass++) {
    const e = pass === 0 ? r * 0.24 : 0;
    ink(paint, pass === 0 ? EDGE : LIGHT, a);
    canvas.drawRect(box(x - r - e, y - b - e, 2 * (r + e), 2 * (b + e)), paint);
    canvas.drawRect(box(x - b - e, y - r - e, 2 * (b + e), 2 * (r + e)), paint);
  }
}

/** Fliegendes Licht der letzten Heilung `g` (Weltkoordinaten). */
export function drawHeal(canvas: SkCanvas, paint: SkPaint, g: Gun, t: number): void {
  'worklet';
  const dt = t - g.t0;
  const there = dt - g.fly;
  if (dt < 0 || there >= TRAIL * 22) return;
  const [x0, y0] = g.from;
  const [x1, y1] = g.to;
  // Kugel mit Schweif; am Ziel läuft der Schweif noch hinein.
  const [cx, cy] = g.bend ?? [0, 0];
  for (let i = TRAIL; i >= 0; i--) {
    const p = (dt - i * 22) / g.fly;
    if (p < 0 || p > 1) continue;
    const arc = 2 * p * (1 - p);
    const x = x0 + (x1 - x0) * p + cx * arc;
    const y = y0 + (y1 - y0) * p + cy * arc;
    const s = 1 - i / (TRAIL + 1);
    if (i === 0) {
      canvas.drawCircle(x, y, 10.5, ink(paint, GOLD, 0.24));
      canvas.drawCircle(x, y, 7, ink(paint, GOLD, 0.6));
    }
    canvas.drawCircle(x, y, 5.4 * s, ink(paint, i % 2 ? BLUE : LIGHT, 0.35 + 0.6 * s));
    if (i === 0) canvas.drawCircle(x, y, 3, ink(paint, CORE, 1));
  }
}

/** Schein am Geheilten (Ursprung = sein Fuß): hinter der Figur der Ring, vor ihr die Plus-Zeichen. */
export function drawGlow(canvas: SkCanvas, paint: SkPaint, healed: number, t: number, front: boolean): void {
  'worklet';
  const q = (t - healed) / GLOW_MS;
  if (q < 0 || q > 1) return;
  if (!front) {
    const r = 9 + 15 * (1 - (1 - q) ** 3);
    const fade = 1 - q * q;
    canvas.drawOval(box(-r, -r * 0.45, 2 * r, r * 0.9), ink(paint, GOLD, 0.24 * fade));
    paint.setStyle(PaintStyle.Stroke);
    paint.setStrokeWidth(2.4 * (1 - q) + 0.5);
    canvas.drawOval(box(-r, -r * 0.45, 2 * r, r * 0.9), ink(paint, LIGHT, 0.95 * fade));
    paint.setStyle(PaintStyle.Fill);
    return;
  }
  // Plus-Zeichen und Funken steigen versetzt um die Figur auf und werden dabei kleiner.
  for (let i = 0; i < 8; i++) {
    const f = Math.min(1, Math.max(0, (q - i * 0.045) / 0.68));
    if (f <= 0 || f >= 1) continue;
    const an = i * 0.8 + (healed % 7) + f * 1.6;
    const x = Math.cos(an) * (15 - 3 * f);
    const y = Math.sin(an) * 5 - f * (42 + ((i * 7) % 11));
    const s = Math.min(1, f * 6) * (1 - f ** 3);
    if (i % 3 === 0) plus(canvas, paint, x, y, 4.4 * s, 1);
    else canvas.drawCircle(x, y, 1.9 * s, ink(paint, i % 3 === 1 ? LIGHT : BLUE, 1));
  }
}
