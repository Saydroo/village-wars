import type { SkCanvas, SkPaint } from '@shopify/react-native-skia';
import { box, ink } from './battleWeapons';
import { rgba, type Rgba } from './effects/battleFx';

/**
 * LEBENSBALKEN IM KAMPF (Gebäude, Mauern, Einheiten; auch im Dungeon). Sie sind die einzige
 * Schadensanzeige: Ein Balken erscheint beim Treffer (und bei Heilung), wandert weich mit und
 * verschwindet wieder, sobald sich eine Weile nichts mehr ändert. Kein Aufblitzen, keine Zahlen (Entscheidung 2026-12-23).
 */
export interface HpBar { to: number; shown: number; hit: number; t: number }

/** So lange bleibt der Balken nach der letzten Änderung stehen, dann blendet er aus. */
const HOLD_MS = 2000;
const FADE_MS = 400;
export const BAR_MS = HOLD_MS + FADE_MS;
/** Trägheit beim Sinken und Steigen. */
const EASE_MS = 110;
const EDGE = rgba('#101a33');
const TRACK = rgba('#33405f');

/** Balken waagerecht um x zentriert, Oberkante y. `bars` ist das Gedächtnis je Kennung (UI-Thread). */
export function drawHpBar(
  canvas: SkCanvas, paint: SkPaint, bars: Record<string, HpBar>, id: string, ratio: number, x: number, y: number, w: number, h: number, color: Rgba, t: number,
): void {
  'worklet';
  const b = (bars[id] ??= { to: 1, shown: 1, hit: -1e6, t });
  if (ratio !== b.to) b.hit = t;
  b.to = ratio;
  b.shown += (ratio - b.shown) * (1 - Math.exp((b.t - t) / EASE_MS));
  b.t = t;
  const a = Math.min(1, (BAR_MS - (t - b.hit)) / FADE_MS);
  if (a <= 0) return;
  const rim = h * 0.28;
  const r = h / 2;
  canvas.drawRRect({ rect: box(x - w / 2 - rim, y - rim, w + 2 * rim, h + 2 * rim), rx: r + rim, ry: r + rim }, ink(paint, EDGE, a));
  canvas.drawRRect({ rect: box(x - w / 2, y, w, h), rx: r, ry: r }, ink(paint, TRACK, a));
  // Nie schmaler als hoch, sonst wird aus dem Rest ein Strich.
  if (b.shown > 0) canvas.drawRRect({ rect: box(x - w / 2, y, Math.max(h, w * b.shown), h), rx: r, ry: r }, ink(paint, color, a));
}
