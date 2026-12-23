import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, StyleSheet, View, useWindowDimensions } from 'react-native';
import { Canvas, FilterMode, MipmapMode, Picture, Skia, createPicture, useFont, type SkImage, type SkPicture } from '@shopify/react-native-skia';
import Animated, { FadeInDown, FadeInLeft, FadeInRight, useDerivedValue, useFrameCallback, useSharedValue } from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { armyCapacity, findUnitDefinition, housingUsed, mapSeasonAt, type BattleSetupPayload, type GameConfig } from '@village-wars/shared';
import { useAppStore } from '../../store';
import { colors, fontSources, fonts, gradient, radius, shadows, space } from '../../theme';
import { playCue } from '../../rendering/effects';
import { preloadBuildingLevels } from '../../rendering/humanBuildingAssets';
import { GROUND_PALETTES } from '../../rendering/groundShader';
import { cachedImage, preloadImages, useImages } from '../../rendering/imageCache';
import { BANNER, STAGE, STAGE_MS, drawMatchScene, makeSceneKit, type SceneKit, type StageName } from '../../rendering/matchScene';
import { recordFrame } from '../../rendering/pictureRing';
import { SeasonDrift } from '../../rendering/seasonDrift';
import { batched } from '../../rendering/uiValues';
import { Bar } from '../ui/Bits';
import { GameButton } from '../ui/GameButton';
import { BuildingPicture, Icon, UnitPicture } from '../ui/Icon';
import { ErrorBar } from '../ui/Panel';
import { PORTRAITS } from '../ui/portraitSources';
import { Txt } from '../ui/Txt';
import { useBack } from '../ui/useBack';
import { ISLANDS, PICTURE_WIDTH, SCENE, TOWN_HALLS, type Island } from './sceneSources';

const EMPTY = createPicture(() => undefined);
const clampLevel = (n: number) => Math.min(10, Math.max(1, Math.round(n)));

/** Dörfer auf den vorbeiziehenden Inseln: drei Gebäude neben dem Rathaus. */
const VILLAGES = [
  ['barracks', 'storage_gold', 'cannon'],
  ['lumber_camp', 'quarry', 'watchtower'],
  ['hero_hall', 'gold_mine', 'cannon'],
  ['research_lab', 'storage_stone', 'watchtower'],
] as const;
/** Welche Gebäude des Gegners auf seiner Insel stehen (links, rechts, vorn): das erste vorhandene. */
const FOE_PICKS = [
  ['hero_hall', 'barracks', 'research_lab', 'clan_castle', 'lumber_camp', 'storage_wood'],
  ['storage_gold', 'gold_mine', 'storage_stone', 'quarry', 'trade_post'],
  ['cannon', 'watchtower', 'storage_wood', 'lumber_camp'],
] as const;

interface Village { island: number; hall: number; others: (string | null)[] }

const villagesFor = (level: number): Village[] =>
  VILLAGES.map((v, i) => {
    const hall = clampLevel(level + [0, 1, -1, 0][i]!);
    return { island: i % 3, hall, others: v.map((b) => `${b}_${hall}`) };
  });

/** Alle Bilder, die schon vor dem Gegner feststehen. */
const ownSources = (islands: readonly Island[], villages: readonly Village[], level: number): number[] =>
  [...Object.values(SCENE).map((s) => s.src), ...new Set(villages.flatMap((v) => villageSources(islands[v.island]!, v))), TOWN_HALLS[level - 1]!.src];

/** Alle Bilder eines Dorfs: Insel, Rathaus, drei Gebäude. */
const villageSources = (isl: Island, v: Village): number[] =>
  [isl.src, TOWN_HALLS[v.hall - 1]!.src, ...v.others.flatMap((k) => (k && PORTRAITS[k] ? [PORTRAITS[k]!] : []))];

/** Insel mit Dorf einmal aufnehmen (1000 Einheiten breit). */
function recordIsland(isl: Island, v: Village, get: (src: number) => SkImage | null): { pic: SkPicture; ratio: number } | null {
  const land = get(isl.src);
  if (!land) return null;
  const H = 1000 / isl.ratio;
  const paint = Skia.Paint();
  paint.setAntiAlias(true);
  const pic = createPicture((c) => {
    const draw = (im: SkImage, x: number, y: number, w: number, h: number) =>
      c.drawImageRectOptions(im, Skia.XYWHRect(0, 0, im.width(), im.height()), Skia.XYWHRect(x, y, w, h), FilterMode.Linear, MipmapMode.None, paint);
    draw(land, 0, 0, 1000, H);
    isl.slots.forEach(([id, x, y, w], i) => {
      const key = id === 'town_hall' ? null : v.others[i - 1];
      const im = id === 'town_hall' ? get(TOWN_HALLS[v.hall - 1]!.src) : key ? get(PORTRAITS[key] ?? -1) : null;
      if (!im) return;
      // Die Zeichnung füllt ihr quadratisches Bild nicht immer: auf die Standfläche umrechnen.
      const width = (w * 1000) / (key ? (PICTURE_WIDTH[key] ?? 1) : 1);
      const height = (width * im.height()) / im.width();
      draw(im, x * 1000 - width / 2, y * H - height, width, height);
    });
  }, Skia.XYWHRect(-60, -400, 1120, H + 460));
  return { pic, ratio: isl.ratio };
}

/** Ein Satz unter der Überschrift, der nach und nach wechselt. Nur was im Spiel wirklich so ist. */
const TIPS = [
  'Ritter greifen zuerst Türme und Kanonen an.',
  'Deine Truppen suchen sich Lücken in der Mauer.',
  'Mauern zählen nicht zur Zerstörung, nur Gebäude.',
  'Fällt das letzte Gebäude, hast du sofort gewonnen.',
  'Im Kampf kannst du mit zwei Fingern zoomen.',
];

/** Waffengattung einer eigenen Einheit (Ersatzbild, solange sie keine Grafik hat). */
const roleOf = (config: GameConfig, type: string): string | undefined =>
  findUnitDefinition(config, type, useAppStore.getState().player!.faction)?.role;

/** Zähler am Bild, z. B. „×12". */
function Count({ children, picture }: { children: number; picture: React.ReactElement }): React.ReactElement {
  return (
    <View style={styles.count}>
      {picture}
      <Txt v="label" tone="white" edge>×{children}</Txt>
    </View>
  );
}

/** Bilder der Suche im Dorf vorab laden, damit der Ballon beim Antippen von „Angriff" sofort da ist. */
export function preloadMatchIntro(config: GameConfig, villageLevel: number): void {
  const level = clampLevel(villageLevel);
  const islands = ISLANDS[mapSeasonAt(config.effects.map_season, new Date())];
  void preloadImages(ownSources(islands, villagesFor(level), level));
}

/** Text und Bedienung während der Suche; nur dieser Teil erneuert sich jede Sekunde. */
function SearchPanel({ config, level, mode, foeLevel, onCancel }: {
  config: GameConfig; level: number; mode: 'solo' | 'clan_war' | 'friendly'; /** Rathaus des Gegners, sobald er feststeht. */ foeLevel: number | null; onCancel: () => void;
}): React.ReactElement {
  const insets = useSafeAreaInsets();
  const found = foeLevel !== null;
  const units = useAppStore((s) => s.army?.units);
  const error = useAppStore((s) => s.battleError);
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (found) return undefined;
    const t0 = Date.now();
    const id = setInterval(() => setSeconds(Math.floor((Date.now() - t0) / 1000)), 1000);
    return () => clearInterval(id);
  }, [found]);

  const rule = config.pvp.matchmaking;
  const spread = rule.expansions.reduce((n, e) => (seconds >= e.after_seconds ? Math.max(n, e.tolerance_town_hall) : n), rule.base_tolerance_town_hall);
  const from = clampLevel(level - spread), to = clampLevel(level + spread);
  const left = Math.max(0, rule.bot_after_seconds - seconds);
  const solo = mode === 'solo';
  const title = found ? 'Gegner gefunden!' : solo ? 'Suche Gegner' : mode === 'clan_war' ? 'Clankrieg' : 'Freundschaftskampf';
  const list = (units ?? []).filter((u) => u.quantity > 0);

  return (
    <>
      <View style={[styles.head, { paddingTop: insets.top + space.md }]} pointerEvents="none" accessibilityLiveRegion="polite">
        <Animated.View key={title} entering={FadeInDown.duration(220)}>
          <Txt v="display" tone={found ? 'gold' : 'white'} edge center>{title}</Txt>
        </Animated.View>
        <View style={styles.range}>
          <Icon name="haus" size={22} />
          <Txt v="label" tone="white" edge>
            {found ? `Rathaus ${foeLevel}` : !solo ? 'Dein Gegner wird vorbereitet' : from === to ? `Rathaus ${from}` : `Rathaus ${from} bis ${to}`}
          </Txt>
        </View>
      </View>
      {found ? null : (
        <View style={[styles.panel, { paddingBottom: insets.bottom + space.md }]}>
          <View style={styles.panelRow}>
            <View style={styles.army} accessible accessibilityLabel={`Deine Armee: ${housingUsed(config, list)} von ${armyCapacity(config, level)} Plätzen`}>
              {list.slice(0, 4).map((u) => (
                <View key={u.unit_type} style={styles.unit}>
                  <UnitPicture type={u.unit_type} role={roleOf(config, u.unit_type)} size={44} />
                  <Txt v="label" tone="white" edge style={styles.unitCount}>{u.quantity}</Txt>
                </View>
              ))}
            </View>
            <GameButton title="Abbrechen" tone="red" onPress={onCancel} />
          </View>
          {solo ? <Bar value={seconds} max={rule.bot_after_seconds} height={22} color="#2F68BE" label={left > 0 ? `Kampf startet spätestens in ${left} s` : 'Gleich geht es los'} /> : null}
          <Txt v="small" tone="soft" center numberOfLines={2}>{TIPS[Math.floor(seconds / 6) % TIPS.length]}</Txt>
          <ErrorBar message={error} onClose={() => useAppStore.setState({ battleError: null })} />
        </View>
      )}
    </>
  );
}

interface Side { name: string; info: string; note: React.ReactNode; chips: React.ReactElement[] }

/** Name, Rathaus und Truppen neben dem Banner. */
function VersusText({ side, foe, w, h }: { side: Side; foe?: boolean; w: number; h: number }): React.ReactElement {
  const box = foe
    ? { left: space.md, width: w * (BANNER.foeX - BANNER.width / 2) - space.lg, top: h * BANNER.foeY - 92 }
    : { left: w * (BANNER.ownX + BANNER.width / 2) + space.xs, width: w * (1 - BANNER.ownX - BANNER.width / 2) - space.lg, top: h * BANNER.ownY - 92 };
  return (
    <Animated.View entering={(foe ? FadeInLeft : FadeInRight).delay(360).duration(260)} style={[styles.side, box]}>
      <Txt v="display" tone="white" edge numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.5}>{side.name}</Txt>
      <Txt v="heading" tone="white" edge>{side.info}</Txt>
      {side.note}
      <View style={styles.chips}>{side.chips}</View>
    </Animated.View>
  );
}

interface Props {
  config: GameConfig;
  setup: BattleSetupPayload | null;
  mode: 'solo' | 'clan_war' | 'friendly';
  reduceEffects: boolean;
  onCancel: () => void;
  /** Der Wolkenvorhang ist zu: Jetzt darf darunter die Kampfkarte entstehen. */
  onCovered: () => void;
  onDone: () => void;
}

/** Gegnersuche, Gegenüberstellung und Wolkenvorhang vor dem Kampf. Tippen überspringt die Gegenüberstellung. */
export function MatchIntro({ config, setup, mode, reduceEffects, onCancel, onCovered, onDone }: Props): React.ReactElement {
  const { width: w, height: h } = useWindowDimensions();
  const player = useAppStore((s) => s.player)!;
  const units = useAppStore((s) => s.army?.units);
  const level = clampLevel(player.village_level);
  const season = useMemo(() => mapSeasonAt(config.effects.map_season, new Date()), [config]);

  // --- Ablauf -------------------------------------------------------------------
  const [stage, setStage] = useState<StageName>('search');
  const begun = useRef(Date.now());
  const ready = setup !== null;
  useEffect(() => {
    if (!ready || stage !== 'search') return undefined;
    const wait = reduceEffects ? 0 : Math.max(0, begun.current + (mode === 'solo' ? STAGE_MS.search : 1200) - Date.now());
    const id = setTimeout(() => setStage(reduceEffects ? 'versus' : 'found'), wait);
    return () => clearTimeout(id);
  }, [ready, stage, reduceEffects, mode]);
  const calls = useRef({ onCovered, onDone });
  calls.current = { onCovered, onDone };
  useEffect(() => {
    if (stage === 'search') return undefined;
    if (stage === 'found') playCue('reward');
    if (stage === 'versus') playCue('boss');
    const next: Record<Exclude<StageName, 'search'>, () => void> = {
      found: () => setStage('versus'),
      versus: () => (reduceEffects ? (calls.current.onCovered(), calls.current.onDone()) : setStage('close')),
      // Zwei Schritte: erst die Karte bauen lassen (hält JS kurz an), dann die Wolken öffnen.
      close: () => {
        calls.current.onCovered();
        later.current = setTimeout(() => setStage('open'), 260);
      },
      open: () => calls.current.onDone(),
    };
    const later = { current: null as ReturnType<typeof setTimeout> | null };
    const id = setTimeout(next[stage], STAGE_MS[stage]);
    return () => {
      clearTimeout(id);
      if (later.current) clearTimeout(later.current);
    };
  }, [stage, reduceEffects]);
  useBack(stage === 'search' ? onCancel : () => undefined);

  // --- Bilder -------------------------------------------------------------------
  const villages = useMemo(() => villagesFor(level), [level]);
  const foe = useMemo<Village | null>(() => {
    if (!setup) return null;
    const of = (t: string) => setup.buildings.filter((b) => b.building_type === t).sort((a, b) => b.level - a.level)[0];
    return {
      island: 1,
      hall: clampLevel(of('town_hall')?.level ?? level),
      others: FOE_PICKS.map((list) => {
        const b = list.map(of).find(Boolean);
        return b ? `${b.building_type}_${clampLevel(b.level)}` : null;
      }),
    };
  }, [setup, level]);
  // Die Gebäude des Gegners laden schon jetzt, damit hinter den Wolken alles fertig ist.
  useEffect(() => {
    if (setup) preloadBuildingLevels(setup.buildings.filter((b) => b.building_type !== 'wall').map((b) => ({ type: b.building_type, level: b.level })));
  }, [setup]);
  const islands = ISLANDS[season];
  const sceneSources = useMemo(() => ownSources(islands, villages, level), [islands, villages, level]);
  const foeSources = useMemo(() => (foe ? villageSources(islands[foe.island]!, foe) : []), [foe, islands]);
  const sceneImages = useImages(sceneSources);
  const foeImages = useFoeImages(foeSources);
  const font = useFont(fontSources[fonts.display], 40);
  const kit = useMemo<SceneKit | null>(() => {
    const table = new Map<number, SkImage | null>();
    sceneSources.forEach((s, i) => table.set(s, sceneImages[i] ?? null));
    foeSources.forEach((s, i) => { if (foeImages[i]) table.set(s, foeImages[i]!); });
    const get = (s: number) => table.get(s) ?? null;
    const part = (n: keyof typeof SCENE) => get(SCENE[n].src);
    const need = [part('ballon_hinten'), part('spaeher'), part('ballon_vorn'), part('flamme'), part('fernrohr'), part('wolke_a'), part('wolke_b'), part('wolke_c'), part('banner_blau'), part('banner_rot'), part('schwerter'), get(TOWN_HALLS[level - 1]!.src)];
    if (need.some((x) => !x)) return null;
    const [back, scout, front, flame, ring, ca, cb, cc, bannerOwn, bannerFoe, swords, townOwn] = need as SkImage[];
    const land = villages.map((v) => recordIsland(islands[v.island]!, v, get)).filter((x) => x !== null);
    return makeSceneKit(
      w, h,
      { back: back!, scout: scout!, front: front!, flame: flame!, ring: ring!, clouds: [ca!, cb!, cc!], bannerOwn: bannerOwn!, bannerFoe: bannerFoe!, swords: swords!, townOwn: townOwn!, townFoe: foe ? get(TOWN_HALLS[foe.hall - 1]!.src) : null },
      land, foe ? recordIsland(islands[foe.island]!, foe, get) : null, font, GROUND_PALETTES[season].grass,
    );
  }, [sceneImages, foeImages, sceneSources, foeSources, villages, foe, islands, level, w, h, font, season]);

  // --- Uhr (UI-Thread) ------------------------------------------------------------
  const clock = useSharedValue(1);
  const pending = useSharedValue(0);
  const stageSV = useSharedValue<number>(STAGE.search);
  const seen = useSharedValue<{ stage: number; since: number }>({ stage: STAGE.search, since: 0 });
  useEffect(() => {
    stageSV.value = STAGE[stage];
  }, [stage, stageSV]);
  useFrameCallback((info) => {
    'worklet';
    const p = pending.value + Math.min(50, info.timeSincePreviousFrame ?? 0);
    const changed = stageSV.value !== seen.value.stage;
    // Suche ruhig mit gut 30 Bildern je Sekunde, Sprung, Aufprall und Wolken mit voller Bildrate.
    if (!changed && stageSV.value === STAGE.search && p < 30) {
      pending.value = p;
      return;
    }
    pending.value = 0;
    if (changed) seen.value = { stage: stageSV.value, since: clock.value };
    clock.value += p;
  }, !reduceEffects);
  const ring = useSharedValue<SkPicture[]>([]);
  const picture = useDerivedValue(() => {
    const t = clock.value;
    const now = stageSV.value;
    // Der allererste Durchlauf rechnet im JS-Thread, dort lässt sich `ring` nicht füllen.
    if (!kit || !Object.isExtensible(ring.value)) return EMPTY;
    return recordFrame(ring.value, (canvas) => {
      'worklet';
      // „Effekte reduzieren": ruhendes Bild, jeder Abschnitt im Endzustand
      if (reduceEffects) drawMatchScene(canvas, kit, 5200, now, now === STAGE.search ? 0 : -9000);
      else drawMatchScene(canvas, kit, t, seen.value.stage, seen.value.since);
    });
  });

  // --- Texte ----------------------------------------------------------------------
  const factionName = (id: string) => config.factions[id as keyof typeof config.factions]?.display_name ?? id;
  const own: Side = {
    name: player.username,
    info: `Rathaus ${level}`,
    note: <View style={styles.note}><Icon name="rangliste" size={22} /><Txt v="heading" tone="white" edge>{player.trophies}</Txt></View>,
    chips: (units ?? []).filter((u) => u.quantity > 0).slice(0, 4).map((u) => (
      <Count key={u.unit_type} picture={<UnitPicture type={u.unit_type} role={roleOf(config, u.unit_type)} size={38} />}>{u.quantity}</Count>
    )),
  };
  const enemy: Side | null = setup && foe && {
    name: setup.defender_username,
    info: `Rathaus ${foe.hall}`,
    note: <Txt v="small" tone="white" edge>{factionName(setup.defender_faction)}{setup.is_bot ? ' · Übungsgegner' : ''}</Txt>,
    chips: (['cannon', 'watchtower', 'wall'] as const).flatMap((t) => {
      const all = setup.buildings.filter((b) => b.building_type === t);
      if (all.length === 0) return [];
      return [<Count key={t} picture={<BuildingPicture type={t} level={Math.max(...all.map((b) => b.level))} size={38} />}>{all.length}</Count>];
    }),
  };
  const searching = stage === 'search' || stage === 'found';

  return (
    <View style={[StyleSheet.absoluteFill, styles.layer, stage !== 'open' && { backgroundColor: GROUND_PALETTES[season].grass.sea }]} pointerEvents={stage === 'open' ? 'none' : 'auto'}>
      <Canvas style={StyleSheet.absoluteFill}>
        <Picture picture={batched(picture)} />
        {searching && !reduceEffects ? <SeasonDrift season={season} width={w} height={h} clock={clock} /> : null}
      </Canvas>
      {searching ? <SearchPanel config={config} level={level} mode={mode} foeLevel={stage === 'found' && foe ? foe.hall : null} onCancel={onCancel} /> : null}
      {stage === 'versus' && enemy ? (
        <Pressable
          style={StyleSheet.absoluteFill}
          onPress={() => (reduceEffects ? (onCovered(), onDone()) : setStage('close'))}
          accessibilityRole="button"
          accessibilityLabel={`${own.name} gegen ${enemy.name}, ${enemy.info}. Tippen, um zum Dorf zu gehen.`}
        >
          <VersusText side={own} w={w} h={h} />
          <VersusText side={enemy} foe w={w} h={h} />
        </Pressable>
      ) : null}
    </View>
  );
}

/** Bilder, deren Liste erst mit dem Gegner feststeht (useImages braucht eine feste Liste). */
function useFoeImages(sources: readonly number[]): readonly (SkImage | null)[] {
  const [state, setState] = useState<{ sources: readonly number[]; images: readonly (SkImage | null)[] }>({ sources: [], images: [] });
  useEffect(() => {
    if (sources.length === 0) return undefined;
    let alive = true;
    void preloadImages(sources).then(() => {
      if (alive) setState({ sources, images: sources.map(cachedImage) });
    });
    return () => {
      alive = false;
    };
  }, [sources]);
  return state.images;
}

const styles = StyleSheet.create({
  layer: { zIndex: 40, overflow: 'hidden' },
  head: {
    position: 'absolute', left: 0, right: 0, top: 0, alignItems: 'center', gap: 4, paddingHorizontal: space.md, paddingBottom: space.xxl,
    backgroundImage: 'linear-gradient(180deg, rgba(10,24,56,0.72) 0%, rgba(10,24,56,0.36) 62%, rgba(10,24,56,0) 100%)',
  },
  range: { flexDirection: 'row', alignItems: 'center', gap: 6, height: 32, paddingHorizontal: space.md, borderRadius: radius.full, backgroundColor: colors.glass, borderWidth: 1.5, borderColor: '#4A76BC' },
  panel: {
    position: 'absolute', left: 0, right: 0, bottom: 0, gap: space.sm, padding: space.md,
    backgroundColor: colors.paper, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, borderTopWidth: 3, borderTopColor: colors.gold,
  },
  panelRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  army: { flex: 1, flexDirection: 'row', gap: 6 },
  unit: { alignItems: 'center', justifyContent: 'center', width: 54, height: 54, borderRadius: radius.md, borderWidth: 1.5, borderColor: '#1B3F7C', backgroundColor: '#2F68BE', backgroundImage: gradient('#6EA8F5', '#2F68BE'), boxShadow: shadows.card, overflow: 'hidden' },
  unitCount: { position: 'absolute', right: 4, bottom: 0 },
  side: { position: 'absolute', gap: 5 },
  note: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 4 },
  count: { flexDirection: 'row', alignItems: 'center', gap: 2, paddingRight: 8, paddingLeft: 3, height: 42, borderRadius: radius.md, backgroundColor: 'rgba(13,29,64,0.46)' },
});
