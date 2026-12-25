import React, { useEffect, useMemo, useRef } from 'react';
import { Skia, createPicture, type SkCanvas, type SkPaint, type SkPicture } from '@shopify/react-native-skia';
import { useDerivedValue, useSharedValue, type SharedValue } from 'react-native-reanimated';
import type { BattleBuilding, BattleSide, BattleStateUpdate, EffectsConfig } from '@village-wars/shared';
import { footprintAim, footprintCenter, gridToScreen, lerpColor, patientsOf, spreadUnits, wallConnectionAt, wallPiece, wallPredicate, type UnitShift } from '@village-wars/shared';
import { useAppStore } from '../store';
import { BuildingSprite } from './buildingSprite';
import { WallSprite } from './wallSprite';
import { useBuildingLevelSprites } from './humanBuildingAssets';
import { unitRoom, type UnitSheets } from './unitSheets';
import { weaponRange } from './buildingEffects';
import { idleTurn, weaponSeed } from './buildingFxMath';
import { box, drawShot, drawWeapon, sceneWeapon, stepGun, type Gun, type SceneWeapon } from './battleWeapons';
import { FALL_MS, drawBlow, drawFigure, drawMended, stepUnits, type SceneUnit, type Walker } from './battleUnits';
import { recordFrame } from './pictureRing';
import { JOLT_MS, drawCollapse, drawDebris, endBlast, makeBlast, useRuinLooks, wreckOf, type Blast, type Wreck } from './battleRuin';
import { LOOK_BOUNDS, LOOK_ORIGIN, recordLook, refreshLook, type LiveLook } from './liveLook';
import type { VillageAnim } from './villageAnim';
import { drawHpBar, type HpBar } from './hpBar';
import { RUIN_MS, rgba, spawnAt, type BattleFx, type Marks, type Rgba } from './effects/battleFx';

/**
 * KAMPF-SZENE: Gebäude, Mauern, Einheiten und Lebensbalken in EINEM Bild, das der
 * UI-Thread zeichnet.
 *
 * Jede unterschiedliche Optik (Typ bzw. Mauerteil + Stufe) wird einmal über
 * die normalen React-Bausteine aufgezeichnet und danach nur noch platziert; Fahnen,
 * Lichter, Rauch usw. bewegen sich einmal je Optik für alle gleichen Gebäude
 * (liveLook.tsx). Drehbare Waffen liegen einzeln dazwischen (battleWeapons.ts), die
 * Bewegungen der Einheiten stehen in battleUnits.ts. Pro Server-Meldung wandern bloß HP, Zustand und Einheiten-Positionen hinüber; React
 * baut dafür nichts neu. Wichtig: NICHT je Gebäude/Einheit einen eigenen
 * Reanimated-Wert in den Canvas hängen — Skia liest beim Aufbau jeden einzeln und
 * wartet dabei auf den UI-Thread (80 Gebäude = 2–3 s Stillstand, gemessen).
 */

/** Ein platziertes Gebäude; Bilder und Maße relativ zum Fußpunkt (x, y). */
interface SceneBuilding {
  id: string; x: number; y: number; depth: number; wall: boolean;
  /** Bilder in `looks`: Gebäude und, was über der drehbaren Waffe liegt (-1 = nichts). */
  look: number; over: number;
  weapon: SceneWeapon | null;
  wreck: Wreck;
  /** Bildfläche [x, y, w, h], beim Einsturz zerlegt. */
  area: [number, number, number, number];
  /** Oberkante des Lebensbalkens. */
  barY: number;
}
interface SceneLive { ratio: Record<string, number>; dead: Record<string, boolean>; units: SceneUnit[]; targets: Record<string, string> }
interface Scene { buildings: SceneBuilding[]; looks: LiveLook[] }
/** Gedächtnis der Szene auf dem UI-Thread (wird an Ort und Stelle geändert, löst kein Neuzeichnen aus). */
interface Memory { guns: Record<string, Gun>; walkers: Record<string, Walker>; blasts: Record<string, Blast>; bars: Record<string, HpBar>; ambient: number; ring: SkPicture[]; paint: SkPaint | null }

const EMPTY = createPicture(() => undefined, { width: 1, height: 1 });
/** Balkenbreite nach Grundfläche (Mauer, 2×2, 3×3, 4×4). */
const BAR_WIDTH = [24, 40, 50, 62] as const;
const BAR_OK = rgba('#4ade80');
const BAR_MID = rgba('#ffd24a');
const BAR_LOW = rgba('#ff5a5a');
const UNIT_OK = rgba('#7cdc5a');
const SHADOW = rgba('#00000044');
const DEFENDER_GLOW = rgba('#c0202055');
/** Gejubelt wird nur mit dem Gesicht zur Kamera. */
const CHEER = { az45: 'az45', az225: 'az45', az135: 'az315', az315: 'az315' } as const;

/** Farbe je Einheiten-Rolle (grobe Kategorie über das Präfix des Typs). */
function unitColor(type: string): string {
  if (type.includes('archer') || type.includes('thrower') || type.includes('catapult')) return '#ffd24a';
  if (type.includes('healer') || type.includes('smith')) return '#4ade80';
  if (type.includes('giant') || type.includes('knight')) return '#ff7b54';
  return '#7aa7ff';
}

function drawScene(
  canvas: SkCanvas, { buildings, looks }: Scene, ruins: Record<string, LiveLook>, live: SceneLive, mem: Memory, ambient: number | null, sheets: UnitSheets, marks: Marks,
  t: number, spawnFrom: number, spawnOver: number,
): void {
  'worklet';
  const { guns, walkers, blasts, bars } = mem;
  const paint = (mem.paint ??= Skia.Paint());
  paint.setAntiAlias(true);
  const color = (c: Rgba) => paint.setColor(Float32Array.of(c[0], c[1], c[2], c[3]));
  const circle = (x: number, y: number, r: number, c: Rgba) => {
    color(c);
    canvas.drawCircle(x, y, r, paint);
  };

  const drawBuilding = (b: SceneBuilding) => {
    const dead = live.dead[b.id] === true;
    // Zerstört: kurz rucken, einstürzen (nur wenn der Einsturz hier ausgelöst wurde), dann Ruine.
    const fell = marks.collapse[b.id];
    const age = !dead ? 0 : fell === undefined ? RUIN_MS : t - fell;
    const gun = b.weapon ? guns[b.id] : undefined;
    const drawLook = () => {
      canvas.translate(-LOOK_ORIGIN, -LOOK_ORIGIN);
      canvas.drawPicture(looks[b.look]!.picture);
      canvas.translate(LOOK_ORIGIN, LOOK_ORIGIN);
      if (b.weapon && gun) drawWeapon(canvas, b.weapon, gun, t, ambient);
      if (b.over < 0) return;
      canvas.translate(-LOOK_ORIGIN, -LOOK_ORIGIN);
      canvas.drawPicture(looks[b.over]!.picture);
      canvas.translate(LOOK_ORIGIN, LOOK_ORIGIN);
    };
    canvas.save();
    canvas.translate(b.x, b.y);
    if (dead && age >= JOLT_MS) {
      const ruin = ruins[b.wreck.ruin];
      if (age < RUIN_MS) drawCollapse(canvas, paint, (blasts[b.id] ??= makeBlast(b.wreck, b.area, b.x, b.y, fell!, ambient === null)), t, ruin, drawLook);
      else if (ruin) {
        canvas.translate(-LOOK_ORIGIN, -LOOK_ORIGIN);
        canvas.drawPicture(ruin.picture);
      }
      canvas.restore();
      return;
    }
    if (dead) canvas.translate(Math.sin(age / 9) * 2.5, 0);
    drawLook();
    canvas.restore();
  };

  const drawUnit = (u: SceneUnit) => {
    const w = walkers[u.id];
    if (!w) return;
    const scale = spawnAt(marks, u.id, t, spawnFrom, spawnOver);
    canvas.save();
    canvas.translate(w.x, w.y);
    canvas.scale(scale, scale);
    drawMended(canvas, paint, u, w, t, false);
    if (drawFigure(canvas, paint, u, w, sheets, t)) {
      drawMended(canvas, paint, u, w, t, true);
      if (u.ratio < 1 && u.fell === null) drawHpBar(canvas, paint, bars, u.id, u.ratio, 0, sheets[`${u.type}|${u.facing}`]!.top - 5, 18, 2.6, u.bar, t);
    } else if (u.fell === null) {
      // Einheit ohne Bilder: gezeichnete Spielfigur, wippt leicht.
      color(SHADOW);
      canvas.drawOval(box(-6, 1.6, 12, 4.8), paint);
      canvas.translate(0, Math.sin(t / 170 + u.phase) * 1.4);
      if (u.defender) circle(0, 0, 9, DEFENDER_GLOW);
      circle(0, -1, 5.4, u.outline);
      circle(0, -1, 4.4, u.body);
      circle(0, -5.5, 3, u.outline);
      circle(0, -5.5, 2.2, u.head);
      if (u.ratio < 1) drawHpBar(canvas, paint, bars, u.id, u.ratio, 0, -15, 14, 2.6, u.bar, t);
    }
    canvas.restore();
  };

  // Beide Listen sind nach Tiefe sortiert → gemeinsam von hinten nach vorn zeichnen.
  let i = 0;
  for (const u of live.units) {
    while (i < buildings.length && buildings[i]!.depth <= u.depth) drawBuilding(buildings[i++]!);
    drawUnit(u);
  }
  while (i < buildings.length) drawBuilding(buildings[i++]!);
  // Balken der Gebäude, Geschosse und Hiebfunken liegen über allem.
  for (const b of buildings) {
    const ratio = live.ratio[b.id];
    if (ratio !== undefined) drawHpBar(canvas, paint, bars, b.id, ratio, b.x, b.y + b.barY, BAR_WIDTH[b.wreck.size - 1]!, b.wall ? 3.4 : 5.2, ratio > 0.5 ? BAR_OK : ratio > 0.25 ? BAR_MID : BAR_LOW, t);
  }
  for (const u of live.units) if (walkers[u.id]) drawBlow(canvas, paint, walkers[u.id]!, t);
  for (const b of buildings) if (b.weapon && guns[b.id]) drawShot(canvas, paint, b.weapon, guns[b.id]!, b.x, b.y, t, ambient);
  for (const id in blasts) {
    const b = blasts[id]!;
    if (t - b.t0 < RUIN_MS) drawDebris(canvas, paint, b, t);
    else {
      endBlast(b);
      delete blasts[id];
    }
  }
}

/** Flaggen, Lichter und Feuer der Optiken weiterbewegen, die gerade zu sehen sind. */
function stepLooks({ buildings, looks }: Scene, ruins: Record<string, LiveLook>, live: SceneLive): void {
  'worklet';
  const seen: Record<string, true> = {};
  const touch = (key: string | number, look: LiveLook | undefined) => {
    if (!look || seen[key]) return;
    seen[key] = true;
    refreshLook(look);
  };
  for (const b of buildings) {
    if (live.dead[b.id]) touch(b.wreck.ruin, ruins[b.wreck.ruin]);
    else {
      touch(b.look, looks[b.look]);
      touch(b.over, looks[b.over]);
    }
  }
}

/** Alle Waffen einen Zeitschritt weiterdrehen und schießen lassen. */
function stepGuns(buildings: SceneBuilding[], live: SceneLive, { guns, walkers }: Memory, t: number, ambient: number | null): void {
  'worklet';
  for (const b of buildings) {
    if (!b.weapon) continue;
    const g = (guns[b.id] ??= { dir: idleTurn(ambient, b.weapon.seed), t, t0: -1e6, fly: 0, target: '', from: [0, 0], to: [0, 0] });
    const id = live.dead[b.id] ? undefined : live.targets[b.id];
    stepGun(b.weapon, g, b.x, b.y, id ?? '', (id !== undefined && walkers[id]) || null, t, ambient);
  }
}

interface Options {
  buildings: BattleBuilding[];
  update: BattleStateUpdate | null;
  places: UnitPlaces;
  fx: BattleFx;
  effects: EffectsConfig;
  sheets: UnitSheets;
  maxLevelFor: (type: string) => number;
  faction?: string;
  unitSkins?: Record<string, { primary?: string; accent?: string }>;
  /** Uhr und Werte für Fahnen, Lichter, Rauch …; null = „Effekte reduzieren" (alles steht). */
  anim: VillageAnim | null;
  /** Kampf vorbei → niemand schießt mehr. */
  over: boolean;
  /** Seine Einheiten jubeln. */
  winner: BattleSide | null;
}

/** Abstand der Figuren in Kacheln, wie weit sie dafür höchstens rücken und wie weit sie im Hieb rutschen dürfen. */
const UNIT_GAP = 0.8;
const MAX_SHIFT = 1.6;
/** Unter der Schwelle, ab der stepUnits den Hieb für ein paar Schritte unterbricht. */
const SETTLED_STEP = 0.03;

/** Angezeigter Ort je Einheit (Kacheln): der gemeldete, aber so weit auseinandergerückt, dass man jede Figur sieht. */
export type UnitPlaces = ReadonlyMap<string, { x: number; y: number }>;
export function useUnitPlaces(update: BattleStateUpdate | null, buildings: readonly BattleBuilding[]): UnitPlaces {
  const shifts = useRef(new Map<string, UnitShift>());
  return useMemo(() => {
    const units = update?.units ?? [];
    const gone = new Set(update?.buildings.filter((b) => !b.alive).map((b) => b.id));
    const standing = units.length > 1 ? buildings.filter((b) => !gone.has(b.id)) : [];
    const byId = new Map(standing.map((b) => [b.id, b]));
    spreadUnits(
      units.map((u) => ({ id: u.id, x: u.x, y: u.y, gap: UNIT_GAP * unitRoom(u.unit_type), settled: u.state !== 'walk', target: u.target_id ? byId.get(u.target_id) : undefined })),
      shifts.current,
      { maxShift: MAX_SHIFT, settledStep: SETTLED_STEP, blocks: standing },
    );
    return new Map(units.map((u) => {
      const [dx, dy] = shifts.current.get(u.id)!;
      return [u.id, { x: u.x + dx, y: u.y + dy }] as const;
    }));
  }, [update, buildings]);
}

/** Liefert die gezeichnete Szene (Weltkoordinaten). Nach dem Melden der Effekte aufrufen. */
export function useBattleScene({ buildings, update, places, fx, effects, sheets, maxLevelFor, faction, unitSkins, anim, over, winner }: Options): SharedValue<SkPicture> {
  const { clock, epoch, marks } = fx;
  const placed = useSharedValue<Scene>({ buildings: [], looks: [] });
  const live = useSharedValue<SceneLive>({ ratio: {}, dead: {}, units: [], targets: {} });
  const memory = useSharedValue<Memory>({ guns: {}, walkers: {}, blasts: {}, bars: {}, ambient: 0, ring: [], paint: null });
  const ruins = useRuinLooks(buildings, anim);
  const sheetsSV = useSharedValue<UnitSheets>(sheets);
  const seen = useRef<SceneUnit[]>([]);

  // --- Gebäude: jede Optik einmal aufzeichnen, dann platzieren ---
  // Eigenes Bild je Level (Manifest building_levels), geladen werden nur die vorkommenden Levels.
  // Mauern verbinden sich über denselben Weg wie im Dorf (shared/wallConnect).
  const looksOf = useMemo(() => {
    const isWall = wallPredicate(buildings.filter((b) => b.building_type === 'wall').map((b) => ({ grid_x: b.gx, grid_y: b.gy })));
    return buildings.map((b) => ({
      building_type: b.building_type === 'wall' ? wallPiece(wallConnectionAt(isWall, b.gx, b.gy), b.gx, b.gy) : b.building_type,
      level: b.level,
    }));
  }, [buildings]);
  const levelSprite = useBuildingLevelSprites(looksOf);
  const maxLevelRef = useRef(maxLevelFor);
  maxLevelRef.current = maxLevelFor;
  useEffect(() => {
    let alive = true;
    const looks: ReturnType<typeof recordLook>[] = [];
    const index = new Map<string, number>();
    /** Jede Optik nur einmal aufnehmen; liefert ihren Platz in `looks`. */
    const lookOf = (key: string, element: () => React.ReactElement): number => {
      let i = index.get(key);
      if (i === undefined) {
        i = looks.push(recordLook(element(), LOOK_BOUNDS, anim)) - 1;
        index.set(key, i);
      }
      return i;
    };
    // Gebäude, deren Stufenbild noch lädt, kommen beim nächsten Durchlauf dazu (levelSprite wechselt dann).
    const list = buildings.map((b, i) => ({ b, type: looksOf[i]!.building_type })).filter(({ b, type }) => levelSprite(type, b.level) !== undefined).map(({ b, type }): SceneBuilding => {
      const wall = b.building_type === 'wall';
      const sprite = levelSprite(type, b.level) ?? null;
      const key = `${type}|${b.level}`;
      const draw = (part?: 'under' | 'over') => () =>
        wall ? (
          <WallSprite cx={LOOK_ORIGIN} cy={LOOK_ORIGIN} sprite={sprite} still={!anim} />
        ) : (
          <BuildingSprite
            type={b.building_type}
            level={b.level}
            maxLevel={maxLevelRef.current(b.building_type)}
            cx={LOOK_ORIGIN}
            cy={LOOK_ORIGIN}
            selected={false}
            isUpgrading={false}
            reduceEffects={!anim}
            faction={faction}
            sprite={sprite}
            part={part}
          />
        );
      const turning = !!sprite?.effects && weaponRange(sprite.effects) !== null;
      let weapon: SceneWeapon | null = null;
      let area: SceneBuilding['area'] = [-110, -190, 220, 240]; // Vektor-Optik
      let barY = wall ? -40 : -84;
      if (sprite) {
        const w = sprite.displayWidth;
        const h = w * (sprite.image.height() / sprite.image.width());
        area = [-sprite.anchor[0] * w, -sprite.anchor[1] * h, w, h];
        barY = area[1] + sprite.contentBox[1] * h - 8;
        weapon = sceneWeapon(sprite.effects, { ix: area[0], iy: area[1], w, h }, weaponSeed(b.gx, b.gy));
      }
      // Am ZENTRUM der Grundfläche verankert, identisch zu Dorf und Sperrzone; die Tiefe
      // zählt ebenfalls ab der Mitte, sonst stünde eine Einheit an der Rückseite eines
      // großen Gebäudes optisch darin.
      const [gx, gy] = footprintCenter(b.building_type, b.gx, b.gy);
      const p = gridToScreen(gx, gy);
      return {
        id: b.id, x: p.x, y: p.y, depth: gx + gy, wall, area, barY, weapon, wreck: wreckOf(b),
        look: lookOf(key, draw(turning ? 'under' : undefined)),
        over: turning ? lookOf(`${key}|over`, draw('over')) : -1,
      };
    });
    void Promise.all(looks).then((done) => {
      if (alive) placed.value = { buildings: list.sort((a, z) => a.depth - z.depth), looks: done.map((d) => d.look) };
    });
    return () => {
      alive = false;
      for (const l of looks) void l.then((d) => d.dispose());
    };
  }, [buildings, levelSprite, looksOf, faction, placed, anim]);

  // --- Bewegungsbilder der Einheiten: übergeben, sobald sie da sind ---
  useEffect(() => {
    sheetsSV.value = sheets;
  }, [sheets, sheetsSV]);

  // --- Live-Zustand je Server-Meldung ---
  const spots = useMemo(() => new Map(buildings.map((b) => [b.id, b])), [buildings]);
  const config = useAppStore((s) => s.config);
  useEffect(() => {
    if (!update) return;
    const ratio: SceneLive['ratio'] = {};
    const dead: SceneLive['dead'] = {};
    const targets: SceneLive['targets'] = {};
    for (const b of update.buildings) {
      if (b.target_id && !over) targets[b.id] = b.target_id;
      if (!b.alive) dead[b.id] = true;
      else if (b.hp < b.max_hp) ratio[b.id] = Math.max(0, b.hp / b.max_hp);
    }
    const patients = config && !over ? patientsOf(config, update.units, (u) => u.hp / u.max_hp) : null;
    const units = update.units.map((u): SceneUnit => {
      // Pfeile landen genau dort, wo der Server angreift: am nächsten Rand des Gebäudes.
      const goal = u.target_id ? spots.get(u.target_id) : undefined;
      const edge = goal && footprintAim(goal.building_type, goal.gx, goal.gy, u.x, u.y);
      const aim = edge && gridToScreen(edge.x, edge.y);
      // Fuß im selben Raster wie die Gebäude-Grundflächen.
      const at = places.get(u.id) ?? u;
      const p = gridToScreen(at.x, at.y);
      const r = Math.max(0, u.hp / u.max_hp);
      const defender = u.side === 'defender';
      const cheers = over && u.side === winner;
      const body = defender ? '#e84545' : (unitSkins?.[u.unit_type]?.primary ?? unitColor(u.unit_type));
      return {
        id: u.id, type: u.unit_type, x: p.x, y: p.y, depth: at.x + at.y, ratio: r, aim: aim ? [aim.x, aim.y] : null, foe: aim ? '' : (u.target_id ?? ''), ally: patients?.get(u.id) ?? '', fell: null,
        phase: (u.id.charCodeAt(0) + u.id.charCodeAt(u.id.length - 1)) % 10,
        // Zustand + Blickrichtung kommen vom Server; nach dem Kampf jubelt der Sieger.
        anim: !over ? u.state : cheers ? 'victory' : 'idle',
        facing: cheers ? CHEER[u.facing] : u.facing,
        bar: defender ? BAR_MID : r > 0.4 ? UNIT_OK : BAR_LOW,
        body: rgba(body), head: rgba(lerpColor(body, '#ffffff', 0.28)), outline: rgba(lerpColor(body, '#000000', 0.4)),
        defender,
      };
    });
    // Wer eben noch da war und jetzt fehlt, ist gefallen: Er bleibt kurz liegen und verblasst.
    const now = Date.now() - epoch;
    const alive = new Set(units.map((u) => u.id));
    for (const u of seen.current) {
      if (alive.has(u.id) || (u.fell !== null && now - u.fell > FALL_MS)) continue;
      units.push(u.fell !== null ? u : { ...u, anim: 'death', fell: now, aim: null, foe: '', ally: '' });
    }
    units.sort((a, z) => a.depth - z.depth);
    seen.current = units;
    live.value = { ratio, dead, units, targets };
  }, [update, places, spots, unitSkins, live, over, winner, epoch, config]);

  const { spawn_start_scale: spawnFrom, spawn_overshoot_scale: spawnOver } = effects.squash;
  const ambientClock = anim?.clock;
  return useDerivedValue(() => {
    const scene = placed.value;
    if (scene.buildings.length === 0) return EMPTY;
    const l = live.value;
    const s = sheetsSV.value;
    const m = marks.value;
    const t = clock.value;
    const mem = memory.value;
    let ambient: number | null = null;
    if (ambientClock) {
      // Je nach Reihenfolge auf dem UI-Thread gelten noch die Werte des letzten Schritts —
      // eine Fahne, die 50 ms nachhinkt, sieht niemand.
      const now = ambientClock.value;
      if (now !== mem.ambient) {
        stepLooks(scene, ruins.value, l);
        mem.ambient = now;
      }
      ambient = now / 1000;
    }
    stepUnits(l.units, mem.walkers, s, t);
    stepGuns(scene.buildings, l, mem, t, ambient);
    return recordFrame(mem.ring, (canvas) => drawScene(canvas, scene, ruins.value, l, mem, ambient, s, m, t, spawnFrom, spawnOver));
  });
}
