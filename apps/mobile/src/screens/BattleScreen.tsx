import React, { useEffect, useMemo, useState } from 'react';
import { useShallow } from 'zustand/react/shallow';
import { ActivityIndicator, StyleSheet, View, type LayoutChangeEvent } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { getBuildingMaxLevel } from '@village-wars/shared';
import { useAppStore } from '../store';
import { colors, gradient, radius, space } from '../theme';
import { BattleCanvas, type BattleCanvasProps } from '../components/battle/BattleCanvas';
import { BattleResultOverlay } from '../components/battle/BattleResultOverlay';
import { DEPLOY_BAR, DeployBar } from '../components/battle/DeployBar';
import { MatchIntro } from '../components/battle/MatchIntro';
import { Bar, Chip } from '../components/ui/Bits';
import { confirm } from '../components/ui/ConfirmDialog';
import { GameButton } from '../components/ui/GameButton';
import { Icon, type IconName } from '../components/ui/Icon';
import { ErrorBar } from '../components/ui/Panel';
import { Txt } from '../components/ui/Txt';
import { useBack } from '../components/ui/useBack';
import { preloadUnitSheets } from '../rendering/unitSheets';

function fmtTime(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

/** Kampfkarte am Live-Stand. Nur sie erneuert sich bei jeder Server-Meldung (5/s), nicht die Bedienung. */
function LiveCanvas(props: Omit<BattleCanvasProps, 'update'>): React.ReactElement {
  const update = useAppStore((s) => s.battleUpdate);
  return <BattleCanvas {...props} update={update} />;
}

/**
 * Gegner, Restzeit und Zerstörung. Hängt nur an der Sekunde: Die Zerstörung rückt mit der Uhr
 * vor (1/s), denn jede Änderung hier zeichnet das ganze Fenster neu und kostet Leistung.
 */
const BattleTop = React.memo(function BattleTop({ name, info, duration, fighting, onSurrender }: {
  name: string; info: string; duration: number; fighting: boolean; onSurrender: () => void;
}): React.ReactElement {
  const insets = useSafeAreaInsets();
  const seconds = useAppStore((s) => Math.floor(s.battleUpdate?.timer ?? duration));
  const destruction = useAppStore.getState().battleUpdate?.destruction_pct ?? 0;
  return (
    <View style={[styles.top, { paddingTop: insets.top + 6 }]} pointerEvents="box-none">
      <View style={styles.topRow} pointerEvents="box-none">
        <View style={styles.names}>
          <Txt v="heading" tone="white" edge numberOfLines={1}>{name}</Txt>
          <Txt v="small" tone="blueSoft" edge numberOfLines={1}>{info}</Txt>
        </View>
        <View style={styles.timer} accessible accessibilityLabel={`Restzeit ${fmtTime(seconds)}`}>
          <Icon name="zeit" size={24} />
          <Txt v="title" tone={seconds <= 30 && fighting ? 'gold' : 'white'} edge style={styles.timerText}>{fmtTime(seconds)}</Txt>
        </View>
        {fighting ? <GameButton title="Aufgeben" icon="fahne" tone="red" size="sm" onPress={onSurrender} /> : null}
      </View>
      <View style={styles.destruction} pointerEvents="none">
        <Icon name="zerstoerung" size={28} />
        <Bar value={destruction} max={100} height={22} color="#F2711C" label={`Zerstörung ${destruction} %`} style={styles.bar} />
      </View>
    </View>
  );
});

/** Obere Bedienung und Vorbereitungs-Fenster ohne Geräterand. */
const TOP = 92;
const SETUP = 170;
/** Nach einem Sieg jubeln erst die eigenen Einheiten, dann kommt das Ergebnis. */
const CHEER_MS = 1900;

/** Warten und Abbrechen: ein Symbol, ein Satz, ein Knopf. */
function Notice({ icon, title, hint, error, busy, button, onPress }: {
  icon: IconName; title: string; hint?: string; error?: string | null; busy?: boolean; button: string; onPress: () => void;
}): React.ReactElement {
  return (
    <View style={styles.center}>
      <Icon name={icon} size={110} />
      <Txt v="title" tone="white" edge center>{title}</Txt>
      {hint ? <Txt tone="blueSoft" center>{hint}</Txt> : null}
      {busy ? <ActivityIndicator size="large" color={colors.gold} /> : null}
      <ErrorBar message={error} onClose={() => useAppStore.setState({ battleError: null })} style={styles.noticeError} />
      <GameButton title={button} tone={busy ? 'red' : 'blue'} onPress={onPress} />
    </View>
  );
}

export function BattleScreen(): React.ReactElement {
  const {
    config,
    player,
    army,
    battlePhase,
    battleSetup,
    battleMode,
    battleEnded,
    deployReserve,
    selectedDeployType,
    battleError,
    cancelMatchmaking,
    startBattle,
    setDeployType,
    deployAt,
    surrenderBattle,
    leaveBattle,
    reduceEffects,
    activeSkins,
  } = useAppStore(
    useShallow((s) => ({
      config: s.config,
      player: s.player,
      army: s.army,
      battlePhase: s.battlePhase,
      battleSetup: s.battleSetup,
      battleMode: s.battleMode,
      battleEnded: s.battleEnded,
      deployReserve: s.deployReserve,
      selectedDeployType: s.selectedDeployType,
      battleError: s.battleError,
      cancelMatchmaking: s.cancelMatchmaking,
      startBattle: s.startBattle,
      setDeployType: s.setDeployType,
      deployAt: s.deployAt,
      surrenderBattle: s.surrenderBattle,
      leaveBattle: s.leaveBattle,
      reduceEffects: s.reduceEffects,
      activeSkins: s.activeSkins,
    })),
  );

  // Schon während der Gegnersuche laden, damit der Kampf ohne Ladepause startet.
  const armyTypes = army?.units.map((u) => u.unit_type).join('|') ?? '';
  useEffect(() => preloadUnitSheets(armyTypes.split('|')), [armyTypes]);

  // Suche und Gegenüberstellung liegen über allem; die Karte entsteht erst hinter dem Wolkenvorhang.
  const [intro, setIntro] = useState<'full' | 'covered' | 'done'>(battlePhase === 'searching' ? 'full' : 'done');
  const early = battlePhase === 'searching' || battlePhase === 'setup';

  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  const onLayout = (e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    setSize({ w: width, h: height });
  };

  const insets = useSafeAreaInsets();
  const setup = battlePhase === 'setup';
  const hudTop = insets.top + TOP;
  const hudBottom = insets.bottom + (setup ? SETUP : DEPLOY_BAR);
  const hud = useMemo(() => ({ top: hudTop, bottom: hudBottom }), [hudTop, hudBottom]);

  const askSurrender = () =>
    confirm({
      title: 'Kampf aufgeben?', icon: 'fahne', yes: 'Aufgeben', tone: 'red', no: 'Weiter', onYes: surrenderBattle,
      text: 'Der Kampf endet sofort. Bis dahin läuft er weiter.',
    });
  const [cheered, setCheered] = useState(false);
  const cheering = battlePhase === 'ended' && battleEnded?.result === 'attacker_win' && !reduceEffects && !cheered;
  useEffect(() => {
    if (battlePhase !== 'ended') { setCheered(false); return undefined; }
    const id = setTimeout(() => setCheered(true), CHEER_MS);
    return () => clearTimeout(id);
  }, [battlePhase]);

  // Zurück-Taste: vor dem Kampf ins Dorf, im Kampf erst nachfragen, im Jubel gleich zum Ergebnis (Suche und Ergebnis regeln das selbst).
  useBack(battlePhase === 'fighting' ? askSurrender : cheering ? () => setCheered(true) : battlePhase === 'aborted' || (setup && intro === 'done') ? leaveBattle : undefined);

  if (!config || !player) return <View style={styles.center}><ActivityIndicator size="large" color={colors.gold} /></View>;

  const introLayer = early && intro !== 'done' ? (
    <MatchIntro
      key="intro"
      config={config}
      setup={battleSetup}
      mode={battleMode}
      reduceEffects={reduceEffects}
      onCancel={battlePhase === 'searching' ? cancelMatchmaking : leaveBattle}
      onCovered={() => setIntro('covered')}
      onDone={() => setIntro('done')}
    />
  ) : null;
  if (introLayer && intro === 'full') return <View style={styles.container} onLayout={onLayout}>{introLayer}</View>;
  if (!battleSetup) {
    return <Notice icon="angriff" title="Bereite Kampf vor …" error={battleError} busy button="Zurück" onPress={leaveBattle} />;
  }
  if (battlePhase === 'aborted') {
    // Server kennt den Kampf nicht mehr (Verbindungswechsel / ersetzt): nur
    // noch zurück ins Dorf — Start/Aufgeben würden ins Leere gehen.
    return <Notice icon="fahne" title="Kampf nicht mehr aktiv" hint={battleError ?? 'Der Server kennt diesen Kampf nicht mehr.'} button="Zurück zum Dorf" onPress={leaveBattle} />;
  }

  const maxLevelFor = (type: string) => getBuildingMaxLevel(config, type) ?? 10;
  const faction = config.factions[battleSetup.defender_faction as keyof typeof config.factions]?.display_name ?? battleSetup.defender_faction;

  return (
    <View style={styles.container} onLayout={onLayout}>
      {size ? (
        <LiveCanvas
          width={size.w}
          height={size.h}
          gridWidth={battleSetup.grid_width}
          gridHeight={battleSetup.grid_height}
          buildings={battleSetup.buildings}
          effects={config.effects}
          reduceEffects={reduceEffects}
          maxLevelFor={maxLevelFor}
          unitSkins={activeSkins.units}
          faction={battleSetup.defender_faction}
          over={battlePhase === 'ended'}
          winner={battleEnded?.result === 'attacker_win' ? 'attacker' : battleEnded?.result === 'defender_win' ? 'defender' : null}
          army={Object.keys(battleSetup.army)}
          hud={hud}
          onTapTile={(gx, gy) => deployAt(gx, gy)}
        />
      ) : null}

      <BattleTop
        name={battleSetup.defender_username}
        info={`${faction}${battleSetup.is_bot ? ' · Übungsgegner' : ''}`}
        duration={battleSetup.duration_seconds}
        fighting={battlePhase === 'fighting'}
        onSurrender={askSurrender}
      />

      {setup ? (
        <View style={[styles.setup, { paddingBottom: insets.bottom + space.md }]}>
          <View style={styles.setupInfo}>
            <Icon name="karte" size={40} />
            <View style={styles.names}>
              <Txt v="heading">Sieh dir das Dorf in Ruhe an</Txt>
              <Txt v="small" tone="soft">Ziehen und zoomen geht schon jetzt. Die Zeit läuft erst nach dem Start.</Txt>
            </View>
            <Chip icon="haus" tone="blue">{battleSetup.buildings.filter((b) => b.building_type !== 'wall').length}</Chip>
          </View>
          <View style={styles.setupButtons}>
            <GameButton title="Zurück" tone="blue" size="lg" style={styles.flex} onPress={leaveBattle} />
            <GameButton title="Angreifen" icon="angriff" tone="orange" size="lg" style={styles.flexBig} label="Kampf starten" onPress={startBattle} />
          </View>
        </View>
      ) : null}

      {battlePhase === 'fighting' ? (
        <DeployBar config={config} faction={player.faction} reserve={deployReserve} selectedType={selectedDeployType} onSelect={setDeployType} hero={battleSetup.hero} />
      ) : null}

      <ErrorBar message={battleError} onClose={() => useAppStore.setState({ battleError: null })} style={[styles.error, { top: hudTop + space.sm }]} />

      {battlePhase === 'ended' && battleEnded && !cheering ? (
        <BattleResultOverlay ended={battleEnded} reduceEffects={reduceEffects} onClose={leaveBattle} />
      ) : null}
      {introLayer}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.night, overflow: 'hidden' },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: space.lg, padding: space.xl, backgroundColor: colors.navy, backgroundImage: gradient('#2E65B4', '#173768') },
  noticeError: { alignSelf: 'stretch' },
  top: {
    position: 'absolute', left: 0, right: 0, top: 0, zIndex: 6, gap: 6, paddingHorizontal: space.sm, paddingBottom: space.lg,
    backgroundImage: 'linear-gradient(180deg, rgba(10,24,56,0.78) 0%, rgba(10,24,56,0.42) 66%, rgba(10,24,56,0) 100%)',
  },
  topRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm, minHeight: 44 },
  names: { flex: 1 },
  timer: { flexDirection: 'row', alignItems: 'center', gap: 5, height: 40, paddingHorizontal: 10, borderRadius: radius.full, backgroundColor: '#1D3F7C', backgroundImage: gradient('#3568B4', '#16305F'), borderWidth: 2, borderColor: colors.gold },
  timerText: { fontVariant: ['tabular-nums'] },
  destruction: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  bar: { flex: 1, backgroundColor: colors.glass },
  setup: {
    position: 'absolute', left: 0, right: 0, bottom: 0, zIndex: 6, gap: space.md, padding: space.md,
    backgroundColor: colors.paper, backgroundImage: gradient('#FFFAEC', '#F1DFB6'), borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, borderWidth: 3, borderBottomWidth: 0, borderColor: colors.gold,
  },
  setupInfo: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  setupButtons: { flexDirection: 'row', gap: space.sm },
  flex: { flex: 1 },
  flexBig: { flex: 1.6 },
  error: { position: 'absolute', left: space.md, right: space.md, zIndex: 30 },
});
