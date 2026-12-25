import type { BuildingCategory, FactionId, GameConfig } from '../types/gameConfig';
import { findUnitDefinition } from './units';

/**
 * Vor- und Nachteile der Einheiten (Roadmap P11). Alle Werte stehen in
 * `config.unit_matchups`: Prozent mehr oder weniger Schaden gegen eine Zielart und
 * Prozent mehr oder weniger Schaden durch ein Verteidigungsgebäude. Ohne Eintrag (auch
 * beim Helden) bleibt der Schaden unverändert.
 */

/** Zielart eines Angriffs: Gebäude-Kategorie oder gegnerische Einheit. */
export type MatchupTarget = BuildingCategory | 'unit';

const factor = (percent: number | undefined): number => 1 + (percent ?? 0) / 100;

/** Faktor auf den Schaden, den eine Einheit einer Zielart zufügt. */
export function damageFactorVs(config: GameConfig, unitType: string, target: MatchupTarget): number {
  return factor(config.unit_matchups?.units[unitType]?.damage_vs_percent?.[target]);
}

/** Faktor auf den Schaden, den eine Einheit durch ein Verteidigungsgebäude erleidet. */
export function damageFactorFrom(config: GameConfig, unitType: string, buildingType: string): number {
  return factor(config.unit_matchups?.units[unitType]?.damage_from_percent?.[buildingType]);
}

/**
 * Sekunden Schaden, die ein Treffer in diesem Tick bringt: normal `dt`, mit genug Anlauf
 * einmalig mehr (Ansturm, z. B. Lanzenreiterin). Jeder Treffer verbraucht den Anlauf.
 */
export function strikeSeconds(config: GameConfig, unitType: string, u: { run_tiles?: number }, dt: number): number {
  const charge = config.unit_matchups?.units[unitType]?.charge;
  const ready = charge !== undefined && (u.run_tiles ?? 0) >= charge.run_tiles;
  u.run_tiles = 0;
  return ready ? dt + charge.bonus_seconds : dt;
}

/** Ein Vor- oder Nachteil als Text für Armee (`text`) und Kampfleiste (`short`). */
export interface UnitTrait {
  good: boolean;
  text: string;
  short: string;
}

const TARGET_NAMES: Record<MatchupTarget, { text: string; short: string }> = {
  resource: { text: 'Lager und Rohstoffgebäude', short: 'Rohstoffe' },
  defense: { text: 'Verteidigung', short: 'Verteidigung' },
  wall: { text: 'Mauern', short: 'Mauern' },
  unit: { text: 'Einheiten', short: 'Einheiten' },
  other: { text: 'andere Gebäude', short: 'andere Gebäude' },
};
const SOURCE_NAMES: Record<string, string> = { watchtower: 'Wachtürme', cannon: 'Kanonen', canal_lock: 'Kanalschleusen' };

/** Gleiche Prozentwerte gehören in eine Zeile. */
function byPercent(values: Record<string, number> | undefined): Map<number, string[]> {
  const out = new Map<number, string[]>();
  for (const [key, percent] of Object.entries(values ?? {})) {
    if (percent) out.set(percent, [...(out.get(percent) ?? []), key]);
  }
  return out;
}

const signed = (percent: number): string => `${percent > 0 ? '+' : '−'}${Math.abs(percent)} %`;

/** „Mauern, Lager und Rohstoffgebäude“: Kommas, nur vor dem letzten Wort „und“ (auch wenn ein Name selbst eins enthält). */
function joinWords(names: string[]): string {
  const words = names.flatMap((n) => n.split(' und '));
  return words.length < 2 ? words.join('') : `${words.slice(0, -1).join(', ')} und ${words[words.length - 1]}`;
}

/** Was im Dungeon zählt, in wenigen Worten: Dort gibt es nur Einheiten, keine Gebäude. Vorteile zuerst. */
export function dungeonTraits(config: GameConfig, unitType: string, faction: FactionId): Pick<UnitTrait, 'good' | 'text'>[] {
  const m = config.unit_matchups?.units[unitType] ?? {};
  const def = findUnitDefinition(config, unitType, faction);
  const versus = m.damage_vs_percent?.unit ?? 0;
  const out: Pick<UnitTrait, 'good' | 'text'>[] = [];
  if (versus) out.push({ good: versus > 0, text: `${signed(versus)} Schaden` });
  if (def?.range_tiles) out.push({ good: true, text: 'Kämpft aus der Ferne' });
  if (def?.splash_damage) out.push({ good: true, text: 'Trifft mehrere Gegner' });
  if (def && def.heal_per_second > 0) out.push({ good: true, text: 'Heilt den Trupp' });
  if (m.charge) out.push({ good: true, text: 'Ansturm' });
  if (def && def.damage_per_second <= 0) out.push({ good: false, text: 'Greift nie an' });
  return [...out.filter((t) => t.good), ...out.filter((t) => !t.good)];
}

/** Vor- und Nachteile einer Einheit in Worten (samt Reichweite, Flächenschaden und Heilung), Vorteile zuerst. */
export function unitTraits(config: GameConfig, unitType: string, faction: FactionId): UnitTrait[] {
  const m = config.unit_matchups?.units[unitType] ?? {};
  const out: UnitTrait[] = [];
  const def = findUnitDefinition(config, unitType, faction);
  if (def?.range_tiles) out.push({ good: true, text: `Trifft aus ${def.range_tiles} Feldern Entfernung`, short: 'Reichweite' });
  if (def?.splash_damage) {
    out.push({ good: true, text: `Flächenschaden: trifft auch Gebäude im Umkreis von ${config.combat.splash_radius_tiles} Feldern (halber Schaden)`, short: 'Fläche' });
  }
  if (def && def.heal_per_second > 0) {
    out.push({ good: true, text: `Heilt im Umkreis von ${config.combat.healer_range_tiles} Feldern den am schwersten Verletzten (${def.heal_per_second} Leben pro Sekunde)`, short: 'Heilung' });
    if (def.damage_per_second <= 0) out.push({ good: false, text: 'Greift nie an', short: 'kein Angriff' });
    out.push({ good: false, text: 'Mehrere heilen nie gleichzeitig dieselbe Einheit', short: 'nicht doppelt' });
  }
  if (m.charge) {
    const { run_tiles, bonus_seconds } = m.charge;
    out.push({ good: true, text: `Ansturm: Nach ${run_tiles} Feldern Anlauf trifft der erste Stoß mit ${bonus_seconds} Sekunden Schaden extra`, short: 'Ansturm' });
  }
  for (const [percent, keys] of byPercent(m.damage_vs_percent)) {
    const names = keys.map((k) => TARGET_NAMES[k as MatchupTarget]);
    out.push({ good: percent > 0, text: `${signed(percent)} Schaden gegen ${joinWords(names.map((n) => n.text))}`, short: names.map((n) => n.short).join(', ') });
  }
  for (const [percent, keys] of byPercent(m.damage_from_percent)) {
    const names = keys.map((k) => SOURCE_NAMES[k] ?? k);
    out.push({ good: percent < 0, text: `${signed(percent)} Schaden durch ${joinWords(names)}`, short: names.join(', ') });
  }
  return [...out.filter((t) => t.good), ...out.filter((t) => !t.good)];
}
