import type { BuildingCategory, CommonBuildingConfig, FactionId, GameConfig, TargetPriority } from '../types/gameConfig';
import type {
  BattleBuilding,
  BattleHeroStats,
  BattleResult,
  BattleState,
  BattleStateUpdate,
  BattleUnit,
  UnitFacing,
  UnitVisualState,
} from '../types/combat';
import { effectValue, exclusiveBuilding } from './buildingEffects';
import { mod } from './factions';
import { damageFactorFrom, damageFactorVs, strikeSeconds } from './matchups';
import { footprintAim, footprintCenter } from './footprints';
import { chooseLeader, choosePatient, isPureHealer } from './healing';
import { lineIsFree, navOf, planStep, type Nav, type PathStep } from './pathing';
import { findUnitDefinition, getUnitCombatStats } from './units';

/**
 * Reine, deterministische Echtzeit-Kampfsimulation (Phase 3). Server-autoritativ:
 * der Server ruft initBattleState einmalig auf, dann pro Tick stepBattle und
 * deployUnit bei Deploy-Events. Keine Zahl ist hartcodiert — alles aus der
 * GameConfig (combat, pvp, buildings_*, units_*, factions). Plattformunabhängig.
 */

const EPS = 1e-6;

function dist(ax: number, ay: number, bx: number, by: number): number {
  const dx = ax - bx;
  const dy = ay - by;
  return Math.sqrt(dx * dx + dy * dy);
}

/**
 * Zielpunkt einer Einheit an (x,y) auf einem Gebäude: der nächste Punkt des
 * Rechtecks der Kachelmitten seiner Grundfläche (footprints.ts). Ein Gebäude ist
 * damit eine FLÄCHE, keine Ursprungskachel: Einheiten greifen an der ihnen
 * zugewandten Kante an, statt quer durch die (mittig auf dem Footprint
 * gezeichnete) Grundfläche zur hinteren Ecke (gx+0.5, gy+0.5) zu laufen.
 * Für 1×1 (Mauern) ist der Punkt exakt (gx+0.5, gy+0.5). Deterministisch, rein geometrisch.
 */
function buildingAimPoint(b: BattleBuilding, x: number, y: number): { x: number; y: number } {
  return footprintAim(b.building_type, b.gx, b.gy, x, y);
}

/** Abstand (Tiles) von (x,y) zur Grundfläche eines Gebäudes (siehe buildingAimPoint). */
function distToBuilding(x: number, y: number, b: BattleBuilding): number {
  const p = buildingAimPoint(b, x, y);
  return dist(x, y, p.x, p.y);
}

// --- Gebäude-Kategorie aus Config ableiten (Roadmap P5) ----------------------

function getBuildingCategory(config: GameConfig, buildingType: string): BuildingCategory {
  const cats = config.unit_target_priorities?.building_categories;
  if (!cats) return 'other';
  if (cats.defense.includes(buildingType)) return 'defense';
  if (cats.resource.includes(buildingType)) return 'resource';
  if (cats.wall.includes(buildingType)) return 'wall';
  return 'other';
}

/** Ziel-Priorität einer Einheit aus der Config lesen. */
function getTargetPriority(config: GameConfig, unitType: string): TargetPriority {
  const prio = config.unit_target_priorities?.unit_priorities?.[unitType];
  if (prio === 'defense' || prio === 'resource' || prio === 'wall') return prio;
  return 'nearest';
}

// --- Gebäude-Werte aus der Config ableiten -----------------------------------

function commonBuildingDef(config: GameConfig, type: string): CommonBuildingConfig | null {
  const def = config.buildings_common[type];
  return def && typeof def === 'object' ? (def as CommonBuildingConfig) : null;
}

/** base_hp / Verteidigungswerte eines Gebäudetyps (gemeinsam ODER exklusiv). */
function buildingBaseStats(
  config: GameConfig,
  type: string,
  faction: FactionId,
): { base_hp: number | null; base_dps: number; range: number; is_defense: boolean } {
  const common = commonBuildingDef(config, type);
  if (common) {
    const dps = common.base_damage_per_second ?? 0;
    return {
      base_hp: typeof common.base_hp === 'number' ? common.base_hp : null,
      base_dps: dps,
      range: common.range_tiles ?? 0,
      is_defense: dps > 0,
    };
  }
  const ex = exclusiveBuilding(config, faction, type);
  if (ex) {
    return {
      base_hp: typeof ex.base_hp === 'number' ? ex.base_hp : null,
      base_dps: 0,
      range: 0,
      is_defense: false,
    };
  }
  return { base_hp: null, base_dps: 0, range: 0, is_defense: false };
}

function hpFallback(config: GameConfig, type: string): number {
  const map = config.combat.building_hp;
  const v = map[type];
  if (typeof v === 'number') return v;
  const def = map.default;
  return typeof def === 'number' ? def : 0;
}

/** Maximal-HP eines Gebäudes auf seiner Stufe inkl. Fraktions-Modifikatoren. */
function buildingMaxHp(
  config: GameConfig,
  type: string,
  level: number,
  faction: FactionId,
): number {
  const stats = buildingBaseStats(config, type, faction);
  const base = stats.base_hp ?? hpFallback(config, type);
  // Eigenes HP-Wachstum des Typs (Mauer: 30 %), sonst der allgemeine Wert.
  const growth =
    commonBuildingDef(config, type)?.hp_growth_per_level_percent ??
    config.combat.building_hp_growth_per_level_percent;
  const lvl = Math.max(1, level);
  let hp = base * Math.pow(1 + growth / 100, lvl - 1);

  const m = config.factions[faction].modifiers;
  hp *= mod(m, 'building_hp_multiplier');
  if (type === 'wall') hp *= mod(m, 'wall_hp_multiplier');
  return Math.max(1, Math.round(hp));
}

function buildingDps(config: GameConfig, type: string, level: number, faction: FactionId): number {
  const stats = buildingBaseStats(config, type, faction);
  if (stats.base_dps <= 0) return 0;
  const growth = config.combat.defense_dps_growth_per_level_percent;
  return stats.base_dps * Math.pow(1 + growth / 100, Math.max(1, level) - 1);
}

/** Umkreis-Wirkung eines Spezialgebäudes auf seiner Stufe (undefined = keine). */
function buildingAura(config: GameConfig, type: string, level: number, faction: FactionId): BattleBuilding['aura'] {
  const effect = exclusiveBuilding(config, faction, type)?.effect;
  if (effect?.kind !== 'slow_aura' && effect?.kind !== 'range_aura') return undefined;
  return {
    kind: effect.kind === 'slow_aura' ? 'slow' : 'range',
    radius: effect.radius_tiles,
    value: effectValue(effect, level),
    immune_units: effect.kind === 'slow_aura' ? effect.immune_units : [],
  };
}

// --- Initialisierung ---------------------------------------------------------

export interface DefenderBuildingInput {
  id: string;
  building_type: string;
  level: number;
  grid_x: number;
  grid_y: number;
}

export interface InitBattleParams {
  battleId: string;
  attackerId: string;
  attackerFaction: FactionId;
  defenderId: string | null;
  defenderFaction: FactionId;
  isBot: boolean;
  /** Verteidiger-Layout (nur Gebäude mit Stufe >= 1 zählen — Baustellen ignoriert). */
  defenderBuildings: DefenderBuildingInput[];
  /** Deploybare Angreifer-Armee (unit_type -> Anzahl). */
  army: Record<string, number>;
  /** Aus der Clan-Burg stationierte Verteidiger (unit_type -> Anzahl), optional. */
  defenderUnits?: Record<string, number>;
  /** Erforschte Truppen-Level des Angreifers (Roadmap P3; fehlt → Level 1 für alle). */
  attackerUnitLevels?: Record<string, number>;
  /** Einsatzbereiter Held des Angreifers (Roadmap P6); fehlt/null → kein Held im Kampf. */
  hero?: BattleHeroStats | null;
}

/** Spawn-Mittelpunkt der Verteidiger: Clan-Burg, sonst Gebäude-Schwerpunkt, sonst Grid-Mitte. */
function defenderSpawnCenter(buildings: BattleBuilding[]): { x: number; y: number } {
  const castle = buildings.find((b) => b.building_type === 'clan_castle');
  if (castle) return { x: castle.gx + 0.5, y: castle.gy + 0.5 };
  if (buildings.length > 0) {
    const sx = buildings.reduce((s, b) => s + b.gx + 0.5, 0) / buildings.length;
    const sy = buildings.reduce((s, b) => s + b.gy + 0.5, 0) / buildings.length;
    return { x: sx, y: sy };
  }
  return { x: 15, y: 15 };
}

/** Erzeugt die mobilen Verteidiger-Einheiten um den Spawn-Mittelpunkt (deterministisch). */
function spawnDefenders(
  config: GameConfig,
  defenderUnits: Record<string, number>,
  faction: FactionId,
  center: { x: number; y: number },
): BattleUnit[] {
  const out: BattleUnit[] = [];
  let i = 0;
  for (const [type, qty] of Object.entries(defenderUnits)) {
    const stats = getUnitCombatStats(config, type, faction);
    if (!stats || qty <= 0) continue;
    for (let k = 0; k < qty; k++) {
      const angle = i * 2.399963; // goldener Winkel → gleichmäßige Streuung
      const r = 0.6 + 0.22 * Math.floor(i / 8);
      out.push({
        id: `d${i}`,
        unit_type: type,
        side: 'defender',
        x: center.x + Math.cos(angle) * r,
        y: center.y + Math.sin(angle) * r,
        hp: Math.round(stats.hp),
        max_hp: Math.round(stats.hp),
        dps: stats.dps,
        hps: stats.hps,
        range: stats.range,
        speed: stats.speed,
        splash: stats.splash,
        target_id: null,
        alive: true,
        target_priority: 'nearest',
      });
      i++;
    }
  }
  return out;
}

export function initBattleState(config: GameConfig, p: InitBattleParams): BattleState {
  const buildings: BattleBuilding[] = [];
  for (const b of p.defenderBuildings) {
    if (b.level < 1) continue; // im Bau: zählt nicht zur Verteidigung/Zerstörung
    const maxHp = buildingMaxHp(config, b.building_type, b.level, p.defenderFaction);
    const stats = buildingBaseStats(config, b.building_type, p.defenderFaction);
    const aura = buildingAura(config, b.building_type, b.level, p.defenderFaction);
    buildings.push({
      id: b.id,
      building_type: b.building_type,
      level: b.level,
      gx: b.grid_x,
      gy: b.grid_y,
      hp: maxHp,
      max_hp: maxHp,
      is_defense: stats.is_defense,
      category: getBuildingCategory(config, b.building_type),
      dps: buildingDps(config, b.building_type, b.level, p.defenderFaction),
      range: stats.range,
      alive: true,
      ...(aura ? { aura } : {}),
    });
  }

  // Mauern zählen nicht zur Zerstörung (Entscheidung 2026-12-23).
  const totalHp = buildings.reduce((s, b) => (isNoWall(b) ? s + b.max_hp : s), 0);
  const defenders = p.defenderUnits
    ? spawnDefenders(config, p.defenderUnits, p.defenderFaction, defenderSpawnCenter(buildings))
    : [];

  // Reserve = deploybare Armee; einsatzbereiter Held kommt als 1 zusätzliche
  // Einheit hinzu (eigener Schlüssel, wird beim Deploy aus state.hero aufgelöst).
  const hero = p.hero ?? null;
  const reserve: Record<string, number> = { ...p.army };
  if (hero) reserve[hero.unit_type] = (reserve[hero.unit_type] ?? 0) + 1;

  return {
    battle_id: p.battleId,
    mode: 'solo',
    attacker_id: p.attackerId,
    attacker_faction: p.attackerFaction,
    defender_id: p.defenderId,
    defender_faction: p.defenderFaction,
    is_bot: p.isBot,
    units: [],
    defenders,
    buildings,
    reserve,
    attacker_unit_levels: { ...p.attackerUnitLevels },
    hero,
    total_building_hp: totalHp,
    destroyed_building_hp: 0,
    destruction_pct: 0,
    elapsed_seconds: 0,
    duration_seconds: config.pvp.match_duration_seconds,
    wall_breach_weight: config.combat.wall_breach_weight,
    finished: false,
    result: null,
  };
}

// --- Deploy ------------------------------------------------------------------

let unitCounterFallback = 0;

export interface DeployResult {
  ok: boolean;
  reason?: string;
  unit?: BattleUnit;
}

/** Setzt eine Einheit der Reserve aufs Feld. Verbraucht 1 aus reserve[unit_type]. */
export function deployUnit(
  config: GameConfig,
  state: BattleState,
  input: { unit_type: string; x: number; y: number },
  makeId: () => string = () => `u${Date.now()}_${(unitCounterFallback += 1)}`,
): DeployResult {
  if (state.finished) return { ok: false, reason: 'Kampf beendet' };
  const remaining = state.reserve[input.unit_type] ?? 0;
  if (remaining <= 0) return { ok: false, reason: 'Keine Einheit dieses Typs mehr verfügbar' };

  // Held (Roadmap P6): eigene Stats aus state.hero statt aus der units-Config.
  let stats: { hp: number; dps: number; hps: number; range: number; speed: number; splash: boolean };
  if (state.hero && input.unit_type === state.hero.unit_type) {
    const h = state.hero;
    stats = { hp: h.hp, dps: h.dps, hps: h.hps, range: h.range, speed: h.speed, splash: h.splash };
  } else {
    const unitLevel = state.attacker_unit_levels?.[input.unit_type] ?? 1;
    const s = getUnitCombatStats(config, input.unit_type, state.attacker_faction, unitLevel);
    if (!s) return { ok: false, reason: 'Unbekannte Einheit' };
    stats = s;
  }

  const unit: BattleUnit = {
    id: makeId(),
    unit_type: input.unit_type,
    side: 'attacker',
    wall_dps: stats.dps * damageFactorVs(config, input.unit_type, 'wall'),
    x: input.x,
    y: input.y,
    hp: Math.round(stats.hp),
    max_hp: Math.round(stats.hp),
    dps: stats.dps,
    hps: stats.hps,
    range: stats.range,
    speed: stats.speed,
    splash: stats.splash,
    target_id: null,
    alive: true,
    target_priority: getTargetPriority(config, input.unit_type),
    waypoint: null,
  };
  state.units.push(unit);
  state.reserve[input.unit_type] = remaining - 1;
  return { ok: true, unit };
}

// --- Simulation pro Tick -----------------------------------------------------

function nearestBuilding(state: BattleState, x: number, y: number): BattleBuilding | null {
  let best: BattleBuilding | null = null;
  let bestD = Infinity;
  for (const b of state.buildings) {
    if (!b.alive) continue;
    const d = distToBuilding(x, y, b);
    if (d < bestD) {
      bestD = d;
      best = b;
    }
  }
  return best;
}

function nearestInList(
  list: BattleUnit[],
  x: number,
  y: number,
  maxRange: number,
): BattleUnit | null {
  let best: BattleUnit | null = null;
  let bestD = Infinity;
  for (const u of list) {
    if (!u.alive) continue;
    const d = dist(x, y, u.x, u.y);
    if (d <= maxRange + 0.5 && d < bestD) {
      bestD = d;
      best = u;
    }
  }
  return best;
}

/** Nächste lebende Angreifer-Einheit (für Verteidigungsgebäude + Verteidiger-Einheiten). */
function nearestUnit(state: BattleState, x: number, y: number, maxRange: number): BattleUnit | null {
  return nearestInList(state.units, x, y, maxRange);
}

/**
 * Nächste lebende Angreifer-Einheit in Reichweite eines Verteidigungsgebäudes,
 * gemessen ab dessen GRUNDFLÄCHE (wie die Angreifer zum Gebäude messen). So gilt
 * für jede Seite dasselbe: eine Einheit mit Reichweite R wird von einem Gebäude
 * mit Reichweite D getroffen, wenn R <= D + 0.5 — unabhängig davon, ob sie von
 * vorn oder hinten angreift (früher ab der Ursprungskachel gemessen).
 */
function nearestUnitInBuildingRange(state: BattleState, b: BattleBuilding, range: number): BattleUnit | null {
  let best: BattleUnit | null = null;
  let bestD = Infinity;
  for (const u of state.units) {
    if (!u.alive) continue;
    const d = distToBuilding(u.x, u.y, b);
    if (d <= range + 0.5 && d < bestD) {
      bestD = d;
      best = u;
    }
  }
  return best;
}

/** Stehende Gebäude mit Umkreis-Wirkung dieser Art (fast immer leer). */
function liveAuras(state: BattleState, kind: 'slow' | 'range'): BattleBuilding[] {
  return state.buildings.filter((b) => b.alive && b.aura?.kind === kind);
}

/** Stärkste Umkreis-Wirkung an (x,y) — mehrere Gebäude addieren sich nicht. */
function strongestAura(auras: BattleBuilding[], x: number, y: number, unitType?: string): number {
  let best = 0;
  for (const b of auras) {
    const aura = b.aura;
    if (!aura || aura.value <= best || (unitType && aura.immune_units.includes(unitType))) continue;
    if (distToBuilding(x, y, b) <= aura.radius) best = aura.value;
  }
  return best;
}

/** Nächster lebender Clan-Burg-Verteidiger in Reichweite (für Angreifer-Zielwahl). */
function nearestDefender(state: BattleState, x: number, y: number, maxRange: number): BattleUnit | null {
  return nearestInList(state.defenders, x, y, maxRange);
}

/** Zählt den gelaufenen Weg für den Ansturm mit (verbraucht ihn: strikeSeconds). */
function addRun(u: BattleUnit, tiles: number): void {
  u.run_tiles = (u.run_tiles ?? 0) + tiles;
}

/** Bewegt eine Einheit Richtung (tx,ty); greift an, sobald in Reichweite. Liefert true bei Angriff. */
function moveAndStrike(u: BattleUnit, tx: number, ty: number, dt: number): boolean {
  const d = dist(u.x, u.y, tx, ty);
  // EPS-Toleranz: ohne sie bleibt eine Einheit, die exakt auf Reichweite heranrückt,
  // durch Float-Rundung dauerhaft minimal "außer Reichweite" (d ≈ range + 1e-15) hängen
  // und greift nie an. Mit + EPS gilt sie als in Reichweite und schlägt zu.
  if (d > u.range + EPS) {
    const step = u.speed * dt;
    addRun(u, Math.min(step, d - u.range));
    if (step >= d - u.range) {
      const ratio = (d - u.range) / (d || 1);
      u.x += (tx - u.x) * ratio;
      u.y += (ty - u.y) * ratio;
    } else {
      u.x += ((tx - u.x) / (d || 1)) * step;
      u.y += ((ty - u.y) / (d || 1)) * step;
    }
    return false;
  }
  return true;
}

/** Wendet Schaden auf eine Einheit an und markiert sie ggf. als gefallen. */
function damageUnit(u: BattleUnit, amount: number): void {
  if (!u.alive) return;
  u.hp -= amount;
  if (u.hp <= EPS) {
    u.hp = 0;
    u.alive = false;
  }
}

function damageBuilding(b: BattleBuilding, amount: number): void {
  if (!b.alive) return;
  b.hp -= Math.min(b.hp, amount);
  if (b.hp <= EPS) {
    b.hp = 0;
    b.alive = false;
  }
}

// --- Zielwahl und Weg ---------------------------------------------------------
// Ziel ist das am schnellsten erreichbare Gebäude, Mauern sind nur Hindernis: Einheiten
// laufen durch Lücken und außen herum und schlagen eine Mauer nur ein, wenn es keinen
// offenen Weg gibt oder der Umweg länger dauert als der Durchbruch (pathing.ts).

/** Nächstes lebendes Gebäude, das ein Prädikat erfüllt (Distanz zur Grundfläche). */
function nearestWhere(
  state: BattleState,
  x: number,
  y: number,
  pred: (b: BattleBuilding) => boolean,
): BattleBuilding | null {
  let best: BattleBuilding | null = null;
  let bestD = Infinity;
  for (const b of state.buildings) {
    if (!b.alive || !pred(b)) continue;
    const d = distToBuilding(x, y, b);
    if (d < bestD) {
      bestD = d;
      best = b;
    }
  }
  return best;
}

const isNoWall = (b: BattleBuilding): boolean => b.category !== 'wall';

/**
 * Nächster Schritt eines Angreifers: Gebäude angreifen/ansteuern oder zu einem Wegpunkt
 * laufen. Bevorzugt die Zielart der Einheit (P5), sonst jedes Gebäude außer Mauern.
 * Mauern sind nur dann selbst Ziel, wenn die Einheit darauf aus ist (Rammbock). Stehen
 * nur noch Mauern, ist der Kampf vorbei.
 */
function nextStep(state: BattleState, nav: Nav, u: BattleUnit, speed: number): PathStep | null {
  const want = u.target_priority;
  if (want === 'wall') {
    const wall = nearestWhere(state, u.x, u.y, (b) => b.category === 'wall') ?? nearestBuilding(state, u.x, u.y);
    return wall && { target: wall };
  }
  if (want === 'defense' || want === 'resource') {
    const wanted = (b: BattleBuilding): boolean => b.category === want;
    const near = nearestWhere(state, u.x, u.y, wanted);
    if (near) return planStep(state, nav, u, near, want, wanted, speed) ?? { target: near };
  }
  const near = nearestWhere(state, u.x, u.y, isNoWall);
  return near && (planStep(state, nav, u, near, 'any', isNoWall, speed) ?? { target: near });
}

/**
 * Bewegt die Einheit auf ein Zielgebäude (oder eine Mauer im Weg) zu und schlägt es
 * in Reichweite (inkl. Splash).
 */
function attackMoveBuilding(
  config: GameConfig,
  state: BattleState,
  u: BattleUnit,
  target: BattleBuilding,
  dt: number,
): void {
  u.target_id = target.id;
  u.waypoint = null;
  // Nächster Punkt der Grundfläche: auf einem konvexen Rechteck bleibt er auf dem
  // geraden Weg dorthin derselbe → die Einheit läuft gerade an die Kante.
  const aim = buildingAimPoint(target, u.x, u.y);
  const tx = aim.x;
  const ty = aim.y;
  const d = dist(u.x, u.y, tx, ty);
  if (d > u.range + EPS) {
    // Auf das Ziel zubewegen. (+ EPS: sonst bleibt die Einheit durch Float-Rundung
    // exakt auf Reichweite hängen und greift nie an — siehe moveAndStrike.)
    const step = u.speed * dt;
    addRun(u, Math.min(step, d - u.range));
    if (step >= d - u.range) {
      const ratio = (d - u.range) / (d || 1);
      u.x += (tx - u.x) * ratio;
      u.y += (ty - u.y) * ratio;
    } else {
      u.x += ((tx - u.x) / (d || 1)) * step;
      u.y += ((ty - u.y) / (d || 1)) * step;
    }
  } else if (u.dps > 0) {
    damageBuilding(target, u.dps * strikeSeconds(config, u.unit_type, u, dt) * damageFactorVs(config, u.unit_type, target.category));
    if (u.splash) {
      const r = config.combat.splash_radius_tiles;
      for (const b of state.buildings) {
        if (!b.alive || b.id === target.id) continue;
        if (distToBuilding(tx, ty, b) <= r) {
          damageBuilding(b, u.dps * dt * 0.5 * damageFactorVs(config, u.unit_type, b.category));
        }
      }
    }
  }
}

/** Läuft zu einem Wegpunkt (kein Angriff). Er bleibt fest, bis er erreicht ist (kein Zappeln). */
function walkTo(u: BattleUnit, p: { x: number; y: number }, dt: number): void {
  u.target_id = null;
  const d = dist(u.x, u.y, p.x, p.y);
  const step = u.speed * dt;
  addRun(u, Math.min(step, d));
  if (step >= d) {
    u.x = p.x;
    u.y = p.y;
    u.waypoint = null;
    return;
  }
  u.x += ((p.x - u.x) / d) * step;
  u.y += ((p.y - u.y) / d) * step;
}

const hpShare = (u: BattleUnit): number => u.hp / u.max_hp;

/** Heilt den am schwersten Verletzten in Reichweite. `healed` = in diesem Tick schon versorgt. */
function healAlly(config: GameConfig, u: BattleUnit, allies: BattleUnit[], healed: Set<BattleUnit>, dt: number): void {
  const ally = choosePatient(config, u, allies, hpShare, healed);
  if (ally) {
    healed.add(ally);
    ally.hp = Math.min(ally.max_hp, ally.hp + u.hps * dt);
  }
  if (isPureHealer(u)) u.target_id = ally ? ally.id : null; // für Animation und Lichtstrahl
}

/**
 * Reine Heilerin: folgt der Truppe mit etwas Abstand und geht nie allein auf ein Gebäude los.
 * Steht eine Mauer dazwischen, nimmt sie denselben Weg wie die Truppe oder wartet, bis eine
 * Bresche da ist. `nav` fehlt bei Verteidigern: Sie laufen wie alle Verteidiger geradeaus.
 */
function followTroop(config: GameConfig, state: BattleState, u: BattleUnit, allies: BattleUnit[], dt: number, nav?: Nav, speed = u.speed): void {
  const leader = chooseLeader(config, u, allies, hpShare);
  if (!leader) {
    u.follow = u.waypoint = null;
    return;
  }
  const d = dist(u.x, u.y, leader.x, leader.y);
  const rest = d - config.combat.healer_follow.distance_tiles;
  if (rest <= EPS || !nav || lineIsFree(nav, u.x, u.y, leader.x, leader.y)) {
    u.waypoint = null;
    u.follow = { x: leader.x, y: leader.y, moving: rest > EPS };
    if (rest <= EPS) return;
    const step = Math.min(u.speed * dt, rest);
    u.x += ((leader.x - u.x) / d) * step;
    u.y += ((leader.y - u.y) / d) * step;
    return;
  }
  if (!u.waypoint || u.waypoint.version !== nav.version) {
    const next = nextStep(state, nav, { ...u, target_priority: leader.target_priority }, speed);
    u.waypoint = next && 'via' in next ? { ...next.via, version: nav.version } : null;
  }
  const p = u.waypoint;
  u.follow = { x: (p ?? leader).x, y: (p ?? leader).y, moving: p !== null };
  if (p) walkTo(u, p, dt);
}

/** Ein Simulationsschritt um dt Sekunden. Mutiert und liefert den State zurück. */
export function stepBattle(config: GameConfig, state: BattleState, dt: number): BattleState {
  if (state.finished) return state;
  state.elapsed_seconds += dt;

  // Stehende Mauern einmal pro Tick: Was in diesem Tick fällt, ist erst im nächsten offen.
  const nav = navOf(state);

  // Kanalschleuse: Angreifer im Umkreis sind für diesen Tick langsamer (danach wieder normal).
  const slowAuras = liveAuras(state, 'slow');
  const slowed = new Map<BattleUnit, number>();
  if (slowAuras.length > 0) {
    for (const u of state.units) {
      const slow = u.alive ? strongestAura(slowAuras, u.x, u.y, u.unit_type) : 0;
      if (slow <= 0) continue;
      slowed.set(u, u.speed);
      u.speed *= 1 - slow / 100;
    }
  }

  // 1) Einheiten: Ziel wählen, bewegen, angreifen / heilen.
  const healed = new Set<BattleUnit>();
  for (const u of state.units) {
    if (!u.alive) continue;

    if (u.hps > 0) healAlly(config, u, state.units, healed, dt);
    if (isPureHealer(u)) {
      followTroop(config, state, u, state.units, dt, nav, slowed.get(u) ?? u.speed);
      continue;
    }

    // Clan-Burg-Verteidiger zuerst: kämpfende Einheiten greifen einen nahen
    // Verteidiger an, bevor sie sich um Gebäude kümmern (CoC-artig).
    if (u.dps > 0) {
      const foe = nearestDefender(state, u.x, u.y, config.combat.defender_aggro_radius_tiles);
      if (foe) {
        u.target_id = foe.id;
        if (moveAndStrike(u, foe.x, foe.y, dt)) {
          const hit = u.dps * strikeSeconds(config, u.unit_type, u, dt) * damageFactorVs(config, u.unit_type, 'unit');
          damageUnit(foe, hit);
          if (u.splash) {
            const r = config.combat.splash_radius_tiles;
            for (const o of state.defenders) {
              if (!o.alive || o.id === foe.id) continue;
              if (dist(foe.x, foe.y, o.x, o.y) <= r) damageUnit(o, hit * 0.5);
            }
          }
        }
        continue; // dieser Tick galt dem Verteidiger
      }
    }

    // Unterwegs zu einem Wegpunkt? Weiterlaufen, solange sich an den Mauern nichts geändert hat.
    if (u.waypoint && u.waypoint.version === nav.version) {
      walkTo(u, u.waypoint, dt);
      continue;
    }
    const next = nextStep(state, nav, u, slowed.get(u) ?? u.speed);
    if (!next) {
      u.target_id = null;
      u.waypoint = null;
    } else if ('target' in next) {
      attackMoveBuilding(config, state, u, next.target, dt);
    } else {
      u.waypoint = { ...next.via, version: nav.version };
      walkTo(u, u.waypoint, dt);
    }
  }

  for (const [u, speed] of slowed) u.speed = speed;

  // 1b) Clan-Burg-Verteidiger: nächsten Angreifer verfolgen, heilen, angreifen.
  for (const d of state.defenders) {
    if (!d.alive) continue;

    if (d.hps > 0) healAlly(config, d, state.defenders, healed, dt);
    if (isPureHealer(d)) {
      followTroop(config, state, d, state.defenders, dt);
      continue;
    }

    const foe = nearestUnit(state, d.x, d.y, Infinity);
    if (!foe) {
      d.target_id = null;
      continue; // keine Angreifer auf dem Feld → abwarten
    }
    d.target_id = foe.id;
    if (moveAndStrike(d, foe.x, foe.y, dt) && d.dps > 0) {
      const hit = d.dps * strikeSeconds(config, d.unit_type, d, dt) * damageFactorVs(config, d.unit_type, 'unit');
      damageUnit(foe, hit);
      if (d.splash) {
        const r = config.combat.splash_radius_tiles;
        for (const o of state.units) {
          if (!o.alive || o.id === foe.id) continue;
          if (dist(foe.x, foe.y, o.x, o.y) <= r) damageUnit(o, hit * 0.5);
        }
      }
    }
  }

  // 2) Verteidigungsgebäude feuern auf die nächste Einheit in Reichweite.
  const rangeAuras = liveAuras(state, 'range');
  for (const b of state.buildings) {
    if (!b.alive || !b.is_defense || b.dps <= 0) continue;
    const c = rangeAuras.length > 0 ? footprintCenter(b.building_type, b.gx, b.gy) : null;
    const u = nearestUnitInBuildingRange(state, b, b.range + (c ? strongestAura(rangeAuras, c[0], c[1]) : 0));
    if (u) {
      b.target_id = u.id;
      damageUnit(u, b.dps * dt * damageFactorFrom(config, u.unit_type, b.building_type));
    } else delete b.target_id;
  }

  // 3) Zerstörungs-Prozent aus dem Gebäude-Wahrheitszustand ableiten. Bewusst NICHT
  //    aus einem Schadens-Akkumulator (der durch Float-Summierung minimal driftet und
  //    eine volle Zerstörung als 99 % statt 100 % anzeigte): zerstörte Gebäude haben
  //    hp=0 und tragen damit exakt ihre max_hp bei → komplette Zerstörung = genau 100 %.
  //    Mauern zählen nicht mit.
  let destroyed = 0;
  for (const b of state.buildings) if (isNoWall(b)) destroyed += b.max_hp - b.hp;
  state.destroyed_building_hp = destroyed;
  state.destruction_pct =
    state.total_building_hp > 0
      ? Math.floor((Math.min(destroyed, state.total_building_hp) / state.total_building_hp) * 100)
      : 100;

  maybeFinish(config, state);
  return state;
}

function townHallDestroyed(state: BattleState): boolean {
  const th = state.buildings.find((b) => b.building_type === 'town_hall');
  return th ? !th.alive : false;
}

/** Alle Gebäude gefallen? Stehende Mauern halten den Kampf nicht auf. */
function allBuildingsDestroyed(state: BattleState): boolean {
  return state.buildings.every((b) => !b.alive || !isNoWall(b));
}

/** Kann niemand mehr angreifen? Reine Heilerinnen zählen nicht: Allein stünden sie nur bis zum Zeitende herum. */
function noOffenseLeft(config: GameConfig, state: BattleState): boolean {
  const fights = (unitType: string): boolean => {
    const def = findUnitDefinition(config, unitType, state.attacker_faction);
    return !def || !isPureHealer({ dps: def.damage_per_second, hps: def.heal_per_second });
  };
  const liveUnits = state.units.some((u) => u.alive && !isPureHealer(u));
  const reserveLeft = Object.entries(state.reserve).some(([unitType, n]) => n > 0 && fights(unitType));
  return !liveUnits && !reserveLeft;
}

/** Setzt finished/result, wenn eine Endbedingung erfüllt ist. */
export function maybeFinish(config: GameConfig, state: BattleState): void {
  if (state.finished) return;
  const timeUp = state.elapsed_seconds >= state.duration_seconds;
  const wiped = allBuildingsDestroyed(state) || state.total_building_hp === 0;
  const stuck = noOffenseLeft(config, state) && state.units.length > 0;

  if (wiped || timeUp || stuck) {
    state.finished = true;
    state.result = determineResult(config, state);
  }
}

/** Ergebnis aus Zerstörungs-Prozent (asymmetrisches Solo-PvP). */
export function determineResult(config: GameConfig, state: BattleState): BattleResult {
  const threshold = config.pvp.win_destruction_threshold_pct;
  if (state.destruction_pct >= threshold || townHallDestroyed(state)) {
    return 'attacker_win';
  }
  return 'defender_win';
}

// --- Loot & Trophäen ---------------------------------------------------------

export function computeLoot(
  config: GameConfig,
  defenderWood: number,
  defenderStone: number,
): { wood: number; stone: number } {
  const l = config.pvp.loot_on_victory;
  return {
    wood: Math.floor(defenderWood * (l.wood_percentage / 100)),
    stone: Math.floor(defenderStone * (l.stone_percentage / 100)),
  };
}

/**
 * Trophäen-Delta für den Angreifer (Elo-ähnlich, Abschnitt 8). diff =
 * Verteidiger - Angreifer (positiv: Gegner stärker). Geklemmt auf die in der
 * Config definierten min/max-Grenzen.
 */
export function computeTrophyDelta(
  config: GameConfig,
  result: BattleResult,
  attackerTrophies: number,
  defenderTrophies: number,
): number {
  if (result === 'draw') return 0;
  const t = config.pvp.trophy_change;
  const diff = defenderTrophies - attackerTrophies;
  const ratio = Math.max(-1, Math.min(1, diff / t.diff_scale_trophies));

  if (result === 'attacker_win') {
    const delta = ratio >= 0
      ? t.win_base + ratio * (t.win_max - t.win_base)
      : t.win_base + ratio * (t.win_base - t.win_min);
    return Math.round(delta);
  }
  // Niederlage: Magnitude zwischen loss_min (vs. Stärkere) und loss_max (vs. Schwächere).
  const baseMag = Math.abs(t.loss_base);
  const mag = ratio >= 0
    ? baseMag - ratio * (baseMag - t.loss_min_magnitude)
    : baseMag + -ratio * (t.loss_max_magnitude - baseMag);
  return -Math.round(mag);
}

/** Trophäen-Delta für den Verteidiger (gegenläufig, ohne unter 0 zu fallen). */
export function defenderTrophyDelta(attackerDelta: number, defenderTrophies: number): number {
  if (attackerDelta > 0) {
    // Angreifer gewann -> Verteidiger verliert (gespiegelt, aber gedämpft).
    return -Math.min(defenderTrophies, Math.round(attackerDelta * 0.75));
  }
  if (attackerDelta < 0) {
    // Angreifer verlor -> Verteidiger gewinnt etwas.
    return Math.round(-attackerDelta * 0.5);
  }
  return 0;
}

// --- Anim-Zustand + Blickrichtung (rein visuell, für die Client-Sprite-Wahl) --
// Deterministisch aus dem BESTEHENDEN Kampf-State abgeleitet (Ziel, Position,
// Reichweite, Wegpunkt) — KEINE neue Kampf-Logik, keine State-Historie.
// Läuft im selben Tick wie toStateUpdate und spiegelt das Verhalten dieses Ticks.

/** Ruhende Einheit blickt zur Kamera (vorn-rechts). */
const DEFAULT_FACING: UnitFacing = 'az315';

/**
 * Quantisiert einen Grid-Bewegungsvektor auf die 4 vorhandenen Sprite-Facings.
 * Iso-Konvention (render.ts/gridToScreen): dominante
 * Achse gewinnt; +x→az315, -x→az225, +y→az45, -y→az135. Achsen-Gleichstand →
 * x-Achse (stabil/deterministisch, keine Set-Iteration).
 */
function quantizeFacing(dx: number, dy: number): UnitFacing {
  if (Math.abs(dx) >= Math.abs(dy)) return dx >= 0 ? 'az315' : 'az225';
  return dy >= 0 ? 'az45' : 'az135';
}

/**
 * Weltposition des aktuell anvisierten Ziels (lebendes Gebäude ODER Einheit), sonst
 * null. Gebäude: derselbe Zielpunkt wie in der Simulation (nächster Punkt der
 * Grundfläche) → Blick zur zugewandten Kante, Reichweite exakt wie attackMoveBuilding.
 */
function targetPos(state: BattleState, u: BattleUnit): { x: number; y: number } | null {
  if (!u.target_id) return null;
  const b = state.buildings.find((o) => o.id === u.target_id);
  if (b) return b.alive ? buildingAimPoint(b, u.x, u.y) : null;
  for (const list of [state.units, state.defenders]) {
    const eu = list.find((o) => o.id === u.target_id);
    if (eu) return eu.alive ? { x: eu.x, y: eu.y } : null;
  }
  return null;
}

/**
 * Leitet Anim-Zustand + Blickrichtung einer Einheit ab. Greift sie ein Ziel in
 * Reichweite an → attack (Blick zum Ziel); läuft sie auf ein Ziel bzw. einen Wegpunkt
 * zu → walk (Blick in Laufrichtung); sonst idle (Default-Blick). Die
 * Reichweiten-Schwelle ist exakt die der Simulation (moveAndStrike/attackMove).
 * Reine Heilerinnen: `attack` heißt heilen (Blick zum Verletzten, target_id = Verletzter).
 */
export function deriveUnitVisual(
  state: BattleState,
  u: BattleUnit,
): { state: UnitVisualState; facing: UnitFacing; target_id?: string } {
  const tp = targetPos(state, u);
  if (isPureHealer(u)) {
    const look = u.follow?.moving ? u.follow : (tp ?? u.follow);
    const facing = look && dist(u.x, u.y, look.x, look.y) > EPS ? quantizeFacing(look.x - u.x, look.y - u.y) : DEFAULT_FACING;
    if (u.follow?.moving) return { state: 'walk', facing };
    return tp ? { state: 'attack', facing, target_id: u.target_id! } : { state: 'idle', facing };
  }
  if (tp) {
    const dx = tp.x - u.x;
    const dy = tp.y - u.y;
    const d = Math.sqrt(dx * dx + dy * dy);
    const facing = d > EPS ? quantizeFacing(dx, dy) : DEFAULT_FACING;
    return d <= u.range + EPS ? { state: 'attack', facing, target_id: u.target_id! } : { state: 'walk', facing };
  }
  // Kein Ziel in Reichweite, aber unterwegs zu einem Wegpunkt → Blick in Laufrichtung.
  if (u.waypoint) return { state: 'walk', facing: quantizeFacing(u.waypoint.x - u.x, u.waypoint.y - u.y) };
  // ANTI-FLACKER: In dem Tick, in dem die Einheit ihr Ziel ZERSTÖRT (target_id
  // zeigt kurz auf ein totes Gebäude) oder frisch deployt ist (noch kein Ziel),
  // liefert targetPos null. Ohne diesen Fallback blitzte die Einheit für genau
  // einen Frame auf idle+Default-Blick (az315) auf — eine feuernde Einheit
  // (Rücken) sprang sichtbar auf die lockere Vorderansicht, während die
  // Schadenszahl lief. Die Einheit steuert aber im nächsten Tick sofort das
  // nächste Ziel an; das nehmen wir hier visuell vorweg (attack, wenn
  // es schon in Reichweite ist, sonst walk). Rein visuell, deterministisch aus
  // dem State — keine neue Kampf-Logik (die echte Zielwahl trifft stepBattle).
  const next = u.side === 'attacker' ? nextStep(state, navOf(state), u, u.speed) : null;
  if (next) {
    const nb = 'target' in next ? next.target : null;
    const aim = 'target' in next ? buildingAimPoint(next.target, u.x, u.y) : next.via;
    const dx = aim.x - u.x;
    const dy = aim.y - u.y;
    const d = Math.sqrt(dx * dx + dy * dy);
    const facing = d > EPS ? quantizeFacing(dx, dy) : DEFAULT_FACING;
    // Ziel mitmelden: Sonst flöge der Pfeil noch zur Ruine, während der Schütze schon weiterschaut.
    return nb && d <= u.range + EPS ? { state: 'attack', facing, target_id: nb.id } : { state: 'walk', facing };
  }
  // Wirklich nichts mehr anzusteuern (keine lebenden Gebäude) → Ruhehaltung.
  return { state: 'idle', facing: DEFAULT_FACING };
}

// --- Client-Übertragung ------------------------------------------------------

/** Kompakter State für battle:state_update (nur das, was der Client rendert). */
export function toStateUpdate(state: BattleState): BattleStateUpdate {
  const mapUnit = (u: BattleUnit) => {
    const vis = deriveUnitVisual(state, u);
    return {
      id: u.id,
      unit_type: u.unit_type,
      side: u.side,
      x: Math.round(u.x * 100) / 100,
      y: Math.round(u.y * 100) / 100,
      hp: Math.round(u.hp),
      max_hp: u.max_hp,
      state: vis.state,
      facing: vis.facing,
      ...(vis.target_id ? { target_id: vis.target_id } : {}),
    };
  };
  return {
    timer: Math.max(0, Math.ceil(state.duration_seconds - state.elapsed_seconds)),
    destruction_pct: state.destruction_pct,
    units: [
      ...state.units.filter((u) => u.alive).map(mapUnit),
      ...state.defenders.filter((u) => u.alive).map(mapUnit),
    ],
    buildings: state.buildings.map((b) => ({
      id: b.id,
      hp: Math.round(b.hp),
      max_hp: b.max_hp,
      alive: b.alive,
      ...(b.alive && b.target_id ? { target_id: b.target_id } : {}),
    })),
  };
}
