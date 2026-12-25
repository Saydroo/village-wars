import React, { useCallback, useEffect, useMemo, useRef } from 'react';
import { View } from 'react-native';
import { Canvas, Group, Circle, Picture, vec, type Transforms3d } from '@shopify/react-native-skia';
import type { Building, EffectsConfig } from '@village-wars/shared';
import { gridToScreen, screenToGrid, wallPredicate, wallConnectionAt, wallPiece, footprintCenter, footprintContains, footprintTiles, fitZoom, mapSeasonAt, VILLAGE_ZOOM_MAX, ZOOM_DEFAULT, ZOOM_MIN } from '@village-wars/shared';
import { BuildingSprite } from '../../rendering/buildingSprite';
import { WallSprite } from '../../rendering/wallSprite';
import { useBuildingLevelSprites } from '../../rendering/humanBuildingAssets';
import { siteLook } from '../../rendering/constructionSite';
import { useWorldCamera } from '../../rendering/useWorldCamera';
import { ZoomControls } from './ZoomControls';
import { useDerivedValue, useSharedValue } from 'react-native-reanimated';
import { VillageAnimContext, useAnimClock, useGlobalAnim, sel, type AnimValues, type VillageAnim } from '../../rendering/villageAnim';
import { Terrain } from '../../rendering/terrain';
import { SeasonDrift } from '../../rendering/seasonDrift';
import { GROUND_VIEW } from '../../rendering/groundLayout';
import { DungeonGate, onDungeonGate } from './DungeonGate';
import type { ActiveSkins } from '../../rendering/skins';
import { playCue } from '../../rendering/effects';
import { useBattleFx } from '../../rendering/effects/battleFx';
import { batched } from '../../rendering/uiValues';

interface Props {
  width: number;
  height: number;
  gridWidth: number;
  gridHeight: number;
  buildings: Building[];
  selectedId: string | null;
  /** Im Platzier-/Verschieben-/Inventar-Modus: jeder Tap zählt als Feld-Tap. */
  placing?: boolean;
  /** Dungeon-Tor auf der Portalinsel: Rathausstufe und ob der Dungeon gerade offen ist. */
  gate: { level: number; open: boolean };
  /** Karte ist verdeckt (Menü, Armee): Umgebungs-Animation anhalten. */
  paused?: boolean;
  /** Von der Bedienung verdeckte Ränder (Punkte): oben, unten und Höhe des offenen Gebäude-Fensters. */
  hud?: { top: number; bottom: number; panel: number };
  /** Effekt-Parameter (game-config.json `effects`). */
  effects: EffectsConfig;
  reduceEffects: boolean;
  /** Angewandte Skins (Gebäude + Dorf-Theme), rein kosmetisch. */
  activeSkins: ActiveSkins;
  /** Fraktion des Dorfbesitzers → fraktionseigener Baustil. */
  faction?: string;
  maxLevelFor: (type: string) => number;
  onTapBuilding: (id: string) => void;
  onTapTile: (gx: number, gy: number) => void;
  onTapGate: () => void;
}

const POP_MS = 360; // Pop-In-Dauer (easeOutBack)
const UPGRADE_MS = 520; // Upgrade-Squash-Dauer

/** Skalierung beim Pop-In (easeOutBack 0 → 1) bzw. nach einem Ausbau (sanfter Puls). */
function popScale(p: { t0: number; up: boolean } | undefined, t: number, peak: number): number {
  'worklet';
  if (!p) return 1;
  const k = Math.min(1, Math.max(0, t - p.t0) / (p.up ? UPGRADE_MS : POP_MS));
  if (k >= 1) return 1;
  if (p.up) return 1 + (peak - 1) * Math.sin(Math.PI * k);
  return Math.max(0.05, 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2);
}

function diamondPath(gx: number, gy: number): string {
  const c = gridToScreen(gx + 0.5, gy + 0.5);
  const t = gridToScreen(gx + 0.5, gy);
  const r = gridToScreen(gx + 1, gy + 0.5);
  const b = gridToScreen(gx + 0.5, gy + 1);
  const l = gridToScreen(gx, gy + 0.5);
  void c;
  return `M ${t.x} ${t.y} L ${r.x} ${r.y} L ${b.x} ${b.y} L ${l.x} ${l.y} Z`;
}

/** Zusätzliche Trefferfläche um ein Gebäudebild (Bildschirm-Punkte). */
const TAP_SLACK = 4;
const NO_HUD = { top: 0, bottom: 0, panel: 0 };
/** Rand um das Dorf in der Übersicht. */
const OVERVIEW_MARGIN = 14;

export function VillageCanvas({
  width,
  height,
  gridWidth,
  gridHeight,
  buildings,
  selectedId,
  placing = false,
  gate,
  paused = false,
  hud = NO_HUD,
  effects,
  reduceEffects,
  activeSkins,
  faction,
  maxLevelFor,
  onTapBuilding,
  onTapTile,
  onTapGate,
}: Props): React.ReactElement {
  // Jahreszeit der Karte; beim Zurückkommen ins Dorf neu bestimmt (App kann über den Wechseltag offen bleiben).
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const season = useMemo(() => mapSeasonAt(effects.map_season, new Date()), [effects, paused]);
  // Kamera: Grid-Mitte auf Bildschirmmitte zentrieren, Pan additiv.
  const base = useMemo(() => {
    const wc = gridToScreen(gridWidth / 2, gridHeight / 2);
    return { x: width / 2 - wc.x, y: height / 2 - wc.y };
  }, [width, height, gridWidth, gridHeight]);

  // Eigenes Bild je Level (Manifest building_levels); geladen werden nur die Levels,
  // die im Dorf stehen. Ohne Eintrag: Vektor-Optik. Lädt noch (undefined): Platz bleibt leer.
  // Mauern: welches Bildteil auf die Kachel gehört, folgt aus den Nachbarn (shared/wallConnect).
  const looks = useMemo(() => {
    const isWall = wallPredicate(buildings.filter((b) => b.building_type === 'wall'));
    const now = Date.now();
    return buildings.map((b) => siteLook(b, now) ?? {
      building_type: b.building_type === 'wall'
        ? wallPiece(wallConnectionAt(isWall, b.grid_x, b.grid_y), b.grid_x, b.grid_y)
        : b.building_type,
      level: b.level,
    });
  }, [buildings]);
  const lookById = useMemo(() => new Map(buildings.map((b, i) => [b.id, looks[i]!])), [buildings, looks]);
  const spriteOfLook = useBuildingLevelSprites(looks);
  /** Bild eines Gebäudes: Stufenbild, Mauerteil oder Baustelle. */
  const spriteFor = useCallback((b: Building) => {
    const look = lookById.get(b.id)!;
    return spriteOfLook(look.building_type, look.level);
  }, [spriteOfLook, lookById]);

  // Kurze Ereignisse („LEVEL UP!", Funken, Pop-In) laufen auf dem UI-Thread: Ein Ereignis
  // baut die Karte nicht neu auf (früher 30× je Sekunde über React, 5 s Stillstand bei 64 Mauern).
  const fx = useBattleFx(effects, reduceEffects, 0, true);
  const pops = useSharedValue<Record<string, { t0: number; up: boolean }>>({});
  const popIds = useMemo(() => buildings.filter((b) => b.building_type !== 'wall').map((b) => b.id), [buildings]);
  const popPeak = effects.squash.upgrade_peak_scale;
  const popV = useDerivedValue<AnimValues>(() => {
    const t = fx.clock.value;
    const o: AnimValues = {};
    for (let i = 0; i < popIds.length; i++) o[popIds[i]!] = [{ scale: popScale(pops.value[popIds[i]!], t, popPeak) }];
    return o;
  });
  // Voriger Gebäudestand zum Erkennen von Neubau/Upgrade-Abschluss.
  const prevBuildings = useRef<Map<string, { level: number }> | null>(null);

  // Umgebungs-Partikel (Pollen/Glühpunkte) im Bildschirmraum — Atmosphäre im Sommer, sonst SeasonDrift.
  // Nur die Startwerte liegen hier; die Bewegung rechnet die UI-Uhr (moteV).
  const motes = useRef<Array<{ x: number; y: number; vx: number; vy: number; r: number; ph: number }>>([]);
  if (season === 'summer' && motes.current.length === 0 && width > 0 && height > 0) {
    motes.current = Array.from({ length: 20 }).map(() => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() * 2 - 1) * 0.18,
      vy: -0.1 - Math.random() * 0.22,
      r: 1 + Math.random() * 1.8,
      ph: Math.random() * Math.PI * 2,
    }));
  }

  // Gemeinsame Kamera (Pan + Zoom). Tap-Rückprojektion nutzt Pan UND Zoom.
  const spriteBoxes = useRef<Array<{ id: string; depth: number; x0: number; x1: number; y0: number; y1: number }>>([]);
  const camApi = useRef<ReturnType<typeof useWorldCamera> | null>(null);
  const handleTap = (lx: number, ly: number) => {
    const cam = camApi.current;
    if (!cam) return;
    const w = cam.toWorld(lx, ly);
    const { gx, gy } = screenToGrid(w.x, w.y);
    const inGrid = gx >= 0 && gy >= 0 && gx < gridWidth && gy < gridHeight;
    if (placing) {
      if (!inGrid) return;
      onTapTile(gx, gy);
      return;
    }
    // Footprint-bewusster Hit-Test: trifft auf JEDER belegten Kachel der
    // Grundfläche (gemeinsamer Helfer footprintContains), nicht nur der
    // Ursprungskachel. Bei Überlappung gewinnt das visuell vorderste Gebäude —
    // dieselbe Tiefe wie die Tiefensortierung (Footprint-Vorderecke fw+fh),
    // damit Auswahl und Zeichenreihenfolge nie auseinanderlaufen (wichtig, seit
    // die Sprites größer sind und stärker überlappen).
    const hits = buildings.filter((b) => footprintContains(b.building_type, b.grid_x, b.grid_y, gx, gy));
    const tapDepth = (b: Building): number => {
      const [fw, fh] = footprintTiles(b.building_type);
      return b.grid_x + fw + b.grid_y + fh;
    };
    const hit = hits.length
      ? hits.reduce((a, b) => (tapDepth(b) >= tapDepth(a) ? b : a))
      : undefined;
    if (hit) {
      onTapBuilding(hit.id);
      return;
    }
    // Keine Grundfläche getroffen: Tipp auf das sichtbare Bild (Dach, Turm)
    // zählt auch — herausgezoomt sind die Kacheln für den Finger zu klein.
    const slack = TAP_SLACK / cam.getTransform().zoom;
    // Das Tor steht vor allem anderen (Insel vor der Klippe).
    if (onDungeonGate(w.x, w.y, slack)) {
      onTapGate();
      return;
    }
    const onSprite = spriteBoxes.current
      .filter((r) => w.x >= r.x0 - slack && w.x <= r.x1 + slack && w.y >= r.y0 - slack && w.y <= r.y1 + slack)
      .reduce<{ id: string; depth: number } | null>((a, r) => (!a || r.depth >= a.depth ? r : a), null);
    if (onSprite) onTapBuilding(onSprite.id);
    else if (inGrid) onTapTile(gx, gy);
  };
  // Welt-Bounding-Box des Grids (für Pan-Clamping — kein Scrollen ins Leere).
  const worldBounds = useMemo(() => {
    const tl = gridToScreen(0, 0);
    const tr = gridToScreen(gridWidth, 0);
    const bl = gridToScreen(0, gridHeight);
    const br = gridToScreen(gridWidth, gridHeight);
    const gridMinX = bl.x, gridMaxX = tr.x, gridMinY = tl.y, gridMaxY = br.y;
    // Im PLATZIER-Modus muss man an jede (auch leere) Randkachel scrollen können
    // → volles Grid. Im Ansichtsmodus nur die BEBAUTEN Bereiche umrahmen, damit
    // man nicht in die leeren Grid-Ecken scrollt („kein Scrollen ins Leere").
    let minX = placing ? gridMinX : Infinity;
    let maxX = placing ? gridMaxX : -Infinity;
    let minY = placing ? gridMinY : Infinity;
    let maxY = placing ? gridMaxY : -Infinity;
    // Gebäude-SPRITES ragen über ihre Kacheln hinaus — vor allem nach OBEN
    // (Turmspitzen der town_hall). Die Clamp-Box umschließt die tatsächliche
    // (opake) Sprite-Silhouette, damit hohe Gebäude am Rand komplett bleiben.
    // Dieselbe Größen-/Anker-Rechnung wie der Renderer (buildingSprite.tsx).
    const boxes: typeof spriteBoxes.current = [];
    for (const b of buildings) {
      const sprite = spriteFor(b);
      if (!sprite) continue; // lädt noch oder Vektor-Optik → Kachel-Ecke genügt
      const dispW = sprite.displayWidth;
      const dispH = dispW * (sprite.image.height() / (sprite.image.width() || 1));
      const [ax, ay] = sprite.anchor;
      const [fL, fT, fR, fB] = sprite.contentBox; // nur die sichtbare Fläche zählt
      const [cgx, cgy] = footprintCenter(b.building_type, b.grid_x, b.grid_y);
      const c = gridToScreen(cgx, cgy);
      const x0 = c.x - (ax - fL) * dispW;
      const x1 = c.x + (fR - ax) * dispW;
      const y0 = c.y - (ay - fT) * dispH;
      const y1 = c.y + (fB - ay) * dispH;
      const [fw, fh] = footprintTiles(b.building_type);
      // Tipp aufs Bild: ein Gebäude geht vor, auch wenn eine Mauer davor steht.
      const depth = b.grid_x + fw + b.grid_y + fh - (b.building_type === 'wall' ? 1000 : 0);
      boxes.push({ id: b.id, depth, x0, x1, y0, y1 });
      minX = Math.min(minX, x0);
      maxX = Math.max(maxX, x1);
      minY = Math.min(minY, y0);
      maxY = Math.max(maxY, y1);
    }
    spriteBoxes.current = boxes;
    // Kein Sprite geladen (leeres Dorf / Sprites noch am Dekodieren) → volles Grid.
    if (!Number.isFinite(minX)) { minX = gridMinX; maxX = gridMaxX; minY = gridMinY; maxY = gridMaxY; }
    return { minX, maxX, minY, maxY };
  }, [gridWidth, gridHeight, buildings, spriteFor, placing]);
  // Zoom-Grenzen wachsen mit dem Dorf: so weit raus, dass alles ins Bild passt.
  const overviewZoom = Math.min(VILLAGE_ZOOM_MAX, fitZoom(worldBounds, { width, height: height - hud.top - hud.bottom }, OVERVIEW_MARGIN));
  const minZoom = Math.min(ZOOM_MIN, overviewZoom);
  const camera = useWorldCamera({
    base,
    minZoom,
    maxZoom: VILLAGE_ZOOM_MAX,
    smooth: !reduceEffects,
    onTap: handleTap,
    viewport: { width, height },
    // Ziehen lässt sich die ganze Insel mit Wald, Klippe und etwas Meer; die
    // Übersicht (overviewZoom) rahmt weiterhin nur das bebaute Dorf.
    world: GROUND_VIEW,
    containMargin: hud.bottom,
    // Pan/Zoom rendern das Dorf NICHT neu: die Kamera-Group hängt am
    // UI-Thread-Wert (camTransform). Vorher baute jede Fingerbewegung die
    // ganze Szene über React neu auf — das Ziehen kam Sekunden zu spät an.
    renderOnMove: false,
  });
  camApi.current = camera;
  const showOverview = () =>
    // Mitte des freien Felds zwischen oberer und unterer Bedienung.
    camera.lookAt({ x: (worldBounds.minX + worldBounds.maxX) / 2, y: (worldBounds.minY + worldBounds.maxY) / 2 + (hud.bottom - hud.top) / 2 / overviewZoom }, overviewZoom);
  const showHome = () => {
    const th = buildings.find((b) => b.building_type === 'town_hall');
    const [gx, gy] = th ? footprintCenter(th.building_type, th.grid_x, th.grid_y) : [gridWidth / 2, gridHeight / 2];
    camera.lookAt(gridToScreen(gx, gy), Math.max(ZOOM_DEFAULT, overviewZoom));
  };

  // Ein ausgewähltes Gebäude rückt über das Fenster, das unten aufgeht.
  useEffect(() => {
    const b = selectedId ? buildings.find((x) => x.id === selectedId) : undefined;
    if (!b || !hud.panel) return;
    const [gx, gy] = footprintCenter(b.building_type, b.grid_x, b.grid_y);
    const w = gridToScreen(gx, gy);
    const at = camera.worldToScreen(w.x, w.y);
    if (at.y < height - hud.panel - 24 && at.y > hud.top + 60) return;
    const { zoom } = camera.getTransform();
    camera.lookAt({ x: w.x + (width / 2 - at.x) / zoom, y: w.y + (hud.panel - hud.top) / 2 / zoom }, zoom);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId, hud.panel]);

  // --- UI-Thread-Animation (Uhr, dorfweite Werte, Kamera, Motes) ---
  const clockUI = useAnimClock(!reduceEffects, paused);
  const globalAnim = useGlobalAnim(clockUI, effects.idle);
  const animCtx = useMemo<VillageAnim>(() => ({ clock: clockUI, g: globalAnim }), [clockUI, globalAnim]);
  const camSV = camera.transformSV;
  const camTransform = useDerivedValue(() => [
    { translateX: camSV.value.tx },
    { translateY: camSV.value.ty },
    { scale: camSV.value.zoom },
  ]);
  const moteCount = motes.current.length;
  const moteSeeds = useMemo(
    () => motes.current.map((m) => [m.x, m.y, m.vx, m.vy, m.ph] as [number, number, number, number, number]),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [moteCount],
  );
  const moteV = useDerivedValue<AnimValues>(() => {
    const t = clockUI.value / 1000;
    const o: AnimValues = {};
    const W = width + 8;
    const H = height + 8;
    for (let i = 0; i < moteSeeds.length; i++) {
      const [x0, y0, vx, vy, ph0] = moteSeeds[i]!;
      // früher je Bild (30/s) x += vx, y += vy → hier geschlossen über t;
      // beim Umlauf nach oben springt x pseudozufällig (wie vorher Math.random).
      const yy = y0 + 4 + vy * 30 * t;
      const n = Math.floor(yy / H);
      const y = yy - n * H - 4;
      const jump = n === 0 ? 0 : (Math.abs(Math.sin(n * 12.9898 + i * 78.233)) * 43758.5453) % 1 * width;
      const xx = x0 + 4 + vx * 30 * t + jump;
      const x = xx - Math.floor(xx / W) * W - 4;
      o[`m${i}x`] = x;
      o[`m${i}y`] = y;
      o[`m${i}a`] = 0.18 + 0.16 * (0.5 + 0.5 * Math.sin(ph0 + 1.2 * t));
    }
    return o;
  });

  // --- Trigger: Neubau (Pop-In) & Upgrade-Abschluss (Burst + LEVEL UP) ---
  useEffect(() => {
    const prev = prevBuildings.current;
    prevBuildings.current = new Map(buildings.map((b) => [b.id, { level: b.level }]));
    if (!prev) return;
    const t0 = Date.now() - fx.epoch;
    const started: Record<string, { t0: number; up: boolean }> = {};
    const leveled: Array<{ x: number; y: number; sx: number; sy: number }> = [];
    for (const b of buildings) {
      const p = prev.get(b.id);
      if (p && b.level <= p.level) continue;
      started[b.id] = { t0, up: !!p }; // neu platziert/aus Inventar → Pop-In, sonst Puls
      if (!p) continue;
      const c = gridToScreen(b.grid_x + 0.5, b.grid_y + 0.5);
      // Aufsteigender Text im Bildschirmraum → Weltpunkt inkl. Zoom umrechnen.
      const s = camApi.current?.worldToScreen(c.x, c.y - 40) ?? { x: c.x, y: c.y - 40 };
      leveled.push({ x: c.x, y: c.y, sx: s.x, sy: s.y });
    }
    if (Object.keys(started).length === 0) return;
    pops.value = started;
    fx.keepAlive(UPGRADE_MS);
    if (leveled.length > 0) {
      // Werden viele Gebäude zugleich fertig (alle Mauern): nur EIN Text in der Bildmitte
      // und Funken für die zwölf nächsten zur Bildmitte.
      const d = (p: { sx: number; sy: number }) => Math.hypot(p.sx - width / 2, p.sy - height / 2);
      leveled.sort((a, z) => d(a) - d(z));
      for (const p of leveled.slice(0, 12)) fx.emit('upgradeBurst', p.x, p.y - 24);
      const [first] = leveled;
      if (leveled.length > 1) fx.title(`${leveled.length}× LEVEL UP!`, width / 2, height / 2);
      else fx.title('LEVEL UP!', first!.sx, first!.sy);
      playCue('upgrade');
    }
    fx.commit();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [buildings, fx]);

  // Tiefensortierung an der Footprint-Vorderecke (konsistent zur Platzierung).
  const sorted = useMemo(() => {
    const depth = (b: Building) => {
      const [fw, fh] = footprintTiles(b.building_type);
      return b.grid_x + fw + b.grid_y + fh;
    };
    return [...buildings].sort((a, b) => depth(a) - depth(b));
  }, [buildings]);

  return (
    <View style={{ width, height }}>
    <View
      {...camera.panHandlers}
      ref={camera.containerRef as React.Ref<React.ComponentRef<typeof View>>}
      style={{ width, height }}
    >
      {/* opaque: Android zeigt die Karte direkt an (SurfaceView) statt sie bei jedem Bild ein
          zweites Mal mit der Oberfläche zu verrechnen. Das Meer deckt jeden Bildpunkt. */}
      <Canvas style={{ width, height }} opaque>
       <VillageAnimContext.Provider value={reduceEffects ? null : animCtx}>
        {/* Kamera-Group: erst Pan (translate), dann Zoom (scale) — der Zoom
            skaliert die ganze Welt-Group, die Sprites laden nicht neu. */}
        <Group transform={batched(camTransform)}>
          <Terrain variant="grass" season={season} tint={activeSkins.villageTheme?.ground} />
          {sorted.map((b) => {
            // Footprint-bewusst am ZENTRUM der Grundfläche verankert: der Master-
            // Fußpunkt-Anker (bleibt unverändert) sitzt auf der Mitte der belegten
            // Kacheln, damit das Gebäude mittig auf seinem Feld steht statt an die
            // Vorderecke versetzt zu überlappen. Gemeinsamer Helfer mit dem Hit-Test.
            const [cgx, cgy] = footprintCenter(b.building_type, b.grid_x, b.grid_y);
            const c = gridToScreen(cgx, cgy);
            const lvSprite = spriteFor(b);
            if (b.building_type === 'wall') {
              return (
                <WallSprite
                  key={b.id}
                  cx={c.x}
                  cy={c.y}
                  sprite={lvSprite ?? null}
                  selected={b.id === selectedId}
                  still={reduceEffects}
                />
              );
            }
            if (lvSprite === undefined) return null;
            return (
              <Group key={b.id} transform={sel<Transforms3d>(popV, b.id)} origin={vec(c.x, c.y)}>
              <BuildingSprite
                type={b.building_type}
                level={b.level}
                maxLevel={maxLevelFor(b.building_type)}
                cx={c.x}
                cy={c.y}
                selected={b.id === selectedId}
                isUpgrading={b.is_upgrading && b.level > 0}
                idle={effects.idle}
                reduceEffects={reduceEffects}
                skin={activeSkins.buildings[b.building_type]}
                faction={faction}
                sprite={lvSprite}
              />
              </Group>
            );
          })}
          <DungeonGate level={gate.level} open={gate.open} still={reduceEffects} />
          {/* Funken in Welt-Koordinaten (teilen die Kamera-Transform). */}
          <Picture picture={batched(fx.sparks)} />
        </Group>
        {/* Umgebungs-Partikel (Bildschirmraum, über der Welt) — Bewegung auf dem UI-Thread. */}
        {!reduceEffects && <SeasonDrift season={season} width={width} height={height} clock={clockUI} />}
        {!reduceEffects && season === 'summer' &&
          motes.current.map((m, i) => (
            <Circle key={`m${i}`} cx={sel<number>(moteV, `m${i}x`)} cy={sel<number>(moteV, `m${i}y`)} r={m.r} color="#ffe9a8" opacity={sel<number>(moteV, `m${i}a`)} />
          ))}
        {/* „LEVEL UP!" in Bildschirm-Koordinaten. */}
        <Picture picture={batched(fx.texts)} />
       </VillageAnimContext.Provider>
      </Canvas>
    </View>
      {/* Außerhalb der Pan-View: Tipps auf die Knöpfe lösen kein Ziehen aus. */}
      <ZoomControls
        camera={camera}
        minZoom={minZoom}
        maxZoom={VILLAGE_ZOOM_MAX}
        overviewZoom={overviewZoom}
        onOverview={showOverview}
        onHome={showHome}
        bottom={(hud.panel || hud.bottom) + 8}
      />
    </View>
  );
}

// (diamondPath bleibt für künftige Tile-Highlights verfügbar)
export { diamondPath };
