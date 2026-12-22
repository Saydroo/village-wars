import { useEffect, useMemo, useRef } from 'react';
import { FilterMode, MipmapMode, Skia, createPicture, drawAsPicture, type SkCanvas, type SkImage, type SkPicture } from '@shopify/react-native-skia';
import { useDerivedValue, useSharedValue, type SharedValue } from 'react-native-reanimated';
import type { BattleBuilding, BattleStateUpdate, EffectsConfig } from '@village-wars/shared';
import { buildingDisplayScale, buildingDisplayWidth, footprintCenter, gridToScreen, lerpColor, unitDisplayWidth, wallConnectionAt, wallPiece, wallPredicate } from '@village-wars/shared';
import { BuildingSprite } from './buildingSprite';
import { WallSprite } from './wallSprite';
import { useBuildingLevelSprites, useHumanBuildingSprites } from './humanBuildingAssets';
import type { HumanUnitSprites } from './humanUnitAssets';
import { collapseAt, flashAt, rgba, spawnAt, type BattleFx, type Marks, type Rgba } from './effects/battleFx';

/**
 * KAMPF-SZENE: Gebäude, Mauern, Einheiten und HP-Balken in EINEM Bild, das der
 * UI-Thread zeichnet.
 *
 * Jede unterschiedliche Optik (Typ bzw. Mauerteil + Stufe) wird einmal über
 * die normalen React-Bausteine aufgezeichnet und danach nur noch platziert. Pro
 * Server-Meldung wandern bloß HP, Zustand und Einheiten-Positionen hinüber; React
 * baut dafür nichts neu. Wichtig: NICHT je Gebäude/Einheit einen eigenen
 * Reanimated-Wert in den Canvas hängen — Skia liest beim Aufbau jeden einzeln und
 * wartet dabei auf den UI-Thread (80 Gebäude = 2–3 s Stillstand, gemessen).
 */

/** Ein platziertes Gebäude; Bilder und Maße relativ zum Fußpunkt (x, y). */
interface SceneBuilding {
  id: string; x: number; y: number; depth: number; wall: boolean;
  look: SkPicture;
  /** Fläche fürs weiße Aufblitzen [x, y, w, h]. */
  area: [number, number, number, number];
}
interface SceneUnit {
  id: string; x: number; y: number; depth: number; ratio: number; phase: number;
  /** Schlüssel in `clips`; ohne Eintrag wird die gezeichnete Spielfigur benutzt. */
  clip: string;
  bar: Rgba; body: Rgba; head: Rgba; outline: Rgba; defender: boolean;
}
interface SceneClip { images: SkImage[]; fps: number; x: number; y: number; w: number; h: number }
interface SceneLive { ratio: Record<string, number>; dead: Record<string, boolean>; units: SceneUnit[] }

const WORLD = Skia.XYWHRect(-4000, -4000, 8000, 8000);
const EMPTY = createPicture(() => undefined, { width: 1, height: 1 });
const WHITE = [0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0];
const BAR_BACK = rgba('#000000aa');
const BAR_OK = rgba('#4ade80');
const BAR_MID = rgba('#ffd24a');
const BAR_LOW = rgba('#ff5a5a');
const UNIT_OK = rgba('#7cdc5a');
const SHADOW = rgba('#00000044');
const RUBBLE = rgba('#00000066');
const DEFENDER_GLOW = rgba('#c0202055');
const LINEAR = FilterMode.Linear;
const NO_MIPS = MipmapMode.None;

/** Farbe je Einheiten-Rolle (grobe Kategorie über das Präfix des Typs). */
function unitColor(type: string): string {
  if (type.includes('archer') || type.includes('thrower') || type.includes('catapult')) return '#ffd24a';
  if (type.includes('healer') || type.includes('smith')) return '#4ade80';
  if (type.includes('giant') || type.includes('knight')) return '#ff7b54';
  return '#7aa7ff';
}

function drawScene(
  canvas: SkCanvas, buildings: SceneBuilding[], live: SceneLive, clips: Record<string, SceneClip>, marks: Marks,
  t: number, epoch: number, spawnFrom: number, spawnOver: number,
): void {
  'worklet';
  const paint = Skia.Paint();
  paint.setAntiAlias(true);
  const color = (c: Rgba) => paint.setColor(Float32Array.of(c[0], c[1], c[2], c[3]));
  const circle = (x: number, y: number, r: number, c: Rgba) => {
    color(c);
    canvas.drawCircle(x, y, r, paint);
  };
  const bar = (x: number, y: number, w: number, h: number, ratio: number, c: Rgba) => {
    color(BAR_BACK);
    canvas.drawRect(Skia.XYWHRect(x, y, w, h), paint);
    color(c);
    canvas.drawRect(Skia.XYWHRect(x, y, w * ratio, h), paint);
  };

  const drawBuilding = (b: SceneBuilding) => {
    const dead = live.dead[b.id] === true;
    // Zerstört: erst einstürzen (nur wenn der Einsturz hier ausgelöst wurde), dann Rest.
    const scale = !dead ? 1 : marks.collapse[b.id] === undefined ? 0 : collapseAt(marks, b.id, t);
    if (scale <= 0) {
      if (!b.wall) circle(b.x, b.y, 6, RUBBLE); // zerstörte Mauer = Lücke
      return;
    }
    canvas.save();
    canvas.translate(b.x, b.y);
    canvas.scale(scale, scale);
    canvas.drawPicture(b.look);
    const flash = b.wall ? 0 : flashAt(marks, b.id, t);
    if (flash > 0) {
      const white = Skia.Paint();
      white.setColorFilter(Skia.ColorFilter.MakeMatrix(WHITE));
      white.setAlphaf(flash);
      canvas.saveLayer(white, Skia.XYWHRect(b.area[0], b.area[1], b.area[2], b.area[3]));
      canvas.drawPicture(b.look);
      canvas.restore();
    }
    const ratio = live.ratio[b.id];
    if (!dead && !b.wall && ratio !== undefined) bar(-14, -34, 28, 4, ratio, ratio > 0.5 ? BAR_OK : ratio > 0.25 ? BAR_MID : BAR_LOW);
    canvas.restore();
  };

  const drawUnit = (u: SceneUnit) => {
    const scale = spawnAt(marks, u.id, t, spawnFrom, spawnOver);
    canvas.save();
    canvas.translate(u.x, u.y);
    canvas.scale(scale, scale);
    const clip = clips[u.clip];
    if (clip) {
      // Boden-Schatten am Fußpunkt (skaliert mit der Sprite-Größe).
      const r = clip.w * 0.11;
      color(SHADOW);
      canvas.drawOval(Skia.XYWHRect(-r, -r * 0.4, r * 2, r * 0.8), paint);
      // Versatz je Einheit über den ganzen Zyklus, sonst laufen und schießen alle im Gleichschritt.
      const n = Math.floor(((epoch + t + u.phase * 100) / 1000) * clip.fps) % clip.images.length;
      const img = clip.images[n]!;
      paint.setAlphaf(1);
      canvas.drawImageRectOptions(img, Skia.XYWHRect(0, 0, img.width(), img.height()), Skia.XYWHRect(clip.x, clip.y, clip.w, clip.h), LINEAR, NO_MIPS, paint);
      if (u.ratio < 1) bar(-9, clip.y + 4, 18, 3, u.ratio, u.bar);
    } else {
      // Einheit ohne Bilder: gezeichnete Spielfigur, wippt leicht.
      color(SHADOW);
      canvas.drawOval(Skia.XYWHRect(-6, 1.6, 12, 4.8), paint);
      canvas.translate(0, Math.sin(t / 170 + u.phase) * 1.4);
      if (u.defender) circle(0, 0, 9, DEFENDER_GLOW);
      circle(0, -1, 5.4, u.outline);
      circle(0, -1, 4.4, u.body);
      circle(0, -5.5, 3, u.outline);
      circle(0, -5.5, 2.2, u.head);
      bar(-7, -15, 14, 3, u.ratio, u.bar);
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
}

interface Options {
  buildings: BattleBuilding[];
  update: BattleStateUpdate | null;
  fx: BattleFx;
  effects: EffectsConfig;
  unitSprites: HumanUnitSprites;
  maxLevelFor: (type: string) => number;
  faction?: string;
  unitSkins?: Record<string, { primary?: string; accent?: string }>;
}

/** Liefert die gezeichnete Szene (Weltkoordinaten). Nach dem Melden der Effekte aufrufen. */
export function useBattleScene({ buildings, update, fx, effects, unitSprites, maxLevelFor, faction, unitSkins }: Options): SharedValue<SkPicture> {
  const placed = useSharedValue<SceneBuilding[]>([]);
  const live = useSharedValue<SceneLive>({ ratio: {}, dead: {}, units: [] });
  const clips = useSharedValue<Record<string, SceneClip>>({});

  // --- Gebäude: jede Optik einmal aufzeichnen, dann platzieren ---
  const buildingSprites = useHumanBuildingSprites();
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
    const looks = new Map<string, Promise<SkPicture>>();
    // Gebäude, deren Stufenbild noch lädt, kommen beim nächsten Durchlauf dazu (levelSprite wechselt dann).
    const jobs = buildings.map((b, i) => ({ b, type: looksOf[i]!.building_type })).filter(({ b, type }) => levelSprite(type, b.level) !== undefined).map(async ({ b, type }): Promise<SceneBuilding> => {
      const wall = b.building_type === 'wall';
      const level = levelSprite(type, b.level);
      const base = buildingSprites[b.building_type];
      const image = level?.image ?? base?.image ?? null;
      const anchor = level?.anchor ?? base?.anchor;
      const key = `${type}|${b.level}`;
      let look = looks.get(key);
      if (!look) {
        look = drawAsPicture(
          wall ? (
            <WallSprite cx={0} cy={0} sprite={level ?? null} still />
          ) : (
            <BuildingSprite
              type={b.building_type}
              level={b.level}
              maxLevel={maxLevelRef.current(b.building_type)}
              cx={0}
              cy={0}
              selected={false}
              isUpgrading={false}
              faction={faction}
              image={image}
              imageAnchor={anchor}
              imageDisplayWidth={level?.displayWidth}
              imageEffects={level ? level.effects : base?.effects}
              imageRingRadius={level?.ringRadius}
            />
          ),
          WORLD,
        );
        looks.set(key, look);
      }
      let area: SceneBuilding['area'] = [-110, -190, 220, 240]; // Vektor-Optik
      if (image && anchor) {
        const w = level?.displayWidth ?? buildingDisplayWidth(image.width()) * buildingDisplayScale(b.building_type);
        const h = w * (image.height() / image.width());
        area = [-anchor[0] * w, -anchor[1] * h, w, h];
      }
      // Am ZENTRUM der Grundfläche verankert, identisch zu Dorf und Sperrzone; die Tiefe
      // zählt ebenfalls ab der Mitte, sonst stünde eine Einheit an der Rückseite eines
      // großen Gebäudes optisch darin.
      const [gx, gy] = footprintCenter(b.building_type, b.gx, b.gy);
      const p = gridToScreen(gx, gy);
      return { id: b.id, x: p.x, y: p.y, depth: gx + gy, wall, look: await look, area };
    });
    void Promise.all(jobs).then((list) => {
      if (alive) placed.value = list.sort((a, z) => a.depth - z.depth);
    });
    return () => {
      alive = false;
    };
  }, [buildings, buildingSprites, levelSprite, looksOf, faction, placed]);

  // --- Bildfolgen der Einheiten: einmal übergeben, sobald die Bilder da sind ---
  useEffect(() => {
    const out: Record<string, SceneClip> = {};
    for (const [type, states] of Object.entries(unitSprites.poses)) {
      for (const [state, facings] of Object.entries(states)) {
        for (const [facing, clip] of Object.entries(facings)) {
          const img = clip.images[0];
          if (!img) continue;
          const { anchor, masterWidth } = clip.frames[0]!;
          // Bildfolgen liefern eine logische Master-Breite mit (kleinere Datei +
          // eigener ortho_scale); Standbilder nutzen die Dateibreite.
          const w = unitDisplayWidth(masterWidth ?? (img.width() || 1));
          const h = w * (img.height() / (img.width() || 1));
          out[`${type}|${state}|${facing}`] = { images: clip.images, fps: clip.fps, x: -anchor[0] * w, y: -anchor[1] * h, w, h };
        }
      }
    }
    clips.value = out;
  }, [unitSprites, clips]);

  // --- Live-Zustand je Server-Meldung ---
  useEffect(() => {
    if (!update) return;
    const ratio: SceneLive['ratio'] = {};
    const dead: SceneLive['dead'] = {};
    for (const b of update.buildings) {
      if (!b.alive) dead[b.id] = true;
      else if (b.hp < b.max_hp) ratio[b.id] = Math.max(0, b.hp / b.max_hp);
    }
    const units = update.units.map((u): SceneUnit => {
      // Fuß exakt auf der Sim-Position, im selben Raster wie die Gebäude-Grundflächen.
      const p = gridToScreen(u.x, u.y);
      const r = Math.max(0, u.hp / u.max_hp);
      const defender = u.side === 'defender';
      const body = defender ? '#e84545' : (unitSkins?.[u.unit_type]?.primary ?? unitColor(u.unit_type));
      return {
        id: u.id, x: p.x, y: p.y, depth: u.x + u.y, ratio: r,
        phase: (u.id.charCodeAt(0) + u.id.charCodeAt(u.id.length - 1)) % 10,
        // Zustand + Blickrichtung kommen vom Server.
        clip: `${u.unit_type}|${u.state}|${u.facing}`,
        bar: defender ? BAR_MID : r > 0.4 ? UNIT_OK : BAR_LOW,
        body: rgba(body), head: rgba(lerpColor(body, '#ffffff', 0.28)), outline: rgba(lerpColor(body, '#000000', 0.4)),
        defender,
      };
    });
    units.sort((a, z) => a.depth - z.depth);
    live.value = { ratio, dead, units };
  }, [update, unitSkins, live]);

  const { clock, epoch, marks } = fx;
  const { spawn_start_scale: spawnFrom, spawn_overshoot_scale: spawnOver } = effects.squash;
  return useDerivedValue(() => {
    const list = placed.value;
    if (list.length === 0) return EMPTY;
    const l = live.value;
    const c = clips.value;
    const m = marks.value;
    const t = clock.value;
    return createPicture((canvas) => drawScene(canvas, list, l, c, m, t, epoch, spawnFrom, spawnOver), WORLD);
  });
}
