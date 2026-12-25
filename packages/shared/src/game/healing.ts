import { FACTION_IDS, type GameConfig } from '../types/gameConfig';
import { findUnitDefinition } from './units';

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

/**
 * Wen versorgt gerade welche heilende Einheit (Kennung → Kennung)? Für die Anzeige: Die Meldungen
 * des Servers nennen bei Einheiten, die zugleich kämpfen (Erzengel), nur das Angriffsziel. Gilt
 * dieselbe Regel in derselben Reihenfolge wie im Kampf.
 */
export function patientsOf<T extends { id: string; unit_type: string; side: string; x: number; y: number }>(config: GameConfig, units: readonly T[], share: (u: T) => number): Map<string, string> {
  const out = new Map<string, string>();
  const heals = new Map<string, boolean>();
  const healsAt = (type: string): boolean => {
    let yes = heals.get(type);
    if (yes === undefined) {
      yes = FACTION_IDS.some((f) => (findUnitDefinition(config, type, f)?.heal_per_second ?? 0) > 0);
      heals.set(type, yes);
    }
    return yes;
  };
  const healers = units.filter((u) => healsAt(u.unit_type));
  if (healers.length === 0) return out;
  const all = units.map((unit) => ({ unit, x: unit.x, y: unit.y, alive: true }));
  const taken = new Set<(typeof all)[number]>();
  for (const h of all) {
    if (!healsAt(h.unit.unit_type)) continue;
    const patient = choosePatient(config, h, all.filter((o) => o.unit.side === h.unit.side), (o) => share(o.unit), taken);
    if (!patient) continue;
    taken.add(patient);
    out.set(h.unit.id, patient.unit.id);
  }
  return out;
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
