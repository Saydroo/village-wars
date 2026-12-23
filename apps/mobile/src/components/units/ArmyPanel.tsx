import React, { useMemo } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import type { ArmyResponse, Building, GameConfig, Player } from '@village-wars/shared';
import { armyCapacity, getTrainCost, housingUsed, unitsForFaction } from '@village-wars/shared';
import { Countdown, formatSeconds } from '../ui/Countdown';

interface Props {
  config: GameConfig;
  player: Player;
  army: ArmyResponse | null;
  /** Gebäude des Dorfs: Kaserne und Spezialgebäude ändern Zeit und Kosten. */
  buildings: Building[];
  onTrain: (unitType: string, quantity: number) => void;
  /** Eine fertige Einheit entlassen (Kennung des Bestands). */
  onDisband: (unitId: string) => void;
  onClose: () => void;
}

function shortNum(n: number): string {
  return n >= 1000 ? `${(n / 1000).toFixed(n % 1000 === 0 ? 0 : 1)}k` : String(n);
}

/** Vollflächiges Panel zum Rekrutieren von Einheiten + Armeebestand (Phase 3). */
export function ArmyPanel({ config, player, army, buildings, onTrain, onDisband, onClose }: Props): React.ReactElement {
  const units = useMemo(() => unitsForFaction(config, player.faction), [config, player.faction]);
  const readyByType = useMemo(() => new Map((army?.units ?? []).map((u) => [u.unit_type, u])), [army]);
  const training = army?.training ?? [];
  // Einheiten in Ausbildung belegen ihren Platz schon.
  const capacity = armyCapacity(config, player.village_level);
  const used = housingUsed(config, [...(army?.units ?? []), ...training]);
  const free = Math.max(0, capacity - used);
  const maxLevel = player.village_level >= config.town_hall_levels.max_level;

  return (
    <View style={styles.wrap}>
      <View style={styles.header}>
        <Text style={styles.title}>🛡 Armee &amp; Kaserne</Text>
        <Pressable onPress={onClose} style={styles.closeBtn}>
          <Text style={styles.closeText}>✕</Text>
        </Pressable>
      </View>
      <Text style={styles.sub}>
        Verfügbar: {player.wood} 🪵 · {player.stone} 🪨 · {player.gold} 🪙
      </Text>
      <View style={styles.space}>
        <Text style={styles.spaceText}>
          Armee: {used} / {capacity} ⌂{free === 0 ? '  ·  voll' : ''}
        </Text>
        <View style={styles.bar}>
          <View style={[styles.barFill, free === 0 && styles.barFull, { width: `${Math.min(100, (used / Math.max(1, capacity)) * 100)}%` }]} />
        </View>
        <Text style={styles.spaceHint}>
          {maxLevel ? 'Größte Armee erreicht.' : `Rathaus ${player.village_level + 1}: ${armyCapacity(config, player.village_level + 1)} ⌂.`} Entlassene Einheiten geben keine Rohstoffe zurück.
        </Text>
        {training.length > 0 ? (
          <Countdown
            until={training.map((t) => t.finish_at)}
            prefix={`⏱ ${training.reduce((sum, t) => sum + t.quantity, 0)} in Ausbildung · alle fertig in `}
            style={styles.time}
          />
        ) : null}
      </View>

      <ScrollView contentContainerStyle={styles.list}>
        {units.map((u) => {
          const locked = player.village_level < u.unlock_town_hall_level;
          const cost = getTrainCost(config, u.id, 1, player.faction, buildings);
          const stock = readyByType.get(u.id);
          const ready = stock?.quantity ?? 0;
          const fits = Math.floor(free / u.housing_space);
          const many = fits >= 2 ? Math.min(5, fits) : 5;
          const inTraining = training.filter((t) => t.unit_type === u.id);
          const duration = (n: number) => formatSeconds(getTrainCost(config, u.id, n, player.faction, buildings)?.train_time_seconds ?? 0);
          const costStr = cost
            ? [
                cost.wood ? `${shortNum(cost.wood)} 🪵` : '',
                cost.stone ? `${shortNum(cost.stone)} 🪨` : '',
                cost.gold ? `${shortNum(cost.gold)} 🪙` : '',
              ]
                .filter(Boolean)
                .join('  ')
            : '—';
          return (
            <View key={u.id} style={[styles.row, locked && styles.rowLocked]}>
              <View style={styles.rowInfo}>
                <Text style={styles.name}>
                  {u.display_name}
                  {u.exclusive ? ' ★' : ''}
                </Text>
                <Text style={styles.meta}>
                  {locked ? `🔒 ab Rathaus ${u.unlock_town_hall_level}` : costStr}
                  {`  ·  ⌂${u.housing_space}`}
                </Text>
                <Text style={styles.stock}>Bereit: {ready}</Text>
                {inTraining.length > 0 ? (
                  <Countdown
                    until={inTraining.map((t) => t.finish_at)}
                    prefix={`⏱ ${inTraining.reduce((sum, t) => sum + t.quantity, 0)} in Ausbildung · `}
                    style={styles.time}
                  />
                ) : null}
              </View>
              <View style={styles.actions}>
                {stock && ready > 0 ? (
                  <Pressable accessibilityLabel={`${u.display_name} entlassen`} onPress={() => onDisband(stock.id)} style={styles.disbandBtn}>
                    <Text style={styles.disbandText}>−1</Text>
                  </Pressable>
                ) : null}
                <Pressable
                  disabled={locked || fits < 1}
                  onPress={() => onTrain(u.id, 1)}
                  style={[styles.trainBtn, (locked || fits < 1) && styles.btnDisabled]}
                >
                  <Text style={styles.trainText}>+1</Text>
                  <Text style={[styles.trainText, styles.duration]}>{duration(1)}</Text>
                </Pressable>
                <Pressable
                  disabled={locked || fits < many}
                  onPress={() => onTrain(u.id, many)}
                  style={[styles.trainBtnAlt, (locked || fits < many) && styles.btnDisabled]}
                >
                  <Text style={styles.trainTextAlt}>+{many}</Text>
                  <Text style={[styles.trainTextAlt, styles.duration]}>{duration(many)}</Text>
                </Pressable>
              </View>
            </View>
          );
        })}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { ...StyleSheet.absoluteFill, backgroundColor: '#0d1117', zIndex: 20 },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: 14, borderBottomWidth: 1, borderBottomColor: '#30363d' },
  title: { color: '#fff', fontSize: 18, fontWeight: '800' },
  closeBtn: { padding: 6, paddingHorizontal: 12, backgroundColor: '#21262d', borderRadius: 8 },
  closeText: { color: '#c9d1d9', fontSize: 16, fontWeight: '800' },
  sub: { color: '#9ecbff', fontSize: 12, paddingHorizontal: 14, paddingTop: 10 },
  space: { paddingHorizontal: 14, paddingTop: 10, gap: 5 },
  spaceText: { color: '#fff', fontSize: 14, fontWeight: '800' },
  spaceHint: { color: '#8b949e', fontSize: 11 },
  bar: { height: 8, borderRadius: 4, backgroundColor: '#21262d', overflow: 'hidden' },
  barFill: { height: 8, borderRadius: 4, backgroundColor: '#3fb950' },
  barFull: { backgroundColor: '#f0c040' },
  list: { padding: 12, gap: 10 },
  row: { flexDirection: 'row', alignItems: 'center', backgroundColor: '#161b22', borderRadius: 12, padding: 12, borderWidth: 1, borderColor: '#30363d' },
  rowLocked: { opacity: 0.55 },
  rowInfo: { flex: 1 },
  name: { color: '#fff', fontSize: 15, fontWeight: '700' },
  meta: { color: '#8b949e', fontSize: 11, marginTop: 3 },
  stock: { color: '#c9d1d9', fontSize: 12, marginTop: 4, fontWeight: '600' },
  time: { color: '#f0c040', fontSize: 12, marginTop: 3, fontWeight: '700' },
  actions: { flexDirection: 'row', gap: 8 },
  trainBtn: { backgroundColor: '#f0c040', borderRadius: 8, paddingVertical: 6, minWidth: 54, alignItems: 'center', justifyContent: 'center' },
  trainText: { color: '#1a1a1a', fontWeight: '800' },
  duration: { fontSize: 10, marginTop: 1 },
  trainBtnAlt: { backgroundColor: '#21262d', borderRadius: 8, paddingVertical: 6, minWidth: 62, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: '#f0c040' },
  trainTextAlt: { color: '#f0c040', fontWeight: '800' },
  disbandBtn: { backgroundColor: '#21262d', borderRadius: 8, paddingHorizontal: 12, justifyContent: 'center', borderWidth: 1, borderColor: '#f85149' },
  disbandText: { color: '#f85149', fontWeight: '800' },
  btnDisabled: { opacity: 0.4 },
});
