import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { Building, FactionId, GameConfig, Player, ResourceCapacities } from '@village-wars/shared';
import {
  buildingEffectText,
  buildingProductionPerHour,
  getBuildingMaxLevel,
  getUpgradeCost,
  needsHigherTownHall,
  skipCostBars,
  tierName,
  villageEffectPercent,
} from '@village-wars/shared';
import { TradePanel } from './TradePanel';

interface Props {
  config: GameConfig;
  player: Player;
  building: Building;
  /** Alle Gebäude des Dorfs (Rabatte, Boni, Anzahl gleicher Mauern). */
  buildings: Building[];
  capacities: ResourceCapacities | null;
  onUpgrade: () => void;
  onUpgradeWalls: (level: number) => void;
  onTrade: (from: 'wood' | 'stone', amount: number) => void;
  onSkip: () => void;
  onMove: () => void;
  onStore: () => void;
  onDelete: () => void;
  onClose: () => void;
}

function buildingName(config: GameConfig, type: string, faction: FactionId): string {
  const common = config.buildings_common[type];
  if (common && typeof common === 'object' && common.display_name) return common.display_name;
  const ex = config.factions_exclusive_content[faction]?.exclusive_buildings.find((b) => b.id === type);
  return ex?.display_name ?? type;
}

/** 90 → „1 Std 30 Min", 2520 → „1 Tag 18 Std". */
function formatMinutes(min: number): string {
  const d = Math.floor(min / 1440);
  const h = Math.floor((min % 1440) / 60);
  const m = min % 60;
  return [d ? `${d} ${d === 1 ? 'Tag' : 'Tage'}` : '', h ? `${h} Std` : '', m && !d ? `${m} Min` : '']
    .filter(Boolean)
    .join(' ');
}

export function BuildingInfoSheet({
  config,
  player,
  building,
  buildings,
  capacities,
  onUpgrade,
  onUpgradeWalls,
  onTrade,
  onSkip,
  onMove,
  onStore,
  onDelete,
  onClose,
}: Props): React.ReactElement {
  const underConstruction = building.level < 1;
  const name = buildingName(config, building.building_type, player.faction);
  const tier = tierName(building.building_type, building.level);
  const maxLevel = getBuildingMaxLevel(config, building.building_type);
  const atMax = maxLevel !== null && building.level >= maxLevel;
  const nextCost = atMax
    ? null
    : getUpgradeCost(config, building.building_type, building.level + 1, player.faction, buildings);

  const prod = buildingProductionPerHour(config, building.building_type, building.level, player.faction, buildings);
  const prodLine =
    prod.wood > 0
      ? `${Math.round(prod.wood)} Holz/h`
      : prod.stone > 0
        ? `${Math.round(prod.stone)} Stein/h`
        : prod.gold > 0
          ? `${Math.round(prod.gold)} Gold/h`
          : null;

  const effect = buildingEffectText(config, player.faction, building.building_type, building.level);
  const nextEffect =
    effect && !atMax ? buildingEffectText(config, player.faction, building.building_type, building.level + 1) : null;
  // Kurs wie auf dem Server: es zählt der Handelsposten mit der höchsten Stufe.
  const tradeRate =
    building.building_type === 'trade_post' && !underConstruction
      ? villageEffectPercent(config, player.faction, buildings, 'trade')
      : 0;

  // Mauern: alle Segmente dieser Stufe auf einmal, so viele der Vorrat hergibt.
  const sameWalls =
    building.building_type === 'wall'
      ? buildings.filter((b) => b.building_type === 'wall' && b.level === building.level && !b.is_upgrading).length
      : 0;
  const wallCount = nextCost?.stone ? Math.min(sameWalls, Math.floor(player.stone / nextCost.stone)) : 0;

  let remainingMin = 0;
  if (building.is_upgrading && building.upgrade_finish_at) {
    remainingMin = Math.max(0, (new Date(building.upgrade_finish_at).getTime() - Date.now()) / 60000);
  }
  const skipCost = skipCostBars(config, remainingMin);

  return (
    <View style={styles.card}>
      <View style={styles.header}>
        <View>
          <Text style={styles.title}>{name}</Text>
          <Text style={styles.sub}>
            {underConstruction ? 'Im Bau' : `Level ${building.level}${maxLevel ? `/${maxLevel}` : ''}`}
            {!underConstruction && tier ? ` · ${tier}` : ''}
          </Text>
        </View>
        <Pressable onPress={onClose} hitSlop={10}>
          <Text style={styles.close}>✕</Text>
        </Pressable>
      </View>

      {prodLine ? <Text style={styles.info}>Produktion: {prodLine}</Text> : null}
      {effect ? (
        <Text style={styles.info}>
          ✨ {effect}
          {nextEffect ? <Text style={styles.next}>{`\nStufe ${building.level + 1}: ${nextEffect}`}</Text> : null}
        </Text>
      ) : null}
      {tradeRate > 0 ? (
        <TradePanel player={player} capacities={capacities} rate={tradeRate} onTrade={onTrade} />
      ) : null}

      {building.is_upgrading ? (
        <View>
          <Text style={styles.upgradingText}>
            {underConstruction ? '🏗️ Im Bau' : '⏳ Upgrade läuft'} · noch ~{formatMinutes(Math.max(1, Math.ceil(remainingMin)))}
          </Text>
          <Pressable style={[styles.btn, styles.skipBtn]} onPress={onSkip}>
            <Text style={styles.btnText}>Sofort fertig · {skipCost} 🟡</Text>
          </Pressable>
        </View>
      ) : atMax ? (
        <Text style={styles.info}>Maximalstufe erreicht.</Text>
      ) : nextCost && needsHigherTownHall(building.building_type, building.level + 1, player.village_level) ? (
        <Text style={styles.info}>
          🔒 Level {building.level + 1} erst ab Rathaus Level {building.level + 1}. Baue zuerst dein Rathaus aus.
        </Text>
      ) : nextCost ? (
        <Pressable style={[styles.btn, styles.upBtn]} onPress={onUpgrade}>
          <Text style={styles.btnText}>
            Upgrade → Lvl {building.level + 1} ·{' '}
            {[
              nextCost.wood ? `${nextCost.wood} 🪵` : '',
              nextCost.stone ? `${nextCost.stone} 🪨` : '',
              nextCost.gold ? `${nextCost.gold} 🪙` : '',
            ]
              .filter(Boolean)
              .join('  ')}{' '}
            · {nextCost.build_time_minutes ? formatMinutes(nextCost.build_time_minutes) : 'sofort'}
          </Text>
        </Pressable>
      ) : (
        <Text style={styles.info}>Für diesen Typ sind keine Upgrade-Kosten konfiguriert.</Text>
      )}

      {nextCost && sameWalls > 1 && !needsHigherTownHall('wall', building.level + 1, player.village_level) ? (
        <Pressable
          disabled={wallCount < 1}
          style={[styles.btn, styles.wallBtn, wallCount < 1 && styles.disabled]}
          onPress={() => onUpgradeWalls(building.level)}
        >
          <Text style={styles.btnText}>
            {wallCount < 1
              ? `Zu wenig Stein für ${sameWalls} Mauern`
              : `${wallCount < sameWalls ? `${wallCount} von ${sameWalls}` : `Alle ${sameWalls}`} Mauern → Lvl ${
                  building.level + 1
                } · ${(wallCount * nextCost.stone).toLocaleString('de-DE')} 🪨`}
          </Text>
        </Pressable>
      ) : null}

      {!building.is_upgrading ? (
        <View style={styles.actions}>
          <Pressable style={[styles.btn, styles.actionBtn]} onPress={onMove}>
            <Text style={styles.actionText}>↔ Verschieben</Text>
          </Pressable>
          <Pressable style={[styles.btn, styles.actionBtn]} onPress={onStore}>
            <Text style={styles.actionText}>📦 Einlagern</Text>
          </Pressable>
          {building.building_type !== 'town_hall' ? (
            <Pressable style={[styles.btn, styles.delBtn]} onPress={onDelete}>
              <Text style={styles.delText}>Entfernen</Text>
            </Pressable>
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#161b22',
    borderTopWidth: 1,
    borderTopColor: '#30363d',
    padding: 16,
    gap: 10,
  },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  title: { color: '#fff', fontSize: 18, fontWeight: '800' },
  sub: { color: '#8b949e', fontSize: 13, marginTop: 2 },
  close: { color: '#8b949e', fontSize: 18, paddingHorizontal: 6 },
  info: { color: '#c9d1d9', fontSize: 13 },
  upgradingText: { color: '#f0c040', fontSize: 13, marginBottom: 8 },
  btn: { borderRadius: 10, paddingVertical: 12, alignItems: 'center' },
  upBtn: { backgroundColor: '#2563eb' },
  wallBtn: { backgroundColor: '#475569' },
  disabled: { opacity: 0.45 },
  next: { color: '#8b949e' },
  skipBtn: { backgroundColor: '#b8860b' },
  actions: { flexDirection: 'row', gap: 8 },
  actionBtn: {
    flex: 1,
    backgroundColor: '#21262d',
    borderWidth: 1,
    borderColor: '#30363d',
    paddingHorizontal: 4,
  },
  actionText: { color: '#c9d1d9', fontSize: 12, fontWeight: '700' },
  delBtn: { flex: 1, backgroundColor: 'transparent', borderWidth: 1, borderColor: '#5a2222' },
  btnText: { color: '#fff', fontSize: 13, fontWeight: '700' },
  delText: { color: '#ff6b6b', fontSize: 12, fontWeight: '700' },
});
