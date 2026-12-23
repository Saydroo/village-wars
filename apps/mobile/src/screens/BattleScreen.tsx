import React, { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, StyleSheet, View, type LayoutChangeEvent } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { getBuildingMaxLevel } from '@village-wars/shared';
import { useAppStore } from '../store';
import { colors, gradient, radius, space } from '../theme';
import { BattleCanvas } from '../components/battle/BattleCanvas';
import { BattleResultOverlay } from '../components/battle/BattleResultOverlay';
import { DEPLOY_BAR, DeployBar } from '../components/battle/DeployBar';
import { Bar, Chip } from '../components/ui/Bits';
import { GameButton } from '../components/ui/GameButton';
import { Icon, type IconName } from '../components/ui/Icon';
import { ErrorBar } from '../components/ui/Panel';
import { Txt } from '../components/ui/Txt';
import { preloadUnitSheets } from '../rendering/unitSheets';

function fmtTime(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

/** Obere Bedienung und Vorbereitungs-Fenster ohne Geräterand. */
const TOP = 92;
const SETUP = 170;

/** Warten, Suchen und Abbrechen: ein Symbol, ein Satz, ein Knopf. */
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
    battleUpdate,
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
  } = useAppStore();

  // Schon während der Gegnersuche laden, damit der Kampf ohne Ladepause startet.
  const armyTypes = army?.units.map((u) => u.unit_type).join('|') ?? '';
  useEffect(() => preloadUnitSheets(armyTypes.split('|')), [armyTypes]);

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

  if (!config || !player) return <View style={styles.center}><ActivityIndicator size="large" color={colors.gold} /></View>;

  if (battlePhase === 'searching') {
    return (
      <Notice
        icon="suche"
        title="Suche Gegner …"
        hint={`Spieler mit ähnlicher Rathausstufe. Nach ${config.pvp.matchmaking.bot_after_seconds} Sekunden kommt ein Übungsgegner.`}
        error={battleError}
        busy
        button="Abbrechen"
        onPress={cancelMatchmaking}
      />
    );
  }
  if (!battleSetup) {
    return <Notice icon="angriff" title="Bereite Kampf vor …" error={battleError} busy button="Zurück" onPress={leaveBattle} />;
  }
  if (battlePhase === 'aborted') {
    // Server kennt den Kampf nicht mehr (Verbindungswechsel / ersetzt): nur
    // noch zurück ins Dorf — Start/Aufgeben würden ins Leere gehen.
    return <Notice icon="fahne" title="Kampf nicht mehr aktiv" hint={battleError ?? 'Der Server kennt diesen Kampf nicht mehr.'} button="Zurück zum Dorf" onPress={leaveBattle} />;
  }

  const timer = battleUpdate?.timer ?? battleSetup.duration_seconds;
  const destruction = battleUpdate?.destruction_pct ?? 0;
  const maxLevelFor = (type: string) => getBuildingMaxLevel(config, type) ?? 10;
  const faction = config.factions[battleSetup.defender_faction as keyof typeof config.factions]?.display_name ?? battleSetup.defender_faction;

  return (
    <View style={styles.container} onLayout={onLayout}>
      {size ? (
        <BattleCanvas
          width={size.w}
          height={size.h}
          gridWidth={battleSetup.grid_width}
          gridHeight={battleSetup.grid_height}
          buildings={battleSetup.buildings}
          update={battleUpdate}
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

      <View style={[styles.top, { paddingTop: insets.top + 6 }]} pointerEvents="box-none">
        <View style={styles.topRow} pointerEvents="box-none">
          <View style={styles.names}>
            <Txt v="heading" tone="white" edge numberOfLines={1}>{battleSetup.defender_username}</Txt>
            <Txt v="small" tone="blueSoft" edge numberOfLines={1}>{faction}{battleSetup.is_bot ? ' · Übungsgegner' : ''}</Txt>
          </View>
          <View style={styles.timer} accessible accessibilityLabel={`Restzeit ${fmtTime(timer)}`}>
            <Icon name="zeit" size={24} />
            <Txt v="title" tone={timer <= 30 && battlePhase === 'fighting' ? 'gold' : 'white'} edge style={styles.timerText}>{fmtTime(timer)}</Txt>
          </View>
          {battlePhase === 'fighting' ? <GameButton title="Aufgeben" icon="fahne" tone="red" size="sm" onPress={surrenderBattle} /> : null}
        </View>
        <View style={styles.destruction} pointerEvents="none">
          <Icon name="zerstoerung" size={28} />
          <Bar value={destruction} max={100} height={22} color="#F2711C" label={`Zerstörung ${destruction} %`} style={styles.bar} />
        </View>
      </View>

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

      {battlePhase === 'ended' && battleEnded ? (
        <BattleResultOverlay ended={battleEnded} reduceEffects={reduceEffects} onClose={leaveBattle} />
      ) : null}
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
  timer: { flexDirection: 'row', alignItems: 'center', gap: 5, height: 40, paddingHorizontal: 10, borderRadius: radius.full, backgroundColor: colors.glass, borderWidth: 1.5, borderColor: '#4A76BC' },
  timerText: { fontVariant: ['tabular-nums'] },
  destruction: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  bar: { flex: 1, backgroundColor: colors.glass },
  setup: {
    position: 'absolute', left: 0, right: 0, bottom: 0, zIndex: 6, gap: space.md, padding: space.md,
    backgroundColor: colors.paper, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, borderTopWidth: 3, borderTopColor: colors.gold,
  },
  setupInfo: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  setupButtons: { flexDirection: 'row', gap: space.sm },
  flex: { flex: 1 },
  flexBig: { flex: 1.6 },
  error: { position: 'absolute', left: space.md, right: space.md, zIndex: 30 },
});
