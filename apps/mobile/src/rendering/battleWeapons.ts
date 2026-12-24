import { FilterMode, MipmapMode, PaintStyle, Skia, StrokeCap, StrokeJoin, type SkCanvas, type SkImage, type SkPaint, type SkRect } from '@shopify/react-native-skia';
import { layerSpec, weaponRange, type BuildingEffects, type EffectShot } from './buildingEffects';
import { idleTurn, layerMotion, turnFrame, type LayerSpec, type Vec2 } from './buildingFxMath';
import { rgba, type Rgba } from './effects/battleFx';

/**
 * VERTEIDIGUNG IM KAMPF: Türme und Kanonen drehen sich zum Ziel und schießen.
 *
 * Reine Optik. Der Server meldet je Gebäude nur, auf WEN es feuert (`target_id`), und
 * zieht den Schaden gleichmäßig ab; Schusstakt, Flugbahn und Einschlag entstehen hier
 * auf dem UI-Thread aus der Kampf-Uhr. Koordinaten sind Weltpixel, bei einer Waffe
 * relativ zum Fußpunkt ihres Gebäudes.
 */

type Kind = EffectShot['kind'];

export interface SceneWeapon {
  /** Sammelbilder der drehbaren Teile; leer = feste Waffe (Kristall, Blitzkugel). */
  sheets: { image: SkImage; x: number; y: number; w: number; h: number; load: boolean }[];
  turn: number;
  cols: number;
  /** Bewegung des schwebenden Teils, auf dem die Waffe steht. */
  motion: LayerSpec | null;
  kind: Kind;
  color: Rgba;
  core: Rgba;
  r: number;
  muzzles: Vec2[];
  seed: number;
}

/** Gedächtnis je Waffe auf dem UI-Thread. */
export interface Gun {
  /** Blickrichtung in Umdrehungen (0 = links unten). */
  dir: number;
  t: number;
  /** Letzter Schuss: Zeitpunkt, Flugdauer, Start und (mitgeführtes) Ziel. */
  t0: number;
  fly: number;
  target: string;
  from: Vec2;
  to: Vec2;
  /** Biegt die Bahn seitlich aus, damit ein Pfeil in Blickrichtung abfliegt (0,0 = gerade). */
  bend?: Vec2;
}

/** Schusstakt, Fluggeschwindigkeit (px/ms, 0 = trifft sofort) und Rückstoß (px) je Waffenart. */
const SHOTS: Record<Kind, { every: number; speed: number; recoil: number }> = {
  bolt: { every: 1000, speed: 0.5, recoil: 2 },
  ball: { every: 1500, speed: 0.42, recoil: 5 },
  orb: { every: 1100, speed: 0.36, recoil: 2 },
  lightning: { every: 1250, speed: 0, recoil: 1.5 },
  beam: { every: 1400, speed: 0, recoil: 1.5 },
};
/** So lange stehen Blitz und Strahl, so lange ist ein Einschlag zu sehen (ms). */
const RAY_MS = 320;
const HIT_MS = 280;
const FLASH_MS = 130;
/** Drehtempo in Umdrehungen je Sekunde: mit Ziel schnell, sonst ruhig. */
const TURN_AIM = 1.3;
const TURN_IDLE = 0.4;
/** Treffpunkt über dem Fuß der Einheit. */
const BODY_Y = -22;

const WHITE: Rgba = [1, 1, 1, 1];
const FIRE = rgba('#ffb23e');
const SMOKE = rgba('#d9d2c6');
const SMOKE_LIT = rgba('#f4f0e8');
const SMOKE_EDGE = rgba('#8f877b');
const WOOD = rgba('#8a5a33');
const WOOD_DARK = rgba('#4a2b18');
const STEEL = rgba('#d5dae2');
const FLETCH = rgba('#2a5aa0');
const STONE = rgba('#918c89');
const STONE_DARK = rgba('#6f6a68');
const STONE_LIT = rgba('#b6b1ad');
const STONE_EDGE = rgba('#4a4544');
/** Steinkugel des Katapults: Halbmesser wie die Kugel im Löffel, so lange stehen Staub und Splitter. */
const STONE_R = 9.3;
const RUBBLE_MS = 620;

/** Waffe eines Gebäudes für die Szene aufbereiten; null = schießt nicht. `box` = Bildlage relativ zum Fußpunkt. */
export function sceneWeapon(fx: BuildingEffects | null, f: { ix: number; iy: number; w: number; h: number }, seed: number): SceneWeapon | null {
  if (!fx?.shot) return null;
  const range = weaponRange(fx);
  const layers = range ? fx.layers.slice(...range) : [];
  const first = layers[0];
  const { kind, color, core, r, muzzles } = fx.shot;
  return {
    sheets: layers.map((l) => ({
      image: l.image, x: f.ix + l.box[0] * f.w, y: f.iy + l.box[1] * f.h, w: (l.box[2] - l.box[0]) * f.w, h: (l.box[3] - l.box[1]) * f.h, load: l.load === true,
    })),
    turn: first?.turn ?? 0,
    cols: first?.cols ?? 1,
    motion: first?.move ? layerSpec(first, f) : null,
    kind, r: kind === 'ball' ? r * 1.3 : r, seed, color: rgba(color), core: rgba(core),
    muzzles: muzzles.map((m): Vec2 => [f.ix + m[0] * f.w, f.iy + m[1] * f.h]),
  };
}

/**
 * Rechteck als einfaches Objekt: `Skia.XYWHRect` belegt je Aufruf nativen Speicher, der erst spät wieder frei wird.
 * Steht vor allen Nutzern: Ein Worklet merkt sich seine Helfer in dem Moment, in dem es angelegt wird.
 */
export function box(x: number, y: number, width: number, height: number): SkRect {
  'worklet';
  return { x, y, width, height };
}

/** Versatz der Waffe: schwebender Träger + Rückstoß nach dem Schuss. */
function weaponShift(w: SceneWeapon, g: Gun, t: number, ambient: number | null): Vec2 {
  'worklet';
  const m = w.motion ? layerMotion(w.motion, ambient) : { dx: 0, dy: 0 };
  const p = Math.min(1, Math.max(0, t - g.t0) / 240);
  const kick = w.turn > 0 ? SHOTS[w.kind].recoil * (1 - p) * (1 - p) : 0;
  const a = g.dir * 2 * Math.PI;
  return [m.dx - (Math.sin(a) - Math.cos(a)) * 0.72 * kick, m.dy - (Math.sin(a) + Math.cos(a)) * 0.36 * kick];
}

/** Mündung in Weltkoordinaten. */
function muzzleAt(w: SceneWeapon, g: Gun, x: number, y: number, t: number, ambient: number | null): Vec2 {
  'worklet';
  const m = w.muzzles[w.turn > 0 ? turnFrame(g.dir, w.turn) : 0]!;
  const s = weaponShift(w, g, t, ambient);
  return [x + m[0] + s[0], y + m[1] + s[1]];
}

/**
 * Waffe nachführen und, sobald sie ausgerichtet und geladen ist, schießen.
 * (x, y) = Fußpunkt des Gebäudes, `target` = Fußpunkt der Einheit oder null.
 */
export function stepGun(w: SceneWeapon, g: Gun, x: number, y: number, id: string, target: { x: number; y: number } | null, t: number, ambient: number | null): void {
  'worklet';
  const dt = Math.min(250, Math.max(0, t - g.t)) / 1000;
  g.t = t;
  let off = 0;
  if (w.turn > 0) {
    let want = idleTurn(ambient, w.seed);
    if (target) {
      const u = (target.x - x) / 32;
      const v = (target.y - y) / 16;
      want = Math.atan2(v + u, v - u) / (2 * Math.PI);
    }
    off = want - g.dir;
    off -= Math.round(off);
    const max = (target ? TURN_AIM : TURN_IDLE) * dt;
    const step = Math.max(-max, Math.min(max, off));
    g.dir += step;
    off -= step;
  }
  if (!target) return;
  const to: Vec2 = [target.x, target.y + BODY_Y];
  if (g.target === id) g.to = to; // das Geschoss folgt seinem Ziel
  const { every, speed } = SHOTS[w.kind];
  if (Math.abs(off) > 0.006 || t - g.t0 < every) return;
  g.t0 = t;
  g.target = id;
  g.from = muzzleAt(w, g, x, y, t, ambient);
  g.to = to;
  g.fly = speed > 0 ? Math.min(620, Math.max(120, Math.hypot(to[0] - g.from[0], to[1] - g.from[1]) / speed)) : 0;
}

/** Drehbare Teile in der aktuellen Richtung zeichnen (Ursprung = Fußpunkt des Gebäudes). */
export function drawWeapon(canvas: SkCanvas, w: SceneWeapon, g: Gun, t: number, ambient: number | null): void {
  'worklet';
  if (w.turn === 0) return;
  const k = turnFrame(g.dir, w.turn);
  const s = weaponShift(w, g, t, ambient);
  const rows = Math.ceil(w.turn / w.cols);
  for (const q of w.sheets) {
    if (q.load && t - g.t0 < SHOTS[w.kind].every * 0.55) continue; // lädt nach
    const cw = q.image.width() / w.cols;
    const ch = q.image.height() / rows;
    canvas.drawImageRectOptions(q.image, box((k % w.cols) * cw, Math.floor(k / w.cols) * ch, cw, ch), box(q.x + s[0], q.y + s[1], q.w, q.h), FilterMode.Linear, MipmapMode.None);
  }
}

export function ink(paint: SkPaint, c: Rgba, a: number): SkPaint {
  'worklet';
  paint.setColor(Float32Array.of(c[0], c[1], c[2], c[3] * a));
  return paint;
}

/** Lichtkugel: weicher Schein in Stufen mit hellem Kern (Cel-Look). */
function glow(canvas: SkCanvas, paint: SkPaint, x: number, y: number, r: number, color: Rgba, core: Rgba, a: number): void {
  'worklet';
  canvas.drawCircle(x, y, r * 1.9, ink(paint, color, 0.22 * a));
  canvas.drawCircle(x, y, r * 1.3, ink(paint, color, 0.5 * a));
  canvas.drawCircle(x, y, r * 0.75, ink(paint, core, a));
}

/** Zackenstern (Mündungsfeuer, Einschlag). */
export function burst(canvas: SkCanvas, paint: SkPaint, x: number, y: number, r: number, spikes: number, turn: number, c: Rgba, a: number): void {
  'worklet';
  const path = Skia.PathBuilder.Make();
  for (let i = 0; i < spikes * 2; i++) {
    const q = i % 2 === 0 ? r : r * 0.45;
    const an = turn + (i * Math.PI) / spikes;
    if (i === 0) path.moveTo(x + Math.cos(an) * q, y + Math.sin(an) * q);
    else path.lineTo(x + Math.cos(an) * q, y + Math.sin(an) * q);
  }
  canvas.drawPath(path.close().build(), ink(paint, c, a));
}

/** Rauch- bzw. Staubwolke: Umriss, dann Füllung; sie quillt auf, steigt und löst sich durch Schrumpfen auf. */
function puffs(canvas: SkCanvas, paint: SkPaint, x: number, y: number, r: number, p: number): void {
  'worklet';
  if (p <= 0 || p >= 1) return;
  const open = 1 - (1 - p) ** 3;
  for (let pass = 0; pass < 3; pass++) {
    for (let i = 0; i < 6; i++) {
      const an = i * 1.05 + 0.4;
      const far = r * (i % 2 ? 1.5 : 0.95) * open;
      const size = r * (0.62 + 0.4 * open) * (i % 2 ? 0.78 : 1) * (1 - p ** 3) * (pass === 2 ? 0.62 : 1);
      const lit = pass === 2 ? size * 0.35 : 0;
      canvas.drawCircle(x + Math.cos(an) * far - lit, y + Math.sin(an) * far * 0.6 - r * 1.1 * p - lit, size + (pass === 0 ? 1 : 0), ink(paint, pass === 0 ? SMOKE_EDGE : pass === 1 ? SMOKE : SMOKE_LIT, 1));
    }
  }
}

/**
 * Steinkugel des Katapults: hoher Bogen, sie dreht sich und wirft einen Schatten auf den Boden;
 * beim Einschlag quillt Staub auf und Brocken springen weg. Kein Blitzen. `y` = Fußpunkt des Katapults.
 */
export function drawStone(canvas: SkCanvas, paint: SkPaint, g: Gun, y: number, t: number): void {
  'worklet';
  const dt = t - g.t0;
  const hit = dt - g.fly;
  if (dt < 0 || hit > RUBBLE_MS) return;
  const [x0, y0] = g.from;
  const [x1, y1] = g.to;
  const floor = y1 + 16;
  if (hit < 0) {
    const p = dt / g.fly;
    const arc = 2 * p * (1 - p);
    const [cx, cy] = g.bend ?? [0, 0];
    const lift = 34 + Math.hypot(x1 - x0, y1 - y0) * 0.2;
    const x = x0 + (x1 - x0) * p + cx * arc;
    const r = STONE_R * (1 + 0.24 * arc); // oben ist sie dem Betrachter näher
    const low = STONE_R * (1 - 0.7 * arc);
    canvas.drawOval(box(x - low, y + (floor - y) * p + cy * arc - low * 0.5, low * 2, low), ink(paint, STONE_EDGE, 0.3));
    canvas.save();
    canvas.translate(x, y0 + (y1 - y0) * p + (cy - 2 * lift) * arc);
    canvas.drawCircle(0, 0, r + 1.1, ink(paint, STONE_EDGE, 1));
    canvas.drawCircle(0, 0, r, ink(paint, STONE_DARK, 1));
    canvas.drawCircle(-r * 0.14, -r * 0.16, r * 0.84, ink(paint, STONE, 1));
    canvas.drawCircle(-r * 0.36, -r * 0.42, r * 0.3, ink(paint, STONE_LIT, 1));
    canvas.rotate((x1 < x0 ? -1 : 1) * dt * 0.5, 0, 0); // Kerben zeigen, dass sie sich dreht
    canvas.drawOval(box(r * 0.18, r * 0.2, r * 0.46, r * 0.32), ink(paint, STONE_EDGE, 0.55));
    canvas.drawOval(box(-r * 0.72, r * 0.05, r * 0.32, r * 0.24), ink(paint, STONE_EDGE, 0.55));
    canvas.drawOval(box(r * 0.02, -r * 0.74, r * 0.36, r * 0.24), ink(paint, STONE_EDGE, 0.55));
    canvas.restore();
    return;
  }
  puffs(canvas, paint, x1, floor - 8, STONE_R * 1.5, hit / RUBBLE_MS);
  for (let i = 0; i < 7; i++) {
    // Brocken: fliegen im Bogen weg, hüpfen einmal und werden kleiner
    const f = Math.min(1, hit / (RUBBLE_MS * (0.7 + 0.3 * ((i * 0.37) % 1))));
    const an = i * 0.9 + (g.t0 % 7);
    const far = (16 + ((i * 7) % 11)) * f;
    const hop = f < 0.65 ? Math.sin((f / 0.65) * Math.PI) * (13 + ((i * 5) % 9)) : Math.sin(((f - 0.65) / 0.35) * Math.PI) * 4;
    const size = (i % 3 === 0 ? 3.6 : 2.5) * (1 - f ** 4);
    const bx = x1 + Math.cos(an) * far;
    const by = floor + Math.sin(an) * far * 0.5 - hop - 4;
    canvas.drawCircle(bx, by, size + 0.8, ink(paint, STONE_EDGE, 1));
    canvas.drawCircle(bx, by, size, ink(paint, i % 2 ? STONE : STONE_LIT, 1));
  }
}

/** Gezackter Blitz, der alle 50 ms anders verläuft. */
function zigzag(a: Vec2, b: Vec2, seed: number, amp: number) {
  'worklet';
  const path = Skia.PathBuilder.Make().moveTo(a[0], a[1]);
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
  const n = Math.max(4, Math.round(len / 16));
  for (let i = 1; i < n; i++) {
    const f = i / n;
    const off = (Math.abs(Math.sin(seed * 12.9 + i * 78.2) * 43758.5) % 1) * 2 - 1;
    const q = off * amp * Math.sin(Math.PI * f) ** 0.5;
    path.lineTo(a[0] + (b[0] - a[0]) * f - ((b[1] - a[1]) / len) * q, a[1] + (b[1] - a[1]) * f + ((b[0] - a[0]) / len) * q);
  }
  return path.lineTo(b[0], b[1]).build();
}

/** Mündungsfeuer, Geschoss und Einschlag des letzten Schusses (Weltkoordinaten). */
export function drawShot(canvas: SkCanvas, paint: SkPaint, w: SceneWeapon, g: Gun, x: number, y: number, t: number, ambient: number | null): void {
  'worklet';
  const dt = t - g.t0;
  const ray = SHOTS[w.kind].speed === 0;
  const hit = ray ? dt : dt - g.fly;
  if (dt < 0 || hit > Math.max(HIT_MS, RAY_MS)) return;
  const [x0, y0] = g.from;
  const [mx, my] = muzzleAt(w, g, x, y, t, ambient); // Feuer und Rauch bleiben an der Mündung, auch wenn sie sich weiterdreht
  const [x1, y1] = g.to;
  const { color, core, r, kind } = w;

  // --- Mündung ---
  if (kind === 'ball') {
    puffs(canvas, paint, mx, my, r * 1.15, dt / 480);
    if (dt < FLASH_MS) {
      const p = 1 - dt / FLASH_MS;
      burst(canvas, paint, mx, my, r * (1.5 + 1.6 * p), 7, g.t0, FIRE, 1);
      burst(canvas, paint, mx, my, r * (0.9 + 0.9 * p), 7, g.t0 + 0.4, WHITE, 1);
    }
  } else if (kind !== 'bolt' && dt < FLASH_MS * 1.6) glow(canvas, paint, mx, my, r * (1.5 - dt / FLASH_MS / 2), color, core, 1 - dt / (FLASH_MS * 1.6));

  // --- Strahl und Blitz: stehen kurz zwischen Mündung und Ziel ---
  if (ray) {
    if (dt < RAY_MS) {
      const p = dt / RAY_MS;
      const a = kind === 'beam' ? Math.min(1, p * 8) * (1 - p) ** 0.6 : p < 0.2 || (p > 0.32 && p < 0.6) ? 1 : 0.35 * (1 - p);
      const line = kind === 'beam' ? Skia.PathBuilder.Make().moveTo(x0, y0).lineTo(x1, y1).build() : zigzag(g.from, g.to, Math.floor(dt / 50) + g.t0, 9);
      paint.setStyle(PaintStyle.Stroke);
      paint.setStrokeCap(StrokeCap.Round);
      paint.setStrokeJoin(StrokeJoin.Round);
      const wide = kind === 'beam' ? r * (0.9 + 0.25 * Math.sin(dt / 22)) : 3.2;
      paint.setStrokeWidth(wide * 2.1);
      canvas.drawPath(line, ink(paint, color, 0.35 * a));
      paint.setStrokeWidth(wide * 1.2);
      canvas.drawPath(line, ink(paint, color, 0.9 * a));
      paint.setStrokeWidth(wide * 0.5);
      canvas.drawPath(line, ink(paint, WHITE, a));
      paint.setStyle(PaintStyle.Fill);
    }
  } else if (hit < 0) {
    // --- Geschoss im Flug: Kugeln im Bogen, Bolzen fast gerade ---
    const len = Math.hypot(x1 - x0, y1 - y0);
    const lift = kind === 'ball' ? len * 0.17 : kind === 'bolt' ? len * 0.05 : len * 0.08;
    const [cx, cy] = g.bend ?? [0, 0];
    const at = (q: number): Vec2 => {
      const p = Math.min(1, Math.max(0, q));
      const arc = 2 * p * (1 - p);
      return [x0 + (x1 - x0) * p + cx * arc, y0 + (y1 - y0) * p + (cy - 2 * lift) * arc];
    };
    const p = dt / g.fly;
    const [bx, by] = at(p);
    if (kind === 'bolt') {
      const [px, py] = at(p - 0.04);
      const [nx, ny] = at(p + 0.04);
      canvas.save();
      canvas.translate(bx, by);
      canvas.rotate((Math.atan2(ny - py, nx - px) * 180) / Math.PI, 0, 0);
      canvas.drawRect(box(-r - 0.8, -1.9, r * 2, 3.8), ink(paint, WOOD_DARK, 1));
      canvas.drawRect(box(-r, -1, r * 2 - 1, 2), ink(paint, WOOD, 1));
      canvas.drawPath(Skia.PathBuilder.Make().moveTo(r + 5, 0).lineTo(r - 3, -3.6).lineTo(r - 3, 3.6).close().build(), ink(paint, WOOD_DARK, 1));
      canvas.drawPath(Skia.PathBuilder.Make().moveTo(r + 3.2, 0).lineTo(r - 2, -2.3).lineTo(r - 2, 2.3).close().build(), ink(paint, STEEL, 1));
      canvas.drawPath(Skia.PathBuilder.Make().moveTo(-r + 4, 0).lineTo(-r - 2, -3.8).lineTo(-r - 4, -3.8).lineTo(-r, 0).lineTo(-r - 4, 3.8).lineTo(-r - 2, 3.8).close().build(), ink(paint, FLETCH, 1));
      canvas.restore();
    } else if (kind === 'ball') {
      canvas.drawOval(box(x0 + (x1 - x0) * p - r, y0 + (y1 - y0) * p + 12, r * 2, r), ink(paint, [0, 0, 0, 1], 0.2));
      for (let i = 1; i <= 3; i++) {
        const [sx, sy] = at(p - i * 0.07);
        if (p - i * 0.07 > 0) canvas.drawCircle(sx, sy, r * (0.75 - i * 0.14), ink(paint, SMOKE, 0.6 - i * 0.14));
      }
      canvas.drawCircle(bx, by, r + 1, ink(paint, [color[0] * 0.3, color[1] * 0.3, color[2] * 0.3, 1], 1));
      canvas.drawCircle(bx, by, r, ink(paint, color, 1));
      canvas.drawCircle(bx - r * 0.32, by - r * 0.36, r * 0.34, ink(paint, STEEL, 0.9));
    } else {
      for (let i = 4; i >= 1; i--) {
        const [sx, sy] = at(p - i * 0.045);
        if (p - i * 0.045 > 0) canvas.drawCircle(sx, sy, r * (0.95 - i * 0.15), ink(paint, color, 0.55 - i * 0.1));
      }
      glow(canvas, paint, bx, by, r * (1 + 0.12 * Math.sin(dt / 30)), color, core, 1);
    }
  }

  // --- Einschlag am Ziel ---
  if (hit >= 0 && hit < HIT_MS) {
    const p = hit / HIT_MS;
    const size = kind === 'bolt' ? 6 : r * 1.5 + 2;
    if (kind === 'ball') puffs(canvas, paint, x1, y1 + 8, r * 1.1, p);
    if (p < 0.55) {
      const q = 1 - p / 0.55;
      burst(canvas, paint, x1, y1, size * (1.7 - 0.6 * q), kind === 'bolt' ? 5 : 8, g.t0, kind === 'ball' ? FIRE : kind === 'bolt' ? STEEL : color, q ** 0.5);
      burst(canvas, paint, x1, y1, size * q, kind === 'bolt' ? 5 : 8, g.t0 + 0.4, WHITE, 1);
    }
    if (kind !== 'ball' && kind !== 'bolt') {
      paint.setStyle(PaintStyle.Stroke);
      paint.setStrokeWidth(2.2 * (1 - p));
      canvas.drawCircle(x1, y1, size * (1 + 1.6 * p), ink(paint, color, 1 - p));
      paint.setStyle(PaintStyle.Fill);
    }
  }
}
