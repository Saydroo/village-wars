import type { GameConfig } from '../types/gameConfig';

/**
 * Heilregeln für Einheiten mit `heal_per_second` (Heilerin). Gelten gleich für Dorfkampf,
 * Clan-Burg-Verteidiger und Dungeon; Werte in `config.combat`.
 */
interface Fighter {
  x: number;
  y: number;
  dps: number;
  hps: number;
  alive: boolean;
}

/** Heilt, kämpft aber nicht: läuft der Truppe hinterher statt selbst auf ein Ziel zu. */
export const isPureHealer = (u: Pick<Fighter, 'dps' | 'hps'>): boolean => u.hps > 0 && u.dps <= 0;

const distance = (a: Pick<Fighter, 'x' | 'y'>, b: Pick<Fighter, 'x' | 'y'>): number => Math.hypot(a.x - b.x, a.y - b.y);

/**
 * Wen heilt `healer` in diesem Tick? Den am schwersten Verletzten in Reichweite (kleinster
 * Lebensanteil `share`). Wer in diesem Tick schon geheilt wurde (`taken`), kommt nicht noch
 * einmal dran: Sonst wären Armeen aus vielen Heilerinnen im Dungeon kaum zu besiegen.
 */
export function choosePatient<T extends Pick<Fighter, 'x' | 'y' | 'alive'>>(config: GameConfig, healer: T, allies: readonly T[], share: (u: T) => number, taken: ReadonlySet<T>): T | null {
  let best: T | null = null;
  let lowest = 1;
  for (const o of allies) {
    if (!o.alive || o === healer || taken.has(o)) continue;
    const s = share(o);
    if (s < lowest && distance(healer, o) <= config.combat.healer_range_tiles) {
      lowest = s;
      best = o;
    }
  }
  return best;
}

/** Wem folgt eine reine Heilerin? Der nächsten kämpfenden Einheit; Verletzte zählen als näher. */
export function chooseLeader<T extends Fighter>(config: GameConfig, healer: T, allies: readonly T[], share: (u: T) => number): T | null {
  let best: T | null = null;
  let nearest = Infinity;
  for (const o of allies) {
    if (!o.alive || o === healer || o.dps <= 0) continue;
    const d = distance(healer, o) + (share(o) < 1 ? 0 : config.combat.healer_follow.unhurt_extra_tiles);
    if (d < nearest) {
      nearest = d;
      best = o;
    }
  }
  return best;
}
