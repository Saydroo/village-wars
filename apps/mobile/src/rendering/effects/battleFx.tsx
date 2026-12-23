import { useEffect, useMemo, useRef, useState } from 'react';
import { Platform } from 'react-native';
import { Skia, createPicture, matchFont, type SkFont, type SkPicture } from '@shopify/react-native-skia';
import { useDerivedValue, useFrameCallback, useSharedValue, type SharedValue } from 'react-native-reanimated';
import type { EffectsConfig, ScreenshakeConfig } from '@village-wars/shared';
import { buildPreset } from './particles';
import type { FloatingKind } from './floatingText';

/**
 * KAMPF-EFFEKTE AUF DEM UI-THREAD (das Dorf nutzt sie für „LEVEL UP!", Funken und Pop-In).
 *
 * Vorher hat der Kampf für Funken, Schadenszahlen, Aufblitzen, Wackeln und jede
 * Bildfolge die ganze Szene 30- bis 60-mal pro Sekunde über React neu gebaut; der
 * JS-Thread war damit zu ~90 % ausgelastet. Jetzt meldet JS nur das EREIGNIS mit
 * Startzeit, und jedes Bild ergibt sich auf dem UI-Thread allein aus der Uhr
 * (geschlossene Formeln der früheren Einzelschritte, 60 je Sekunde). React rendert
 * nur noch bei neuen Daten vom Server.
 */

/** Rechenschritt der Effekt-Werte aus game-config.json („pro Frame" = 1/60 s). */
const STEP_MS = 1000 / 60;
/** Mindestabstand zweier Bilder: ~30/s mit Effekten oder Einheiten, ~20/s wenn sich nur das Dorf bewegt. */
const TICK_EFFECTS_MS = 28;
export const TICK_CALM_MS = 45;
/** Fahnen, Lichter, Rauch, Meer: ~20 Bilder/s wie im Dorf, auch wenn die Effekte schneller laufen. */
const TICK_AMBIENT_MS = 45;
const FLASH_PER_STEP = 0.12; // Spec 3.3
const SPAWN_MS = 300;
const COLLAPSE_MS = 500;
const MAX_TEXTS = 40;

export type ShakeEvent = keyof Omit<ScreenshakeConfig, 'decay_per_frame' | 'min_intensity'>;
export type Rgba = [number, number, number, number];

interface Spark {
  t0: number; x: number; y: number; vx: number; vy: number; g: number; decay: number; size: number; spin: number;
  kind: 'dot' | 'coin' | 'smoke';
  c: Rgba;
}
interface Rising { t0: number; x: number; y: number; dx: number; text: string; big: boolean; c: Rgba }
/** Startzeiten je Objekt-ID (ms der Kampf-Uhr). */
export interface Marks { flash: Record<string, number>; spawn: Record<string, number>; collapse: Record<string, number> }

export interface BattleFx {
  /** Kampf-Uhr: ms seit `epoch`. Steht still, wenn sich nichts bewegt → dann wird nichts gezeichnet. */
  clock: SharedValue<number>;
  /** Dieselbe Uhr in ruhigeren Schritten für alles, was sich dauernd bewegt. */
  ambient: SharedValue<number>;
  epoch: number;
  marks: SharedValue<Marks>;
  /** Funken in Weltkoordinaten, Zahlen in Bildschirmkoordinaten. */
  sparks: SharedValue<SkPicture>;
  texts: SharedValue<SkPicture>;
  shakeSV: SharedValue<{ t0: number; power: number }>;
  emit: (preset: string, x: number, y: number) => void;
  text: (text: string, x: number, y: number, kind: FloatingKind) => void;
  /** Große Schrift, waagerecht um x zentriert. */
  title: (text: string, x: number, y: number, kind: FloatingKind) => void;
  /** Uhr mindestens `ms` weiterlaufen lassen (eigene Animationen des Aufrufers). */
  keepAlive: (ms: number) => void;
  mark: (kind: keyof Marks, id: string) => void;
  shake: (event: ShakeEvent) => void;
  /** Gesammelte Ereignisse an den UI-Thread übergeben (einmal je Server-Meldung). */
  commit: () => void;
}

const colors = new Map<string, Rgba>();
export function rgba(c: string): Rgba {
  let v = colors.get(c);
  if (!v) colors.set(c, (v = Array.from(Skia.Color(c)) as Rgba));
  return v;
}

function makeFont(size: number): SkFont | null {
  try {
    return matchFont({ fontFamily: Platform.select({ ios: 'Helvetica Neue', default: 'sans-serif' }), fontSize: size, fontWeight: '900' });
  } catch {
    return null;
  }
}

const EMPTY = createPicture(() => undefined, { width: 1, height: 1 });

function shakePower(s: { t0: number; power: number }, t: number, decay: number, min: number): number {
  'worklet';
  if (s.power <= 0) return 0;
  const p = s.power * decay ** Math.floor(Math.max(0, t - s.t0) / STEP_MS);
  return p < min ? 0 : p;
}

/** Zufälliger Kamera-Versatz zur Zeit t (klingt nach dem Auslöser aus). */
export function shakeOffset(s: { t0: number; power: number }, t: number, cfg: { decay: number; min: number }): { x: number; y: number } {
  'worklet';
  const p = shakePower(s, t, cfg.decay, cfg.min);
  return p === 0 ? { x: 0, y: 0 } : { x: (Math.random() * 2 - 1) * p, y: (Math.random() * 2 - 1) * p };
}

/** Weißes Aufblitzen nach einem Treffer, 1 → 0. */
export function flashAt(m: Marks, id: string, t: number): number {
  'worklet';
  const t0 = m.flash[id];
  return t0 === undefined ? 0 : Math.max(0, 1 - (FLASH_PER_STEP * Math.max(0, t - t0)) / STEP_MS);
}

/** Einsturz 1 → 0. */
export function collapseAt(m: Marks, id: string, t: number): number {
  'worklet';
  const t0 = m.collapse[id];
  return t0 === undefined ? 1 : Math.max(0, 1 - Math.max(0, t - t0) / COLLAPSE_MS);
}

/** Absetzen: from → over → 1. */
export function spawnAt(m: Marks, id: string, t: number, from: number, over: number): number {
  'worklet';
  const t0 = m.spawn[id];
  if (t0 === undefined) return 1;
  const p = Math.min(1, Math.max(0, t - t0) / SPAWN_MS);
  return p < 0.6 ? from + (over - from) * (p / 0.6) : over + (1 - over) * ((p - 0.6) / 0.4);
}

/**
 * `every`: Bildabstand in ms, solange kein Effekt läuft (0 = dann steht die Uhr).
 * `onDemand`: Die Uhr fragt nur nach einem Ereignis jedes Bild ab und ruht sonst ganz
 * (Dorf — dort soll im Leerlauf nichts Zusätzliches laufen).
 */
export function useBattleFx(effects: EffectsConfig, reduce: boolean, every: number, onDemand = false): BattleFx {
  const [epoch] = useState(() => Date.now());
  const clock = useSharedValue(0);
  const ambient = useSharedValue(0);
  const until = useSharedValue(0);
  const calm = useSharedValue(every);
  const sparkList = useSharedValue<Spark[]>([]);
  const textList = useSharedValue<Rising[]>([]);
  const marks = useSharedValue<Marks>({ flash: {}, spawn: {}, collapse: {} });
  const shakeSV = useSharedValue({ t0: 0, power: 0 });

  useEffect(() => {
    calm.value = every;
  }, [calm, every]);

  const frame = useFrameCallback(() => {
    'worklet';
    // Erst stehen bleiben, wenn die Uhr SELBST am Ende vorbei ist — sonst bliebe nach
    // einem langsamen Bild der letzte Funke stehen.
    const busy = clock.value < until.value;
    if (!busy && calm.value === 0) return;
    const now = Date.now() - epoch;
    if (now - clock.value < (busy ? TICK_EFFECTS_MS : calm.value)) return;
    clock.value = now;
    // Beide Uhren im selben Bild stellen, sonst zeichnet die Karte je Schritt zweimal.
    if (now - ambient.value >= TICK_AMBIENT_MS) ambient.value = now;
  }, !onDemand);
  const sleepTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => {
    if (sleepTimer.current) clearTimeout(sleepTimer.current);
  }, []);

  const fonts = useMemo(() => ({ normal: makeFont(15), big: makeFont(22) }), []);
  const { rise_px_per_frame: rise, life_decay_per_frame: fade, shadow } = effects.floating_text;

  const sparks = useDerivedValue(() => {
    const t = clock.value;
    const list = sparkList.value;
    if (list.length === 0) return EMPTY;
    return createPicture((canvas) => {
      const paint = Skia.Paint();
      paint.setAntiAlias(true);
      for (let i = 0; i < list.length; i++) {
        const p = list[i]!;
        const n = Math.max(0, t - p.t0) / STEP_MS;
        const life = 1 - p.decay * n;
        if (life <= 0) continue;
        const x = p.x + p.vx * n;
        const y = p.y + p.vy * n + (p.g * n * (n + 1)) / 2;
        const [r, g, b, a] = p.c;
        if (p.kind === 'coin') {
          // Münzen wirken durch horizontale Stauchung um ihre Mitte 3D.
          canvas.save();
          canvas.translate(x, y);
          canvas.scale(Math.max(0.15, Math.abs(Math.sin(t / 100 + p.spin + 0.2 * n))), 1);
          paint.setColor(Float32Array.of(r, g, b, a * life));
          canvas.drawCircle(0, 0, p.size, paint);
          paint.setColor(Float32Array.of(1, 1, 1, life * 0.7));
          canvas.drawCircle(-p.size * 0.3, -p.size * 0.3, p.size * 0.3, paint);
          canvas.restore();
        } else if (p.kind === 'smoke') {
          // Rauch: größer werdend, schneller verblassend.
          paint.setColor(Float32Array.of(r, g, b, a * life * 0.5));
          canvas.drawCircle(x, y, p.size * (1.6 - life * 0.6), paint);
        } else {
          paint.setColor(Float32Array.of(r, g, b, a * life));
          canvas.drawCircle(x, y, p.size, paint);
        }
      }
    }, Skia.XYWHRect(-4000, -4000, 8000, 8000));
  });

  const texts = useDerivedValue(() => {
    const t = clock.value;
    const list = textList.value;
    if (list.length === 0) return EMPTY;
    return createPicture((canvas) => {
      const paint = Skia.Paint();
      paint.setAntiAlias(true);
      for (let i = 0; i < list.length; i++) {
        const f = list[i]!;
        const n = Math.max(0, t - f.t0) / STEP_MS;
        const life = 1 - fade * n;
        const font = f.big ? fonts.big : fonts.normal;
        if (life <= 0 || !font) continue;
        // f.y ist die Oberkante der Zeile → Grundlinie ungefähr eine Schrifthöhe tiefer.
        const y = f.y + (f.big ? 22 : 15) - rise * n;
        if (shadow) {
          // Weicher Schlagschatten: zweimal versetzt, dünn deckend.
          paint.setColor(Float32Array.of(0, 0, 0, 0.45 * life));
          canvas.drawText(f.text, f.x - f.dx + 1, y + 1, paint, font);
          canvas.drawText(f.text, f.x - f.dx, y + 2, paint, font);
        }
        paint.setColor(Float32Array.of(f.c[0], f.c[1], f.c[2], f.c[3] * life));
        canvas.drawText(f.text, f.x - f.dx, y, paint, font);
      }
    }, Skia.XYWHRect(-4000, -4000, 8000, 8000));
  });

  // Ereignisse: auf JS gesammelt, je Server-Meldung einmal übergeben.
  const pending = useRef({ sparks: [] as Spark[], texts: [] as Rising[], marks: { flash: {}, spawn: {}, collapse: {} } as Marks, shake: { t0: 0, power: 0 }, end: 0 });
  const cfg = useRef({ effects, reduce });
  cfg.current = { effects, reduce };

  return useMemo<BattleFx>(() => {
    const now = () => Date.now() - epoch;
    const busyFor = (ms: number) => {
      pending.current.end = Math.max(pending.current.end, now() + ms);
    };
    return {
      clock, ambient, epoch, marks, sparks, texts, shakeSV,
      emit(name, x, y) {
        const { effects: e, reduce: less } = cfg.current;
        const preset = e.presets[name];
        if (!preset) return;
        const t0 = now();
        for (const p of buildPreset(name, preset, x, y, less)) {
          pending.current.sparks.push({
            t0, x: p.x, y: p.y, vx: p.vx, vy: p.vy, g: p.gravity, decay: p.decay, size: p.size, spin: p.spin,
            kind: p.type === 'coin' || p.type === 'smoke' ? p.type : 'dot', c: rgba(p.color),
          });
          busyFor(STEP_MS / p.decay);
        }
      },
      text(text, x, y, kind) {
        const c = cfg.current.effects.floating_text;
        pending.current.texts.push({ t0: now(), x, y, dx: 20, text, big: kind === 'crit', c: rgba(c.colors[kind] ?? '#ffffff') });
        busyFor(STEP_MS / c.life_decay_per_frame);
      },
      title(text, x, y, kind) {
        const c = cfg.current.effects.floating_text;
        const dx = (fonts.big?.measureText(text).width ?? 40) / 2;
        pending.current.texts.push({ t0: now(), x, y, dx, text, big: true, c: rgba(c.colors[kind] ?? '#ffffff') });
        busyFor(STEP_MS / c.life_decay_per_frame);
      },
      keepAlive: busyFor,
      mark(kind, id) {
        pending.current.marks[kind][id] = now();
        busyFor(kind === 'flash' ? STEP_MS / FLASH_PER_STEP : kind === 'spawn' ? SPAWN_MS : COLLAPSE_MS);
      },
      shake(event) {
        const { effects: e, reduce: less } = cfg.current;
        if (less) return;
        const { decay_per_frame: decay, min_intensity: min } = e.screenshake;
        const power = e.screenshake[event] ?? 0;
        // Das stärkere Wackeln gewinnt, ein laufendes wird nicht abgeschwächt.
        if (power < min || power <= shakePower(pending.current.shake, now(), decay, min)) return;
        pending.current.shake = { t0: now(), power };
        shakeSV.value = pending.current.shake;
        busyFor((STEP_MS * Math.log(min / power)) / Math.log(decay) + STEP_MS);
      },
      commit() {
        const p = pending.current;
        const t = now();
        const { effects: e, reduce: less } = cfg.current;
        // Verloschenes entfernen; über der Obergrenze wird das Älteste verdrängt.
        p.sparks = p.sparks.filter((s) => t - s.t0 < STEP_MS / s.decay).slice(-(less ? e.particle_cap_reduced : e.particle_cap));
        p.texts = p.texts.filter((s) => t - s.t0 < STEP_MS / e.floating_text.life_decay_per_frame).slice(-MAX_TEXTS);
        for (const id of Object.keys(p.marks.flash)) if (t - p.marks.flash[id]! > 1000) delete p.marks.flash[id];
        for (const id of Object.keys(p.marks.spawn)) if (t - p.marks.spawn[id]! > 1000) delete p.marks.spawn[id];
        sparkList.value = [...p.sparks];
        textList.value = [...p.texts];
        marks.value = { flash: { ...p.marks.flash }, spawn: { ...p.marks.spawn }, collapse: { ...p.marks.collapse } };
        until.value = p.end;
        if (onDemand) {
          frame.setActive(true);
          if (sleepTimer.current) clearTimeout(sleepTimer.current);
          sleepTimer.current = setTimeout(() => {
            frame.setActive(false);
            clock.value = now(); // Endstand, falls das letzte Bild zu früh lag
          }, p.end - t + 100);
        }
      },
    };
    // Alle SharedValues sind referenzstabil; Konfiguration kommt live über `cfg`.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [epoch]);
}
