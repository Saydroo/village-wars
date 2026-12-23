import React, { useCallback, useEffect, useMemo, useRef } from 'react';
import { StyleSheet, View } from 'react-native';
import { Canvas, Group, PaintStyle, Picture, Skia, StrokeCap, createPicture, type SkPicture } from '@shopify/react-native-skia';
import { useDerivedValue, useSharedValue, type SharedValue } from 'react-native-reanimated';
import type { BattleBuilding, BattleSide, BattleStateUpdate, EffectsConfig, DeployZoneBuilding, MapSeason } from '@village-wars/shared';
import { gridToScreen, screenToGrid, footprintCenter, isDeployBlocked, deployBlockedTiles, mapSeasonAt, fitZoom, VILLAGE_ZOOM_MAX, ZOOM_DEFAULT, ZOOM_MIN } from '@village-wars/shared';
import { useBattleScene } from '../../rendering/battleScene';
import { useUnitSheets } from '../../rendering/unitSheets';
import { FALL_MS } from '../../rendering/battleUnits';
import { useWorldCamera } from '../../rendering/useWorldCamera';
import { Terrain } from '../../rendering/terrain';
import { freeMemory } from '../../rendering/freeMemory';
import { SeasonDrift } from '../../rendering/seasonDrift';
import { VillageAnimContext, useGlobalAnim, type VillageAnim } from '../../rendering/villageAnim';
import { GROUND_VIEW } from '../../rendering/groundLayout';
import { playCue } from '../../rendering/effects';
import { ZoomControls } from '../village/ZoomControls';
import { TICK_CALM_MS, shakeOffset, useBattleFx } from '../../rendering/effects/battleFx';

export interface BattleCanvasProps {
  width: number;
  height: number;
  gridWidth: number;
  gridHeight: number;
  /** Statische Gebäude-Positionen/Stufen aus dem Battle-Setup. */
  buildings: BattleBuilding[];
  /** Live-Zustand (HP, alive) aus battle:state_update. */
  update: BattleStateUpdate | null;
  effects: EffectsConfig;
  reduceEffects: boolean;
  maxLevelFor: (type: string) => number;
  /** Angewandte Einheiten-Skins (nur eigene Angreifer) je `unit_type`. */
  unitSkins?: Record<string, { primary?: string; accent?: string }>;
  /** Fraktion des verteidigenden Dorfs → fraktionseigener Baustil der Gebäude. */
  faction?: string;
  /** Kampf entschieden (Ergebnis wird gezeigt) → Türme stellen das Feuer ein. */
  over: boolean;
  /** Sieger; seine Einheiten jubeln. */
  winner: BattleSide | null;
  /** Einheiten der eigenen Armee (deren Bilder vorab geladen werden). */
  army: readonly string[];
  /** Von der Bedienung verdeckte Ränder oben und unten (Punkte). */
  hud: { top: number; bottom: number };
  /** Tap auf ein Feld (zum Deployen). */
  onTapTile: (gx: number, gy: number) => void;
}

/** Keine Sperrzone (leeres Bild). */
const NO_ZONE = createPicture(() => undefined);
const FREE_EVERY_MS = 8_000;

/** Luft um das Dorf in der Übersicht; nach oben mehr, weil Gebäude über ihr Feld hinausragen. */
const VIEW_PAD = { side: 70, top: 150, bottom: 60 };

/** Bildabstand, solange Einheiten auf dem Feld sind. */
const UNIT_TICK_MS = 30;

/**
 * Iso-Raute EINER Deploy-Kachel — exakt das `screenToGrid`-Urbild von (gx,gy):
 * die Bildschirmpunkte, die auf die Kachel (gx,gy) runden (Punkt-Konvention,
 * zentriert auf gridToScreen(gx,gy)). So deckt die rote Zone GENAU die Kacheln,
 * die der Server über dieselbe (gx,gy) ablehnt — kachelgenau, keine halbe-Kachel-
 * Verschiebung. (Die Terrain-Kacheln sind bewusst um eine halbe Kachel versetzt
 * und hier NICHT die Referenz — Referenz ist das Tap-/Deploy-Raster.)
 */
function tapTileDiamond(gx: number, gy: number): string {
  const t = gridToScreen(gx - 0.5, gy - 0.5); // oben
  const r = gridToScreen(gx + 0.5, gy - 0.5); // rechts
  const b = gridToScreen(gx + 0.5, gy + 0.5); // unten
  const l = gridToScreen(gx - 0.5, gy + 0.5); // links
  return `M ${t.x} ${t.y} L ${r.x} ${r.y} L ${b.x} ${b.y} L ${l.x} ${l.y} Z`;
}

/**
 * Rote Deploy-Sperrzone auf dem Boden (unter Gebäuden/Einheiten). Dieselbe geteilte
 * Logik, die der Server autoritativ durchsetzt. Leichter Rotton, damit die Wiese sichtbar
 * bleibt; die kachelgenaue Grenze zeigt die kräftige Linie außen herum.
 */
function zonePicture(fill: string, edge: string): SkPicture {
  return createPicture((canvas) => {
    const area = Skia.Path.MakeFromSVGString(fill);
    const line = Skia.Path.MakeFromSVGString(edge);
    if (!area || !line) return;
    const paint = Skia.Paint();
    paint.setAntiAlias(true);
    paint.setColor(Skia.Color('#ff2a2a42'));
    canvas.drawPath(area, paint);
    paint.setStyle(PaintStyle.Stroke);
    paint.setStrokeCap(StrokeCap.Round);
    paint.setStrokeWidth(5);
    paint.setColor(Skia.Color('#7a0f1c8c'));
    canvas.drawPath(line, paint);
    paint.setStrokeWidth(2.4);
    paint.setColor(Skia.Color('#ff5a4d'));
    canvas.drawPath(line, paint);
  });
}

/**
 * Der Zeichenbereich — memoisiert, damit Server-Meldungen (5/s) ihn NICHT neu
 * aufbauen: alles Bewegte kommt als UI-Thread-Wert herein, auch die Sperrzone. Ein
 * Neuaufbau mitten im Kampf zeigt für ein Bild einen alten Stand (Einsturz springt zurück).
 */
const BattleView = React.memo(function BattleView({
  width, height, season, zone, camera, scene, sparks, texts, anim,
}: {
  season: MapSeason;
  anim: VillageAnim | null;
  width: number; height: number;
  camera: SharedValue<({ translateX: number } | { translateY: number } | { scale: number })[]>;
  zone: SharedValue<SkPicture>; scene: SharedValue<SkPicture>; sparks: SharedValue<SkPicture>; texts: SharedValue<SkPicture>;
}): React.ReactElement {
  return (
    // opaque (das Meer deckt alles): direkter Anzeigeweg wie im Dorf (siehe VillageCanvas).
    <Canvas style={{ width, height }} opaque>
      <Group transform={camera}>
        {/* Mit der Kampf-Uhr bewegt sich auch das Meer. */}
        <VillageAnimContext.Provider value={anim}>
          <Terrain variant="battle" season={season} />
        </VillageAnimContext.Provider>
        <Picture picture={zone} />
        <Picture picture={scene} />
        <Picture picture={sparks} />
      </Group>
      {anim && <SeasonDrift season={season} width={width} height={height} clock={anim.clock} />}
      {/* Aufsteigende Schadenszahlen in Bildschirm-Koordinaten. */}
      <Picture picture={texts} />
    </Canvas>
  );
});

export function BattleCanvas({
  width,
  height,
  gridWidth,
  gridHeight,
  buildings,
  update,
  effects,
  reduceEffects,
  maxLevelFor,
  unitSkins,
  faction,
  over,
  winner,
  army,
  hud,
  onTapTile,
}: BattleCanvasProps): React.ReactElement {
  // Jahreszeit der Karte: einmal je Kampf, wechselt nie mittendrin.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const season = useMemo(() => mapSeasonAt(effects.map_season, new Date()), []);
  // Große Kämpfe hinterlassen viel Abfall → auch zwischendurch aufräumen, nicht erst beim Verlassen.
  useEffect(() => {
    const id = setInterval(freeMemory, FREE_EVERY_MS);
    return () => clearInterval(id);
  }, []);
  const base = useMemo(() => {
    const wc = gridToScreen(gridWidth / 2, gridHeight / 2);
    return { x: width / 2 - wc.x, y: height / 2 - wc.y };
  }, [width, height, gridWidth, gridHeight]);

  // Bewegungsbilder der Einheiten (Armee + aufgetauchte Verteidiger); ohne Bilder: einfache Spielfigur.
  const units = update?.units ?? [];
  const sheets = useUnitSheets([...army, ...units.map((u) => u.unit_type)]);
  // --- Effekte: laufen auf dem UI-Thread (battleFx), hier werden nur Ereignisse gemeldet. ---
  // Die Uhr läuft dauernd, damit sich das gegnerische Dorf bewegt. Mit „Effekte reduzieren"
  // läuft sie nur für Einheiten und Schüsse. Einheiten laufen fließend → ~30 Bilder/s.
  const shooting = !over && (update?.buildings ?? []).some((b) => b.target_id);
  const fx = useBattleFx(effects, reduceEffects, units.length > 0 ? UNIT_TICK_MS : !reduceEffects || shooting ? TICK_CALM_MS : 0);
  const ambientClock = fx.ambient;
  const ambientValues = useGlobalAnim(ambientClock, effects.idle);
  const anim = useMemo<VillageAnim | null>(
    () => (reduceEffects ? null : { clock: ambientClock, g: ambientValues }),
    [reduceEffects, ambientClock, ambientValues],
  );
  const prevB = useRef<Map<string, { hp: number; alive: boolean }> | null>(null);
  const prevU = useRef<Map<string, { hp: number; x: number; y: number }>>(new Map());
  // Aktuelle Sperrzonen-Gebäude für den Tap-Reject (stets der neueste Render-Stand).
  const zoneBuildingsRef = useRef<DeployZoneBuilding[]>([]);

  // Gemeinsame Kamera (Ziehen, zwei Finger, Zoom-Knöpfe) — identisch zum VillageCanvas.
  const camApi = useRef<ReturnType<typeof useWorldCamera> | null>(null);
  const handleTap = (lx: number, ly: number) => {
    const cam = camApi.current;
    if (!cam) return;
    const w = cam.toWorld(lx, ly);
    const { gx, gy } = screenToGrid(w.x, w.y);
    if (gx < 0 || gy < 0 || gx >= gridWidth || gy >= gridHeight) return;
    // Client-Vorabprüfung: in der roten Sperrzone gar nicht erst deployen (der
    // Server lehnt es ohnehin autoritativ ab — spart die Socket-Runde). Dieselbe
    // geteilte Regel wie das Overlay und der Server-Check (inkl. Grid-Maße für
    // den Innenraum-Flood-Fill).
    if (isDeployBlocked(zoneBuildingsRef.current, gx, gy, gridWidth, gridHeight)) return;
    onTapTile(gx, gy);
  };
  // renderOnMove=false: Ziehen/Zoomen rendert NICHT neu, die Kamera-Group hängt am
  // UI-Thread-Wert (transformSV). Taps/Schadenszahlen lesen die Kamera live (toWorld/worldToScreen).
  // Übersicht: so weit heraus, dass das ganze gegnerische Dorf zwischen die Bedienung passt.
  const view = useMemo(() => {
    const feet = buildings.map((b) => gridToScreen(...footprintCenter(b.building_type, b.gx, b.gy)));
    if (feet.length === 0) feet.push(gridToScreen(gridWidth / 2, gridHeight / 2));
    const xs = feet.map((p) => p.x), ys = feet.map((p) => p.y);
    const box = {
      minX: Math.min(...xs) - VIEW_PAD.side, maxX: Math.max(...xs) + VIEW_PAD.side,
      minY: Math.min(...ys) - VIEW_PAD.top, maxY: Math.max(...ys) + VIEW_PAD.bottom,
    };
    return { x: (box.minX + box.maxX) / 2, y: (box.minY + box.maxY) / 2, zoom: Math.min(ZOOM_DEFAULT, fitZoom(box, { width, height: height - hud.top - hud.bottom }, 8)) };
  }, [buildings, gridWidth, gridHeight, width, height, hud.top, hud.bottom]);
  const minZoom = Math.min(ZOOM_MIN, view.zoom);
  const camera = useWorldCamera({
    base, onTap: handleTap, renderOnMove: false, viewport: { width, height }, world: GROUND_VIEW,
    containMargin: hud.bottom, minZoom, maxZoom: VILLAGE_ZOOM_MAX, smooth: !reduceEffects,
  });
  const lookAtVillage = (zoom: number) => camera.lookAt({ x: view.x, y: view.y + (hud.bottom - hud.top) / 2 / zoom }, zoom);
  // Der Kampf beginnt mit Blick auf das ganze Dorf.
  useEffect(() => {
    lookAtVillage(view.zoom);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  camApi.current = camera;
  // Feste Verweise, damit die Zoom-Knöpfe nicht bei jeder Server-Meldung neu entstehen.
  const lookRef = useRef(lookAtVillage);
  lookRef.current = lookAtVillage;
  const { subscribe, getTransform } = camera;
  const zoomCamera = useMemo(
    () => ({ subscribe, getTransform, zoomBy: (f: number) => camApi.current?.zoomBy(f) }),
    [subscribe, getTransform],
  );
  const onOverview = useCallback(() => lookRef.current(view.zoom), [view.zoom]);
  const onCloser = useCallback(() => lookRef.current(Math.min(VILLAGE_ZOOM_MAX, view.zoom * 1.8)), [view.zoom]);

  const hpById = useMemo(() => {
    const m = new Map<string, { hp: number; max_hp: number; alive: boolean }>();
    for (const b of update?.buildings ?? []) m.set(b.id, b);
    return m;
  }, [update]);

  const buildingPos = useMemo(() => {
    const m = new Map<string, { gx: number; gy: number; type: string }>();
    for (const b of buildings) m.set(b.id, { gx: b.gx, gy: b.gy, type: b.building_type });
    return m;
  }, [buildings]);

  // --- Deploy-Sperrzone (rot) ---------------------------------------------------
  // Dieselbe geteilte Regel, die der Server autoritativ durchsetzt (shared →
  // deployZone). Innenraum hinter dem geschlossenen Mauerring (Flood-Fill) +
  // kleiner Radius um freistehende Außen-Gebäude. Live-`alive` macht es dynamisch:
  // fällt eine Mauer (Bresche), öffnet sich der Innenraum dahinter (wie in Clash).
  // Stabile Alive-Signatur (nur Alive, kein HP) über die Gebäude in der stabilen
  // `buildings`-Reihenfolge. Alive ist die EINZIGE Live-Eingabe, die computeBlocked
  // auswertet (deployZone.ts:109 Mauern, :123 Außen-Radius). Der String ist wertgleich
  // über reine HP-Ticks (nur Zahlen ändern sich) und wechselt erst, wenn etwas stirbt
  // (Bresche/Einsturz) — genau dann, wenn sich die Sperrzone ändern kann.
  const deadSig = useMemo(() => {
    let s = '';
    for (const b of buildings) s += hpById.get(b.id)?.alive === false ? '0' : '1';
    return s;
  }, [buildings, hpById]);
  // Sperrzonen-Gebäude hängen an `deadSig` statt an der pro-Tick frischen `hpById`-
  // Referenz → nur EIN Neubau pro Tod statt pro Tick. Alive kommt positionsgleich aus
  // `deadSig` ('1' = lebend/fehlend, '0' = tot) — identische Semantik zu `?? true`.
  const zoneBuildings = useMemo<DeployZoneBuilding[]>(
    () =>
      buildings.map((b, i) => ({
        building_type: b.building_type,
        gx: b.gx,
        gy: b.gy,
        alive: deadSig[i] !== '0',
      })),
    [buildings, deadSig],
  );
  // Der Tap-Reject in handleTap liest stets den aktuellen Stand über diesen Ref.
  zoneBuildingsRef.current = zoneBuildings;
  // Alle gesperrten Kacheln zu EINEM Bild; es geht direkt an den UI-Thread.
  const zone = useSharedValue<SkPicture>(NO_ZONE);
  useEffect(() => {
    const tiles = deployBlockedTiles(zoneBuildings, gridWidth, gridHeight);
    const blocked = new Set(tiles.map((t) => t.gx * gridHeight + t.gy));
    const free = (gx: number, gy: number) =>
      gx < 0 || gy < 0 || gx >= gridWidth || gy >= gridHeight || !blocked.has(gx * gridHeight + gy);
    let fill = '';
    let edge = '';
    for (const { gx, gy } of tiles) {
      fill += tapTileDiamond(gx, gy) + ' ';
      // Außenkante: nur Kachelseiten, hinter denen keine gesperrte Kachel mehr liegt.
      const { x, y } = gridToScreen(gx, gy);
      const l = `${x - 32} ${y}`, r = `${x + 32} ${y}`, t = `${x} ${y - 16}`, b = `${x} ${y + 16}`;
      if (free(gx + 1, gy)) edge += `M${r}L${b}`;
      if (free(gx, gy + 1)) edge += `M${l}L${b}`;
      if (free(gx - 1, gy)) edge += `M${l}L${t}`;
      if (free(gx, gy - 1)) edge += `M${t}L${r}`;
    }
    zone.value = fill ? zonePicture(fill, edge) : NO_ZONE;
  }, [zoneBuildings, gridWidth, gridHeight, zone]);

  // --- Trigger aus dem Live-Update ableiten (Treffer, Zerstörung, Spawn, Tod) ---
  useEffect(() => {
    if (!update) return;
    // Aufsteigende Zahlen im Bildschirmraum → Weltpunkt inkl. Zoom umrechnen.
    const w2s = camApi.current?.worldToScreen ?? ((x: number, y: number) => ({ x, y }));

    // Gebäude: HP-Verlust → Funken/Flash/Schadenszahl; Zerstörung → Burst/Shake.
    const prev = prevB.current;
    if (prev) {
      for (const b of update.buildings) {
        const p = prev.get(b.id);
        if (!p) continue;
        const pos = buildingPos.get(b.id);
        if (!pos) continue;
        // Effekte am footprint-zentrierten Fuß (wie das Gebäude gezeichnet wird).
        const [cgx, cgy] = footprintCenter(pos.type, pos.gx, pos.gy);
        const c = gridToScreen(cgx, cgy);
        if (p.alive && !b.alive) {
          fx.mark('collapse', b.id);
          fx.mark('flash', b.id);
          fx.shake(pos.type === 'town_hall' ? 'town_hall_destroyed' : 'building_destroyed');
          playCue('destroy');
        } else if (b.hp < p.hp) {
          const dmg = Math.round(p.hp - b.hp);
          fx.emit('hitSpark', c.x, c.y - 12);
          fx.mark('flash', b.id);
          if (dmg > 0) {
            const crit = dmg >= 300;
            const s = w2s(c.x, c.y - 30);
            fx.text(crit ? `-${dmg}!` : `-${dmg}`, s.x, s.y, crit ? 'crit' : 'damage');
          }
          playCue('hit');
        }
      }
    }
    const nb = new Map<string, { hp: number; alive: boolean }>();
    for (const b of update.buildings) nb.set(b.id, { hp: b.hp, alive: b.alive });
    prevB.current = nb;

    // Einheiten: neue Angreifer → Deploy-Funken; Tod → kleiner Funke.
    const pu = prevU.current;
    const nu = new Map<string, { hp: number; x: number; y: number }>();
    for (const u of update.units) {
      const c = gridToScreen(u.x, u.y);
      if (!pu.has(u.id)) {
        if (u.side === 'attacker') {
          fx.mark('spawn', u.id);
          fx.emit('deploySpawn', c.x, c.y);
          playCue('deploy');
        }
      }
      nu.set(u.id, { hp: u.hp, x: u.x, y: u.y });
    }
    // Gefallene Einheiten (waren da, jetzt weg) → kurzer Funke am letzten Ort.
    for (const [id, last] of pu) {
      if (!nu.has(id)) {
        const c = gridToScreen(last.x, last.y);
        fx.emit('hitSpark', c.x, c.y);
        fx.keepAlive(FALL_MS); // sie fallen um und verblassen
      }
    }
    prevU.current = nu;
    fx.commit();
  }, [update, buildingPos, fx]);

  // Gebäude + Einheiten (nach den Triggern, damit Effekt-Startzeiten schon gesetzt sind).
  const scene = useBattleScene({ buildings, update, fx, effects, sheets, maxLevelFor, faction, unitSkins, anim, over, winner });

  // Kamera auf dem UI-Thread, inklusive Wackeln nach Einschlägen.
  const { transformSV } = camera;
  const { clock, shakeSV } = fx;
  const shakeCfg = useMemo(
    () => ({ decay: effects.screenshake.decay_per_frame, min: effects.screenshake.min_intensity }),
    [effects.screenshake],
  );
  const camTransform = useDerivedValue(() => {
    const o = shakeOffset(shakeSV.value, clock.value, shakeCfg);
    const c = transformSV.value;
    return [{ translateX: c.tx + o.x }, { translateY: c.ty + o.y }, { scale: c.zoom }];
  });
  return (
    <View style={{ width, height }}>
    <View
      {...camera.panHandlers}
      ref={camera.containerRef as React.Ref<React.ComponentRef<typeof View>>}
      style={StyleSheet.absoluteFill}
    >
      <BattleView
        season={season}
        width={width}
        height={height}
        zone={zone}
        camera={camTransform}
        scene={scene}
        sparks={fx.sparks}
        texts={fx.texts}
        anim={anim}
      />
    </View>
      {/* Außerhalb der Pan-View: Tipps auf die Knöpfe setzen keine Einheiten ab. */}
      <ZoomControls
        camera={zoomCamera}
        minZoom={minZoom}
        maxZoom={VILLAGE_ZOOM_MAX}
        overviewZoom={view.zoom}
        onOverview={onOverview}
        onHome={onCloser}
        homeHint="Mitte des Dorfs"
        homeIcon="suche"
        bottom={hud.bottom + 8}
      />
    </View>
  );
}
