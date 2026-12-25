import React, { useEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Canvas, Picture, createPicture, type SkImage, type SkPicture } from '@shopify/react-native-skia';
import { useDerivedValue, useFrameCallback, useSharedValue } from 'react-native-reanimated';
import { findUnitDefinition, isPureHealer, patientsOf, type DungeonReplay } from '@village-wars/shared';
import { rgba } from '../../rendering/effects/battleFx';
import { drawArena, frameArena, placeArena, type ArenaKit, type ArenaMemory, type ArenaUnit, type Troops, type View as ArenaView } from '../../rendering/dungeonScene';
import { preloadImages, useImages } from '../../rendering/imageCache';
import { recordFrame } from '../../rendering/pictureRing';
import { batched } from '../../rendering/uiValues';
import { hasUnitSheet, preloadUnitSheets, useUnitSheets } from '../../rendering/unitSheets';
import { useAppStore } from '../../store';
import { space } from '../../theme';
import { Bar } from '../ui/Bits';
import { GameButton } from '../ui/GameButton';
import { Icon, roleIcon } from '../ui/Icon';
import { ICONS } from '../ui/iconSources';
import { Loading } from '../ui/Panel';
import { Txt } from '../ui/Txt';
import { useBack } from '../ui/useBack';
import { ARENA } from './sceneSources';

/**
 * Spielt die Aufzeichnung einer Dungeon-Welle auf dem Kampfplatz ab: eigene Armee gegen
 * NPC-Gegner. Der Server hat den Kampf schon gerechnet, hier wird er nur gezeigt.
 * Nach dem Abspielen (oder „Überspringen") ruft die Ansicht onDone auf.
 */
interface Props {
  width: number;
  height: number;
  replay: DungeonReplay;
  isBoss: boolean;
  waveLabel: string;
  /** Angewandte Einheiten-Skins (eigene Einheiten) je `unit_type`. */
  unitSkins?: Record<string, { primary?: string; accent?: string }>;
  onDone: () => void;
}

const EMPTY = createPicture(() => undefined);
/** Schneller als in Echtzeit, aber so, dass man den Figuren folgen kann. */
const SPEED = 1.5;
const MIN_SECONDS = 6;
const MAX_SECONDS = 18;
/** Jubel am Ende, bevor das Ergebnis erscheint. */
const CHEER_MS = 1900;
const TICK_MS = 30;
const OWN_BAR = rgba('#4ADE80');
const FOE_BAR = rgba('#FF5A5A');
const FOE_BODY = rgba('#C8443E');
const OWN_BODY = '#3F7FDB';
const EDGE = rgba('#160F30');

/** Kampfplatz und Figuren vorab laden, solange der Spieler noch im Dungeon-Menü ist. */
export function preloadDungeonBattle(types: readonly string[]): void {
  void preloadImages([ARENA.src]);
  preloadUnitSheets(types);
}

interface Force { count: number; hp: number }

export function DungeonBattleView({ width, height, replay, isBoss, waveLabel, unitSkins, onDone }: Props): React.ReactElement {
  const insets = useSafeAreaInsets();
  const config = useAppStore((s) => s.config);
  const faction = useAppStore((s) => s.player?.faction);
  const calm = useAppStore((s) => s.reduceEffects);
  const frames = replay.frames;
  const first = frames[0];

  // --- Bilder ---------------------------------------------------------------------
  const types = useMemo(() => [...new Set((first?.units ?? []).map((u) => u.unit_type))], [first]);
  const sheets = useUnitSheets(types);
  const iconOf = useMemo(
    () => Object.fromEntries(types.map((t) => [t, ICONS[roleIcon(config && faction ? findUnitDefinition(config, t, faction)?.role : undefined)]])),
    [types, config, faction],
  );
  /** Heilerinnen: Sie zielen auf Verletzte der eigenen Seite statt auf den nächsten Gegner. */
  const healers = useMemo(() => new Set(types.filter((t) => {
    const def = config && faction ? findUnitDefinition(config, t, faction) : null;
    return def && isPureHealer({ dps: def.damage_per_second, hps: def.heal_per_second });
  })), [types, config, faction]);
  const sources = useMemo(() => [ARENA.src, ...new Set(Object.values(iconOf))], [iconOf]);
  const images = useImages(sources);
  const kit = useMemo<ArenaKit | null>(() => {
    const floor = images[0];
    if (!floor) return null;
    const icons: Record<number, SkImage> = {};
    sources.forEach((s, i) => { if (i > 0 && images[i]) icons[s] = images[i]!; });
    return { floor, w: ARENA.w, h: ARENA.h, top: ARENA.floor, fires: ARENA.fires, gate: ARENA.gate, icons };
  }, [images, sources]);
  // Erst anfangen, wenn alles da ist (sonst ständen kurz Scheiben statt Figuren da); spätestens nach 6 s trotzdem.
  const [late, setLate] = useState(false);
  useEffect(() => {
    const id = setTimeout(() => setLate(true), 6000);
    return () => clearTimeout(id);
  }, []);
  const ready = late || (kit !== null && types.every((t) => !hasUnitSheet(t) || sheets[`${t}|az135`]));

  // --- Ablauf (JS-Thread): je Aufzeichnungsbild die Einheiten an die Zeichenfläche geben ---
  const units = useSharedValue<ArenaUnit[]>([]);
  const goal = useSharedValue<ArenaView>({ x: 0, y: -40, zoom: 0.8 });
  const start = useSharedValue(0);
  const total = useMemo(() => {
    const sum = (side: string): Force => {
      const all = (first?.units ?? []).filter((u) => u.side === side);
      return { count: all.length, hp: all.reduce((n, u) => n + u.hp, 0) };
    };
    return { own: sum('player'), foe: sum('enemy') };
  }, [first]);
  const [force, setForce] = useState(total);
  const done = useRef(onDone);
  done.current = onDone;
  const ended = useRef(false);
  const finish = () => {
    if (ended.current) return;
    ended.current = true;
    done.current();
  };
  useBack(finish);

  useEffect(() => {
    if (!ready) return undefined;
    if (frames.length === 0) {
      const id = setTimeout(finish, 200);
      return () => clearTimeout(id);
    }
    const t0 = Date.now();
    start.value = t0;
    const lastT = frames[frames.length - 1]!.t;
    const speed = Math.max(Math.min(SPEED, Math.max(0.8, lastT / MIN_SECONDS)), lastT / MAX_SECONDS);
    const troops: Troops = { known: new Map(), raw: new Map(), shifts: new Map() };
    const skin: Record<string, ArenaUnit['body']> = {};
    let shown = -1;
    let timer: ReturnType<typeof setTimeout>;

    const show = (index: number, now: number) => {
      const last = index === frames.length - 1;
      const list = frames[index]!.units;
      units.value = placeArena(troops, list, {
        // Wer wen heilt, steht nicht in der Aufzeichnung: dieselbe Regel wie beim Server.
        patients: config ? patientsOf(config, list, (u) => u.hp) : null,
        healers, winner: last ? (replay.cleared ? 'player' : 'enemy') : null, boss: isBoss, fires: ARENA.fires, now,
        look: (type, own) => ({
          icon: iconOf[type] ?? 0, bar: own ? OWN_BAR : FOE_BAR, head: OWN_BAR, outline: EDGE,
          body: own ? (skin[type] ??= rgba(unitSkins?.[type]?.primary ?? OWN_BODY)) : FOE_BODY,
        }),
      });
      if (!calm && units.value.length > 0) goal.value = frameArena(units.value, width, height);
      const next = { own: { count: 0, hp: 0 }, foe: { count: 0, hp: 0 } };
      for (const u of list) {
        const f = u.side === 'player' ? next.own : next.foe;
        f.count++;
        f.hp += u.hp;
      }
      setForce(next);
    };

    const tick = () => {
      const now = Date.now() - t0;
      const simT = (now / 1000) * speed;
      let i = Math.max(0, shown);
      while (i < frames.length - 1 && frames[i + 1]!.t <= simT) i++;
      if (i !== shown) {
        shown = i;
        show(i, now);
      }
      if (shown === frames.length - 1) {
        timer = setTimeout(finish, CHEER_MS);
        return;
      }
      timer = setTimeout(tick, Math.max(16, ((frames[shown + 1]!.t - simT) / speed) * 1000));
    };
    tick();
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, frames]);

  // --- Zeichnen (UI-Thread) ---------------------------------------------------------
  const clock = useSharedValue(1);
  useFrameCallback(() => {
    'worklet';
    if (start.value === 0) return;
    const now = Date.now() - start.value + 1;
    if (now - clock.value >= TICK_MS || now < clock.value) clock.value = now;
  });
  const ring = useSharedValue<SkPicture[]>([]);
  const memory = useSharedValue<ArenaMemory>({ walkers: {}, born: {}, bars: {}, view: null, last: 0 });
  const picture = useDerivedValue(() => {
    const t = clock.value;
    const list = units.value;
    // Der allererste Durchlauf rechnet im JS-Thread, dort lässt sich das Gedächtnis nicht füllen.
    if (!kit || !Object.isExtensible(memory.value)) return EMPTY;
    return recordFrame(ring.value, (canvas) => {
      'worklet';
      drawArena(canvas, kit, list, sheets, memory.value, goal.value, width, height, t, calm);
    });
  });

  return (
    <View style={[styles.overlay, { width, height }]}>
      <Canvas style={{ width, height }}><Picture picture={batched(picture)} /></Canvas>
      {ready ? null : <View style={[StyleSheet.absoluteFill, styles.wait]}><Loading>Die Tore öffnen sich …</Loading></View>}
      <View style={[styles.top, { paddingTop: insets.top + 6 }]} pointerEvents="box-none">
        <View style={styles.row} pointerEvents="box-none">
          <Icon name={isBoss ? 'totenkopf' : 'dungeon'} size={38} />
          <Txt v="title" tone="white" edge style={styles.fill} numberOfLines={1}>{waveLabel}</Txt>
          <GameButton title="Überspringen" tone="blue" size="sm" onPress={finish} />
        </View>
        <View style={styles.row} pointerEvents="none">
          <Side name="Deine Armee" now={force.own} full={total.own} color="#3F7FDB" />
          <Icon name="angriff" size={30} />
          <Side name={isBoss ? 'Endboss' : 'Gegner'} now={force.foe} full={total.foe} color="#D8453C" />
        </View>
      </View>
    </View>
  );
}

/** Stärke einer Seite: Lebenspunkte als Balken, dazu wie viele noch stehen. */
function Side({ name, now, full, color }: { name: string; now: Force; full: Force; color: string }): React.ReactElement {
  return <Bar value={now.hp} max={Math.max(0.01, full.hp)} height={24} color={color} label={`${name}: ${now.count}`} style={styles.side} />;
}

const styles = StyleSheet.create({
  overlay: { backgroundColor: '#1B1436', overflow: 'hidden' },
  top: {
    position: 'absolute', left: 0, right: 0, top: 0, gap: 6, paddingHorizontal: space.md, paddingBottom: space.xl,
    backgroundImage: 'linear-gradient(180deg, rgba(16,10,40,0.82) 0%, rgba(16,10,40,0.44) 64%, rgba(16,10,40,0) 100%)',
  },
  wait: { justifyContent: 'center' },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  fill: { flex: 1 },
  side: { flex: 1, backgroundColor: 'rgba(20,12,44,0.86)' },
});
