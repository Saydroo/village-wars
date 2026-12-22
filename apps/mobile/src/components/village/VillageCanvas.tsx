import React, { useEffect, useMemo, useRef, useState } from 'react';
import { View } from 'react-native';
import { Canvas, Group, Rect, Circle, RadialGradient, Fill, ImageShader, Shader, vec } from '@shopify/react-native-skia';
import type { Building, EffectsConfig } from '@village-wars/shared';
import { gridToScreen, screenToGrid, buildingDisplayWidth, buildingDisplayScale, wallPredicate, wallConnectionAt, footprintCenter, footprintContains, footprintTiles, fitZoom, VILLAGE_ZOOM_MAX, ZOOM_DEFAULT, ZOOM_MIN } from '@village-wars/shared';
import { BuildingSprite } from '../../rendering/buildingSprite';
import { WallSprite } from '../../rendering/wallSprite';
import { SPRITE_CONTENT_BOX, FULL_CONTENT_BOX } from '../../rendering/spriteContentBox';
import { useBuildingLevelSprite, useHumanBuildingSprites } from '../../rendering/humanBuildingAssets';
import { useWorldCamera } from '../../rendering/useWorldCamera';
import { ZoomControls } from './ZoomControls';
import { useDerivedValue } from 'react-native-reanimated';
import { VillageAnimContext, useAnimClock, useGlobalAnim, sel, type AnimValues, type VillageAnim } from '../../rendering/villageAnim';
import { Terrain } from '../../rendering/terrain';
import { backdropEffect, noiseImage } from '../../rendering/shaders';
import { PortalArt, PORTAL_TOP, PORTAL_W } from './DungeonPortal';
import type { ActiveSkins } from '../../rendering/skins';
import {
  EASING,
  FloatingTextLayer,
  FloatingTextSystem,
  ParticleField,
  ParticleSystem,
  playCue,
  useAnimationFrame,
} from '../../rendering/effects';

interface Props {
  width: number;
  height: number;
  gridWidth: number;
  gridHeight: number;
  buildings: Building[];
  selectedId: string | null;
  /** Im Platzier-/Verschieben-/Inventar-Modus: jeder Tap zählt als Feld-Tap. */
  placing?: boolean;
  /** Dungeon-Portal über dem Dorf zeichnen (Tippfläche: <DungeonPortal>). */
  portal?: boolean;
  /** Karte ist verdeckt (Menü, Armee): Umgebungs-Animation anhalten. */
  paused?: boolean;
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
}

const POP_MS = 360; // Pop-In-Dauer (easeOutBack)
const UPGRADE_MS = 520; // Upgrade-Squash-Dauer

function diamondPath(gx: number, gy: number): string {
  const c = gridToScreen(gx + 0.5, gy + 0.5);
  const t = gridToScreen(gx + 0.5, gy);
  const r = gridToScreen(gx + 1, gy + 0.5);
  const b = gridToScreen(gx + 0.5, gy + 1);
  const l = gridToScreen(gx, gy + 0.5);
  void c;
  return `M ${t.x} ${t.y} L ${r.x} ${r.y} L ${b.x} ${b.y} L ${l.x} ${l.y} Z`;
}

/** Luft über einer Mauerkachel (Mauerhöhe) für die Kamera-Grenzen. */
const WALL_TOP = 24;
/** Zusätzliche Trefferfläche um ein Gebäudebild (Bildschirm-Punkte). */
const TAP_SLACK = 4;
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
  portal = false,
  paused = false,
  effects,
  reduceEffects,
  activeSkins,
  faction,
  maxLevelFor,
  onTapBuilding,
  onTapTile,
}: Props): React.ReactElement {
  // Kamera: Grid-Mitte auf Bildschirmmitte zentrieren, Pan additiv.
  const base = useMemo(() => {
    const wc = gridToScreen(gridWidth / 2, gridHeight / 2);
    return { x: width / 2 - wc.x, y: height / 2 - wc.y };
  }, [width, height, gridWidth, gridHeight]);

  // Gebäude-Sprites (Blender-Master, Fußpunkt-Anker) — Fallback: Vektor-Optik.
  const buildingSprites = useHumanBuildingSprites();
  // Rathaus: eigenes Bild je Level (Manifest building_levels), geladen wird nur
  // das Bild des aktuellen Levels. Bis es da ist bzw. ohne Eintrag: altes Bild.
  const townHallLevel = useMemo(
    () => buildings.find((b) => b.building_type === 'town_hall')?.level,
    [buildings],
  );
  const townHallSprite = useBuildingLevelSprite('town_hall', townHallLevel);

  const [, setTick] = useState(0);
  const force = () => setTick((t) => t + 1);

  // --- Effekt-Systeme (einmalig erstellt) ---
  const particles = useRef(new ParticleSystem(effects, reduceEffects)).current;
  const floating = useRef(new FloatingTextSystem(effects.floating_text)).current;
  const clockRef = useRef(0);
  // Pop-In/Upgrade-Animationen je Gebäude (id → Startzeit).
  const popIn = useRef(new Map<string, number>());
  const upgradeAnim = useRef(new Map<string, number>());
  // Voriger Gebäudestand zum Erkennen von Neubau/Upgrade-Abschluss.
  const prevBuildings = useRef<Map<string, { level: number }> | null>(null);

  // Umgebungs-Partikel (Pollen/Glühpunkte) im Bildschirmraum — Atmosphäre.
  // Nur die Startwerte liegen hier; die Bewegung rechnet die UI-Uhr (moteV).
  const motes = useRef<Array<{ x: number; y: number; vx: number; vy: number; r: number; ph: number }>>([]);
  if (motes.current.length === 0 && width > 0 && height > 0) {
    motes.current = Array.from({ length: 20 }).map(() => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() * 2 - 1) * 0.18,
      vy: -0.1 - Math.random() * 0.22,
      r: 1 + Math.random() * 1.8,
      ph: Math.random() * Math.PI * 2,
    }));
  }

  useEffect(() => {
    particles.setReduce(reduceEffects);
  }, [particles, reduceEffects]);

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
    // Dieselbe Größen-/Anker-Rechnung wie der Renderer (buildingSprite.tsx),
    // aber NUR gelesen — Rendering, Sprites, Footprints und
    // BUILDING_DISPLAY_SCALE bleiben unberührt.
    const boxes: typeof spriteBoxes.current = [];
    for (const b of buildings) {
      // Mauern rendern seit der 1×1-Umstellung prozedural (kein großes Master-
      // Sprite) → ihre alte wall.png-Content-Box würde die Scroll-Grenze
      // aufblähen; die Kachel-Ecke unten deckt sie über die anderen Gebäude ab.
      // Ihre Kachel (plus Mauerhöhe) zählt aber mit, damit die Übersicht den
      // ganzen Mauerring zeigt.
      if (b.building_type === 'wall') {
        minX = Math.min(minX, gridToScreen(b.grid_x, b.grid_y + 1).x);
        maxX = Math.max(maxX, gridToScreen(b.grid_x + 1, b.grid_y).x);
        minY = Math.min(minY, gridToScreen(b.grid_x, b.grid_y).y - WALL_TOP);
        maxY = Math.max(maxY, gridToScreen(b.grid_x + 1, b.grid_y + 1).y);
        continue;
      }
      const lvSprite = b.building_type === 'town_hall' ? townHallSprite : null;
      const sprite = lvSprite ?? buildingSprites[b.building_type];
      const img = sprite?.image;
      if (!sprite || !img) continue; // Vektor-Fallback: keine feste Sprite-Box → Kachel-Ecke genügt
      const iw = img.width() || 1;
      const ih = img.height() || 1;
      const dispW = lvSprite
        ? lvSprite.displayWidth
        : buildingDisplayWidth(iw) * buildingDisplayScale(b.building_type);
      const dispH = dispW * (ih / iw);
      const ax = sprite.anchor[0];
      const ay = sprite.anchor[1];
      // Nur die SICHTBARE (opake) Fläche des Masters zählt: der transparente
      // Rand über/neben der Silhouette (town_hall ~37 % oben) darf die
      // Scroll-Grenze nicht aufblähen, sonst bliebe dort Leerraum stehen.
      // Pro-Level-Sprites bringen ihre Box aus dem Manifest mit.
      const [fL, fT, fR, fB] = lvSprite?.contentBox ?? SPRITE_CONTENT_BOX[b.building_type] ?? FULL_CONTENT_BOX;
      const [cgx, cgy] = footprintCenter(b.building_type, b.grid_x, b.grid_y);
      const c = gridToScreen(cgx, cgy);
      const x0 = c.x - (ax - fL) * dispW;
      const x1 = c.x + (fR - ax) * dispW;
      const y0 = c.y - (ay - fT) * dispH;
      const y1 = c.y + (fB - ay) * dispH;
      const [fw, fh] = footprintTiles(b.building_type);
      boxes.push({ id: b.id, depth: b.grid_x + fw + b.grid_y + fh, x0, x1, y0, y1 });
      minX = Math.min(minX, x0);
      maxX = Math.max(maxX, x1);
      minY = Math.min(minY, y0);
      maxY = Math.max(maxY, y1);
    }
    spriteBoxes.current = boxes;
    // Kein Sprite geladen (leeres Dorf / Sprites noch am Dekodieren) → volles Grid.
    if (!Number.isFinite(minX)) { minX = gridMinX; maxX = gridMaxX; minY = gridMinY; maxY = gridMaxY; }
    return { minX, maxX, minY, maxY };
  }, [gridWidth, gridHeight, buildings, buildingSprites, townHallSprite, placing]);
  // Zoom-Grenzen wachsen mit dem Dorf: so weit raus, dass alles ins Bild passt.
  const overviewZoom = Math.min(VILLAGE_ZOOM_MAX, fitZoom(worldBounds, { width, height }, OVERVIEW_MARGIN));
  const minZoom = Math.min(ZOOM_MIN, overviewZoom);
  const camera = useWorldCamera({
    base,
    minZoom,
    maxZoom: VILLAGE_ZOOM_MAX,
    smooth: !reduceEffects,
    onTap: handleTap,
    viewport: { width, height },
    world: worldBounds,
    // „Contain"-Klemmung: die bebaute Sprite-Box füllt den Viewport. Kein
    // Scrollen ins Leere; town_hall bleibt am oberen Rand komplett (Turmspitzen
    // inklusive). Etwas Rand-Luft, damit Gebäude nicht am Bildrand kleben.
    containMargin: 48,
    // Pan/Zoom rendern das Dorf NICHT neu: die Kamera-Group hängt am
    // UI-Thread-Wert (camTransform). Vorher baute jede Fingerbewegung die
    // ganze Szene über React neu auf — das Ziehen kam Sekunden zu spät an.
    renderOnMove: false,
  });
  camApi.current = camera;
  const showOverview = () =>
    camera.lookAt({ x: (worldBounds.minX + worldBounds.maxX) / 2, y: (worldBounds.minY + worldBounds.maxY) / 2 }, overviewZoom);
  const showHome = () => {
    const th = buildings.find((b) => b.building_type === 'town_hall');
    const [gx, gy] = th ? footprintCenter(th.building_type, th.grid_x, th.grid_y) : [gridWidth / 2, gridHeight / 2];
    camera.lookAt(gridToScreen(gx, gy), Math.max(ZOOM_DEFAULT, overviewZoom));
  };

  // --- UI-Thread-Animation (Uhr, dorfweite Werte, Kamera, Hintergrund, Motes) ---
  const clockUI = useAnimClock(!reduceEffects, paused);
  const globalAnim = useGlobalAnim(clockUI, effects.idle);
  const animCtx = useMemo<VillageAnim>(() => ({ clock: clockUI, g: globalAnim }), [clockUI, globalAnim]);
  const camSV = camera.transformSV;
  const camTransform = useDerivedValue(() => [
    { translateX: camSV.value.tx },
    { translateY: camSV.value.ty },
    { scale: camSV.value.zoom },
  ]);
  const backdropUniforms = useDerivedValue(() => ({ u_res: [width, height], u_time: clockUI.value / 1000 }));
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
    if (prev) {
      for (const b of buildings) {
        const p = prev.get(b.id);
        const c = gridToScreen(b.grid_x + 0.5, b.grid_y + 0.5);
        if (!p) {
          // Neu platziert/aus Inventar → Pop-In.
          popIn.current.set(b.id, Date.now());
        } else if (b.level > p.level) {
          // Upgrade abgeschlossen → Burst + Squash + „LEVEL UP!" + Sound.
          upgradeAnim.current.set(b.id, Date.now());
          particles.emit('upgradeBurst', c.x, c.y - 24);
          // Aufsteigender Text im Bildschirmraum → Weltpunkt inkl. Zoom umrechnen.
          const s = camApi.current?.worldToScreen(c.x, c.y - 40) ?? { x: c.x, y: c.y - 40 };
          floating.spawn('LEVEL UP!', s.x, s.y, 'resource');
          playCue('upgrade');
        }
      }
    }
    const next = new Map<string, { level: number }>();
    for (const b of buildings) next.set(b.id, { level: b.level });
    const hadPrev = prev !== null;
    prevBuildings.current = next;
    // Neubau/Upgrade gestartet → einmal neu rendern, damit `animating` den
    // JS-Takt für Pop-In/Partikel/„LEVEL UP!" anwirft.
    if (hadPrev && (popIn.current.size > 0 || upgradeAnim.current.size > 0)) force();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [buildings, base, particles, floating]);

  // --- JS-Takt NUR für kurze Ereignisse (Partikel, „LEVEL UP!", Pop-In, Upgrade) ---
  // Die Dauer-Animationen (Wolken, Fahnen, Rauch, Lampen, Boden, Hintergrund,
  // Motes) laufen auf dem UI-Thread und brauchen keinen React-Render mehr.
  const animating = particles.isActive() || floating.isActive() || popIn.current.size > 0 || upgradeAnim.current.size > 0;
  useAnimationFrame(
    (now) => {
      clockRef.current = now;
      particles.step();
      floating.step();
      // Abgelaufene Pop-In/Upgrade-Animationen aufräumen.
      for (const [id, start] of popIn.current) if (now - start > POP_MS) popIn.current.delete(id);
      for (const [id, start] of upgradeAnim.current) if (now - start > UPGRADE_MS) upgradeAnim.current.delete(id);
      force();
    },
    animating,
    30, // kurze Ereignisse: 30 FPS genügen
  );

  // Externer Skalierungsfaktor je Gebäude (Pop-In/Upgrade-Squash).
  const extraScaleFor = (id: string, now: number): number => {
    const pop = popIn.current.get(id);
    if (pop !== undefined) {
      const tp = Math.min(1, (now - pop) / POP_MS);
      return Math.max(0.05, EASING.easeOutBack(tp));
    }
    const up = upgradeAnim.current.get(id);
    if (up !== undefined) {
      const tp = Math.min(1, (now - up) / UPGRADE_MS);
      const peak = effects.squash.upgrade_peak_scale;
      return 1 + (peak - 1) * Math.sin(Math.PI * tp); // sanfter Squash-Puls
    }
    return 1;
  };

  // Tiefensortierung an der Footprint-Vorderecke (konsistent zur Platzierung).
  const sorted = useMemo(() => {
    const depth = (b: Building) => {
      const [fw, fh] = footprintTiles(b.building_type);
      return b.grid_x + fw + b.grid_y + fh;
    };
    return [...buildings].sort((a, b) => depth(a) - depth(b));
  }, [buildings]);

  // Auto-Connect: Prädikat über alle 1×1-Mauern (welche Kachel ist Mauer) für die
  // Nachbar-Abfrage. Rein clientseitig aus dem buildings-Array — kein Server nötig.
  const isWallTile = useMemo(
    () => wallPredicate(buildings.filter((b) => b.building_type === 'wall')),
    [buildings],
  );

  const clock = clockRef.current;
  const nowMs = animating ? Date.now() : 0;

  return (
    <View style={{ width, height }}>
    <View
      {...camera.panHandlers}
      ref={camera.containerRef as React.Ref<React.ComponentRef<typeof View>>}
      style={{ width, height }}
    >
      {/* opaque: Android zeigt die Karte direkt an (SurfaceView) statt sie bei jedem Bild ein
          zweites Mal mit der Oberfläche zu verrechnen. Der Hintergrund deckt jeden Bildpunkt. */}
      <Canvas style={{ width, height }} opaque>
       <VillageAnimContext.Provider value={reduceEffects ? null : animCtx}>
        {/* Animierter atmosphärischer Hintergrund (Shader, Bildschirmraum) — Fallback: Vignette. */}
        {backdropEffect && !reduceEffects ? (
          <Fill>
            <Shader source={backdropEffect} uniforms={backdropUniforms}>
              <ImageShader image={noiseImage} tx="repeat" ty="repeat" />
            </Shader>
          </Fill>
        ) : (
          <Rect x={0} y={0} width={width} height={height}>
            <RadialGradient
              c={vec(width / 2, height * 0.42)}
              r={Math.max(width, height) * 0.75}
              colors={['#1b3a30', '#122620', '#0a1411']}
            />
          </Rect>
        )}
        {/* Kamera-Group: erst Pan (translate), dann Zoom (scale) — der Zoom
            skaliert die ganze Welt-Group, die Sprites laden nicht neu. */}
        <Group transform={camTransform}>
          <Terrain gridWidth={gridWidth} gridHeight={gridHeight} variant="grass" tint={activeSkins.villageTheme?.ground} />
          {sorted.map((b) => {
            // Footprint-bewusst am ZENTRUM der Grundfläche verankert: der Master-
            // Fußpunkt-Anker (bleibt unverändert) sitzt auf der Mitte der belegten
            // Kacheln, damit das Gebäude mittig auf seinem Feld steht statt an die
            // Vorderecke versetzt zu überlappen. Gemeinsamer Helfer mit dem Hit-Test.
            const [cgx, cgy] = footprintCenter(b.building_type, b.grid_x, b.grid_y);
            const c = gridToScreen(cgx, cgy);
            // Mauern: connection-aware Auto-Connect (Phase 2, prozeduraler Vektor).
            // Der Verbindungstyp kommt aus der Nachbarschaft (shared/wallConnect).
            if (b.building_type === 'wall') {
              return (
                <WallSprite
                  key={b.id}
                  cx={c.x}
                  cy={c.y}
                  connection={wallConnectionAt(isWallTile, b.grid_x, b.grid_y)}
                  selected={b.id === selectedId}
                />
              );
            }
            const lvSprite = b.building_type === 'town_hall' ? townHallSprite : null;
            return (
              <BuildingSprite
                key={b.id}
                type={b.building_type}
                level={b.level}
                maxLevel={maxLevelFor(b.building_type)}
                cx={c.x}
                cy={c.y}
                selected={b.id === selectedId}
                isUpgrading={b.is_upgrading}
                idle={effects.idle}
                reduceEffects={reduceEffects}
                extraScale={animating ? extraScaleFor(b.id, nowMs) : 1}
                skin={activeSkins.buildings[b.building_type]}
                faction={faction}
                image={lvSprite?.image ?? buildingSprites[b.building_type]?.image ?? null}
                imageAnchor={lvSprite?.anchor ?? buildingSprites[b.building_type]?.anchor}
                imageDisplayWidth={lvSprite?.displayWidth}
                imageEffects={lvSprite ? lvSprite.effects : buildingSprites[b.building_type]?.effects}
                imageRingRadius={lvSprite?.ringRadius}
              />
            );
          })}
          {/* Partikel in Welt-Koordinaten (teilen die Kamera-Transform). */}
          <ParticleField particles={particles.snapshot()} clock={clock} />
        </Group>
        {/* Umgebungs-Partikel (Bildschirmraum, über der Welt) — Bewegung auf dem UI-Thread. */}
        {!reduceEffects &&
          motes.current.map((m, i) => (
            <Circle key={`m${i}`} cx={sel<number>(moteV, `m${i}x`)} cy={sel<number>(moteV, `m${i}y`)} r={m.r} color="#ffe9a8" opacity={sel<number>(moteV, `m${i}a`)} />
          ))}
        {portal && <PortalArt x={(width - PORTAL_W) / 2} y={PORTAL_TOP} clock={clockUI} />}
       </VillageAnimContext.Provider>
      </Canvas>
      {/* Aufsteigende Zahlen als Overlay in Bildschirm-Koordinaten. */}
      <FloatingTextLayer items={floating.snapshot()} shadow={effects.floating_text.shadow} />
    </View>
      {/* Außerhalb der Pan-View: Tipps auf die Knöpfe lösen kein Ziehen aus. */}
      <ZoomControls
        camera={camera}
        minZoom={minZoom}
        maxZoom={VILLAGE_ZOOM_MAX}
        overviewZoom={overviewZoom}
        onOverview={showOverview}
        onHome={showHome}
      />
    </View>
  );
}

// (diamondPath bleibt für künftige Tile-Highlights verfügbar)
export { diamondPath };
