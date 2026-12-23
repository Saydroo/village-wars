import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { StyleSheet, View, type LayoutChangeEvent } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { getBuildingMaxLevel } from '@village-wars/shared';
import { useAppStore } from '../store';
import { colors, radius, space } from '../theme';
import { preloadMatchIntro } from '../components/battle/MatchIntro';
import { VillageCanvas } from '../components/village/VillageCanvas';
import { BuildSheet } from '../components/village/BuildSheet';
import { BuildingInfoSheet } from '../components/village/BuildingInfoSheet';
import { DungeonPortal } from '../components/village/DungeonPortal';
import { Dock, HUD_BOTTOM, HUD_TOP, SideButtons, TopHud, type SideItem } from '../components/village/VillageHud';
import { buildingName } from '../components/village/buildingNames';
import { ArmyPanel } from '../components/units/ArmyPanel';
import { confirm } from '../components/ui/ConfirmDialog';
import { GameButton } from '../components/ui/GameButton';
import { Icon, type IconName } from '../components/ui/Icon';
import { MenuSheet } from '../components/ui/MenuSheet';
import { ErrorBar, Loading } from '../components/ui/Panel';
import { SettingsSheet } from '../components/ui/SettingsSheet';
import { Txt } from '../components/ui/Txt';
import { useBack } from '../components/ui/useBack';

/** Offenes Fenster über der Karte. */
type Open = 'build' | 'inventory' | 'army' | 'settings' | 'menu' | null;

/**
 * Lädt nach, sobald der nächste Zeitpunkt erreicht ist (der Server schließt Fälliges beim Abruf ab).
 * Geht die Uhr des Geräts etwas vor, wird kurz nachgefasst; größere Abweichungen fängt der 30-s-Takt.
 */
function refreshWhenDue(times: ReadonlyArray<string | null>, refresh: () => Promise<void>): (() => void) | undefined {
  const now = Date.now();
  const waits = times.flatMap((t) => (t ? [Date.parse(t) - now] : [])).filter((ms) => ms > -20_000);
  if (waits.length === 0) return undefined;
  const next = Math.min(...waits);
  const id = setTimeout(() => void refresh(), next > 0 ? next + 500 : 3_000);
  return () => clearTimeout(id);
}

export function VillageScreen(): React.ReactElement {
  const {
    config,
    player,
    capacities,
    village,
    buildings,
    inventory,
    army,
    error,
    placementType,
    selectedBuildingId,
    moveBuildingId,
    inventoryPlaceId,
    refreshAll,
    setPlacementType,
    selectBuilding,
    cancelModes,
    placeAt,
    startUpgrade,
    skipUpgrade,
    upgradeWalls,
    tradeResources,
    removeBuilding,
    beginMove,
    commitMoveAt,
    storeToInventory,
    beginInventoryPlace,
    commitInventoryPlaceAt,
    trainUnit,
    disbandUnit,
    refreshArmy,
    startMatchmaking,
    setScreen,
    dungeonStatus,
    loadDungeon,
    reduceEffects,
    activeSkins,
    achievements,
    onboarding,
    event,
    quests,
  } = useAppStore();
  const insets = useSafeAreaInsets();
  const achievementsClaimable = achievements.filter((a) => a.claimable).length;
  // Badge: 1, wenn der aktuell offene Onboarding-Schritt abholbar ist (active + erfüllt).
  const onboardingClaimable = onboarding
    ? onboarding.steps.filter((s) => s.active && s.complete).length
    : 0;
  // Event aktiv? Badge = Anzahl abholbarer Aufgaben (erfüllt + nicht abgeholt).
  const eventActive = !!event?.event;
  const eventClaimable = event?.event
    ? event.event.challenges.filter((c) => c.complete && !c.claimed).length
    : 0;

  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  const [open, setOpen] = useState<Open>(null);
  const [panel, setPanel] = useState(0);
  const close = useCallback(() => setOpen(null), []);

  useEffect(() => {
    void refreshAll();
    void loadDungeon(); // Dungeon-Status für das Welt-Portal
  }, [refreshAll, loadDungeon]);

  // Auto-Refresh alle 30s für Upgrade-Timer/Produktion (+ Portal-Status)
  useEffect(() => {
    const id = setInterval(() => {
      void refreshAll();
      void loadDungeon();
    }, 30_000);
    return () => clearInterval(id);
  }, [refreshAll, loadDungeon]);

  // Genau dann nachladen, wenn der nächste Ausbau bzw. die nächste Ausbildung fertig ist.
  useEffect(
    () => refreshWhenDue(buildings.map((b) => (b.is_upgrading ? b.upgrade_finish_at : null)), refreshAll),
    [buildings, refreshAll],
  );
  // Sobald das Dorf steht, die Bilder der Gegnersuche holen.
  const hall = player?.village_level;
  useEffect(() => {
    if (!config || !hall) return undefined;
    const id = setTimeout(() => preloadMatchIntro(config, hall), 2_500);
    return () => clearTimeout(id);
  }, [config, hall]);
  useEffect(() => refreshWhenDue((army?.training ?? []).map((t) => t.finish_at), refreshArmy), [army, refreshArmy]);

  const placing = Boolean(placementType || moveBuildingId || inventoryPlaceId);
  useBack(placing ? cancelModes : undefined);
  const selected = buildings.find((b) => b.id === selectedBuildingId) ?? null;
  const hudTop = insets.top + HUD_TOP;
  const hudBottom = insets.bottom + HUD_BOTTOM;
  const hud = useMemo(() => ({ top: hudTop, bottom: hudBottom, panel: selected ? panel : 0 }), [hudTop, hudBottom, selected, panel]);

  if (!config || !player) return <View style={styles.center}><Loading /></View>;

  const onLayout = (e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    setSize({ w: width, h: height });
  };
  const maxLevelFor = (type: string) => getBuildingMaxLevel(config, type) ?? 10;
  const portalOpen = dungeonStatus?.open === true && !placing;

  const onTapTile = (gx: number, gy: number) => {
    if (moveBuildingId) void commitMoveAt(gx, gy);
    else if (inventoryPlaceId) void commitInventoryPlaceAt(gx, gy);
    else if (placementType) void placeAt(gx, gy);
    else selectBuilding(null);
  };
  /** Fenster öffnen: Auswahl und Platziermodus enden. */
  const show = (what: Open) => {
    selectBuilding(null);
    setOpen(what);
  };

  const moving = buildings.find((b) => b.id === moveBuildingId);
  const fromStore = inventory.find((i) => i.id === inventoryPlaceId);
  const placingType = moving?.building_type ?? fromStore?.building_type ?? placementType;
  const placingIcon: IconName = moving ? 'bewegen' : fromStore ? 'inventar' : 'bauen';

  const questsClaimable = quests?.quests.filter((q) => q.progress >= q.target && !q.claimed).length ?? 0;
  const stepsLeft = onboarding ? onboarding.steps.some((s) => !s.claimed) : false;
  const side: SideItem[] = [
    ...(eventActive ? [{ id: 'event', icon: 'event', label: 'Event', badge: eventClaimable, onPress: () => setScreen('event') } as const] : []),
    ...(stepsLeft ? [{ id: 'steps', icon: 'schritte', label: 'Start', badge: onboardingClaimable, onPress: () => setScreen('onboarding') } as const] : []),
    { id: 'quests', icon: 'quests', label: 'Quests', badge: questsClaimable, onPress: () => setScreen('quests') },
  ];

  return (
    <View style={styles.container} onLayout={onLayout}>
      {size && village ? (
        <VillageCanvas
          width={size.w}
          height={size.h}
          gridWidth={village.grid_width}
          gridHeight={village.grid_height}
          buildings={buildings}
          selectedId={selectedBuildingId}
          placing={placing}
          portal={portalOpen}
          paused={open !== null}
          hud={hud}
          effects={config.effects}
          reduceEffects={reduceEffects}
          activeSkins={activeSkins}
          faction={player.faction}
          maxLevelFor={maxLevelFor}
          onTapBuilding={(id) => selectBuilding(id)}
          onTapTile={onTapTile}
        />
      ) : null}
      {/* Dungeon-Portal: nur während der offenen Dungeon-Phase (Wochenende). */}
      {portalOpen ? <DungeonPortal top={hudTop} onPress={() => setScreen('dungeon')} /> : null}

      <TopHud
        player={player}
        capacities={capacities}
        buildings={buildings}
        config={config}
        onShop={() => setScreen('shop')}
        onRanking={() => setScreen('leaderboard')}
        onSelectBuilding={selectBuilding}
      />

      {placing ? (
        <View style={[styles.placing, { bottom: insets.bottom + space.md }]}>
          <Icon name={placingIcon} size={38} />
          <View style={styles.placingText}>
            <Txt v="heading" tone="white" numberOfLines={1}>{placingType ? buildingName(config, placingType, player.faction) : ''}</Txt>
            <Txt v="small" tone="blueSoft">Tippe auf ein freies Feld.</Txt>
          </View>
          <GameButton title="Abbrechen" tone="red" size="sm" onPress={cancelModes} />
        </View>
      ) : selected ? null : (
        <>
          <SideButtons items={side} />
          <Dock
            config={config}
            player={player}
            army={army}
            menuBadge={achievementsClaimable}
            onAttack={() => startMatchmaking()}
            onArmy={() => show('army')}
            onClan={() => setScreen('clan')}
            onMenu={() => show('menu')}
            onBuild={() => show('build')}
          />
        </>
      )}

      <ErrorBar message={error} onClose={() => useAppStore.setState({ error: null })} style={[styles.error, { top: hudTop + space.sm }]} />

      {selected && !placing ? (
        <BuildingInfoSheet
          config={config}
          player={player}
          building={selected}
          buildings={buildings}
          capacities={capacities}
          onUpgrade={() => void startUpgrade(selected.id)}
          onUpgradeWalls={(level) => void upgradeWalls(level)}
          onTrade={(from, amount) => void tradeResources(from, amount)}
          onSkip={() => void skipUpgrade(selected.id)}
          onMove={() => beginMove(selected.id)}
          onStore={() => void storeToInventory(selected.id)}
          onDelete={() =>
            confirm({
              title: 'Gebäude abreißen?', icon: 'abriss', yes: 'Abreißen', tone: 'red', no: 'Behalten', onYes: () => void removeBuilding(selected.id),
              text: `${buildingName(config, selected.building_type, player.faction)} (Stufe ${selected.level}) ist danach weg. Die Baukosten bekommst du nicht zurück. „Einlagern“ hebt es stattdessen auf.`,
            })
          }
          onClose={() => selectBuilding(null)}
          onHeight={setPanel}
        />
      ) : null}

      {open === 'build' || open === 'inventory' ? (
        <BuildSheet
          config={config}
          player={player}
          buildings={buildings}
          inventory={inventory}
          start={open === 'inventory' ? 'inventory' : undefined}
          onSelect={(type) => {
            close();
            setPlacementType(type);
          }}
          onSelectInventory={(item) => {
            close();
            beginInventoryPlace(item.id);
          }}
          onClose={close}
        />
      ) : null}

      {open === 'army' ? (
        <ArmyPanel
          config={config}
          player={player}
          army={army}
          buildings={buildings}
          onTrain={(type, qty) => void trainUnit(type, qty)}
          onDisband={(id) => void disbandUnit(id, 1)}
          onClose={close}
        />
      ) : null}

      {open === 'settings' ? <SettingsSheet onClose={close} /> : null}

      {open === 'menu' ? (
        <MenuSheet
          onClose={() => setOpen((o) => (o === 'menu' ? null : o))}
          groups={[
            {
              title: 'Mein Dorf',
              items: [
                { icon: 'labor', label: 'Labor', onPress: () => setScreen('research') },
                { icon: 'held', label: 'Held', onPress: () => setScreen('hero') },
                { icon: 'inventar', label: 'Inventar', onPress: () => show('inventory') },
                { icon: 'shop', label: 'Shop', onPress: () => setScreen('shop') },
              ],
            },
            {
              title: 'Aufgaben und Belohnungen',
              items: [
                { icon: 'quests', label: 'Quests', badge: questsClaimable, onPress: () => setScreen('quests') },
                { icon: 'erfolge', label: 'Erfolge', badge: achievementsClaimable, onPress: () => setScreen('achievements') },
                { icon: 'season', label: 'Season-Pass', onPress: () => setScreen('season_pass') },
                { icon: 'schritte', label: 'Erste Schritte', badge: onboardingClaimable, onPress: () => setScreen('onboarding') },
              ],
            },
            {
              title: 'Wettkampf und Mehr',
              items: [
                { icon: 'clan', label: 'Clan', onPress: () => setScreen('clan') },
                { icon: 'rangliste', label: 'Rangliste', onPress: () => setScreen('leaderboard') },
                { icon: 'dungeon', label: 'Dungeon', onPress: () => setScreen('dungeon') },
                { icon: 'einstellungen', label: 'Einstellungen', onPress: () => show('settings') },
              ],
            },
          ]}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.night, overflow: 'hidden' },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.navy },
  placing: {
    position: 'absolute', left: space.md, right: space.md, zIndex: 8, flexDirection: 'row', alignItems: 'center', gap: space.sm,
    padding: space.sm, borderRadius: radius.lg, backgroundColor: colors.navy, borderWidth: 2, borderColor: colors.gold,
  },
  placingText: { flex: 1 },
  error: { position: 'absolute', left: space.md, right: space.md, zIndex: 30 },
});
