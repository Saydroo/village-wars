import { createContext, useEffect } from 'react';
import { select, type SharedValueSelector } from '@shopify/react-native-skia';
import { useDerivedValue, useFrameCallback, useSharedValue, type SharedValue } from 'react-native-reanimated';
import type { IdleConfig } from '@village-wars/shared';
import { batched } from './uiValues';

/**
 * ANIMATION AUF DEM UI-THREAD (Dorf).
 *
 * Vorher hat die Dorfkarte 30-mal pro Sekunde komplett über React neu gerendert,
 * nur damit sich Wolken, Fahnen, Rauch und Lichter bewegen. Im Entwicklungsmodus
 * war der JS-Thread damit dauerhaft zu ~98 % ausgelastet (Profil: 77 % allein in
 * Reacts createTask/unstable_now je Element) — Ziehen und Zoomen standen dann
 * Sekunden lang in der Warteschlange.
 *
 * Jetzt: eine Uhr als Reanimated-Wert, die auf dem UI-Thread läuft. Alle bewegten
 * Eigenschaften sind abgeleitete Werte (Worklets) und werden über Skias `select()`
 * an die Zeichenknoten gehängt. Skia zeichnet die Szene einmal auf (JS) und spielt
 * sie jedes Bild mit den aktuellen Werten ab (UI-Thread). React rendert nur noch,
 * wenn sich Daten ändern (Gebäude, Auswahl, …).
 *
 * Uhr = 0 bedeutet Ruhebild (Kampf ohne Uhr, „Effekte reduzieren").
 */

/** Gemeinsame Werte, die für alle Gebäude gleich sind (Puls, Fahnen, Rauch …). */
export type AnimValues = Record<string, unknown>;

export interface VillageAnim {
  /** Uhr in ms (> 0 = läuft, 0 = Ruhebild). */
  clock: SharedValue<number>;
  /** Dorfweite Animationswerte (siehe computeGlobalAnim). */
  g: SharedValue<AnimValues>;
}

/** Im Dorf gesetzt; im Kampf null → alle Gebäude zeigen das Ruhebild. */
export const VillageAnimContext = createContext<VillageAnim | null>(null);

/**
 * Mindestabstand zweier Uhr-Schritte: 20 Bilder/s auf 60-Hz-, 24 auf 120-Hz-Geräten
 * (immer ein ganzes Vielfaches des Bildtakts → gleichmäßig). Jeder Schritt gibt die
 * ganze Karte neu aus; das ist der größte Posten im Dauerverbrauch, egal wie viel
 * sich bewegt. Kamera-Ziehen und -Zoomen hängen nicht an dieser Uhr → volle Bildrate.
 */
const CLOCK_STEP_MS = 40;

/**
 * Uhr auf dem UI-Thread; läuft nur, solange `active` true ist (sonst 0 = Ruhebild).
 * `paused` hält sie an und lässt sie später ohne Sprung weiterlaufen — solange die
 * Karte verdeckt ist, wird dann gar nichts gezeichnet.
 */
export function useAnimClock(active: boolean, paused = false): SharedValue<number> {
  const clock = useSharedValue(0);
  const pending = useSharedValue(0);
  const cb = useFrameCallback((info) => {
    'worklet';
    if (clock.value === 0) {
      clock.value = 1;
      return;
    }
    const p = pending.value + (info.timeSincePreviousFrame ?? 0);
    if (p >= CLOCK_STEP_MS) {
      clock.value += p;
      pending.value = 0;
    } else pending.value = p;
  }, false);
  useEffect(() => {
    cb.setActive(active && !paused);
    if (!active) clock.value = 0;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, paused]);
  return clock;
}

const TAU = Math.PI * 2;

/**
 * Dorfweite Werte zur Zeit c (ms). c = 0 ergibt exakt das frühere Ruhebild
 * (Puls 0.5, keine Atmung, Fahne in Ruhe).
 */
export function computeGlobalAnim(c: number, idle: IdleConfig | null): AnimValues {
  'worklet';
  const on = c > 0;
  const pulse = on ? 0.5 + 0.5 * Math.sin(c / 600) : 0.5;
  const o: AnimValues = {
    pUpg: 0.25 + 0.2 * pulse,
    pWin: 0.3 + 0.25 * pulse,
    pThWin: 0.28 + 0.22 * pulse,
    pKeep: 0.16 + 0.08 * pulse,
    pAuraA: 0.3 + 0.16 * pulse,
    pAuraT: [{ scale: (0.6 + 0.08 * pulse) / 0.6 }],
    pMagic: 0.22 + 0.13 * pulse,
    pSpark: 0.5 + 0.4 * pulse,
  };
  const idleOn = on && idle !== null;
  const br = idleOn ? 1 + idle!.breathing_amplitude * Math.sin((c / 1000 / idle!.breathing_period_seconds) * TAU) : 1;
  o.breathT = [{ scale: br }];
  const s = idleOn ? Math.sin((c / 1000 / idle!.flag_sway_period_seconds) * TAU) * idle!.flag_sway_amplitude_deg * 0.7 : 0;
  // Fahnentuch (16 px lang) dehnt sich und kippt leicht — wie die frühere Pfad-Verformung.
  o.flagT = [{ scaleX: (16 + s) / 16 }, { skewY: Math.atan((0.3 * s) / 16) }];
  // Kaminrauch der Vektor-Gebäude: 4 Wölkchen relativ zum Schornstein.
  for (let i = 0; i < 4; i++) {
    const ph = (((c / 950 + i * 0.27) % 1) + 1) % 1;
    o[`smk${i}x`] = Math.sin(c / 520 + i * 1.6) * 5 * ph;
    o[`smk${i}y`] = 6 - ph * 26;
    o[`smk${i}r`] = 2 + ph * 5;
    o[`smk${i}a`] = (1 - ph) * 0.32;
  }
  // Magie-Funken: kreisende Versätze.
  for (let i = 0; i < 4; i++) {
    o[`spk${i}x`] = Math.cos(c / 700 + i) * 4;
    o[`spk${i}y`] = -Math.sin(c / 500 + i) * 4;
  }
  // Fackeln: zwei Flacker-Phasen.
  for (let k = 0; k < 2; k++) {
    const fl = 0.6 + 0.4 * Math.sin(c / 110 + k * 2.1);
    o[`brA${k}`] = 0.32 * fl;
    o[`brB${k}`] = 0.9 * fl;
  }
  return o;
}

/** Ruhebild-Werte (Kampf, kein Kontext). */
export const STATIC_GLOBAL_ANIM: AnimValues = computeGlobalAnim(0, null);

/** Dorfweite Werte als abgeleiteter Wert der Uhr. */
export function useGlobalAnim(clock: SharedValue<number>, idle: IdleConfig | null): SharedValue<AnimValues> {
  return useDerivedValue(() => computeGlobalAnim(clock.value, idle));
}

/** Prop-Wert: entweder fester Wert oder ein Schlüssel eines animierten Werts. */
export type AnimProp<T> = T | SharedValueSelector<T>;

/** Schlüssel `key` aus `v` als animierte Prop; ohne `v` der feste Wert aus `fallback`. */
export function sel<T>(v: SharedValue<AnimValues> | null | undefined, key: string, fallback?: AnimValues): AnimProp<T> {
  if (v) return select(batched(v) as SharedValue<Record<string, unknown>>, key) as unknown as SharedValueSelector<T>;
  return (fallback ?? STATIC_GLOBAL_ANIM)[key] as T;
}
