import React, { useMemo } from 'react';
import { StyleSheet, View } from 'react-native';
import type { ArmyResponse, Building, GameConfig, Player } from '@village-wars/shared';
import { armyCapacity, getTrainCost, housingUsed, unitTraits, unitsForFaction } from '@village-wars/shared';
import { colors, fonts, gradient, radius, space } from '../../theme';
import { AmountRow, Bar, Chip } from '../ui/Bits';
import { Countdown, formatSeconds } from '../ui/Countdown';
import { GameButton } from '../ui/GameButton';
import { Icon, UnitPicture, roleLabel } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';
import { Card, SectionTitle } from '../ui/Panel';
import { ScreenFrame } from '../ui/ScreenFrame';
import { Txt } from '../ui/Txt';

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

/** Armee: Platz, laufende Ausbildung, Einheiten ausbilden und entlassen. */
export function ArmyPanel({ config, player, army, buildings, onTrain, onDisband, onClose }: Props): React.ReactElement {
  const units = useMemo(() => unitsForFaction(config, player.faction), [config, player.faction]);
  const readyByType = useMemo(() => new Map((army?.units ?? []).map((u) => [u.unit_type, u])), [army]);
  const training = army?.training ?? [];
  // Einheiten in Ausbildung belegen ihren Platz schon.
  const capacity = armyCapacity(config, player.village_level);
  const used = housingUsed(config, [...(army?.units ?? []), ...training]);
  const free = Math.max(0, capacity - used);
  const maxLevel = player.village_level >= config.town_hall_levels.max_level;
  const open = units.filter((u) => player.village_level >= u.unlock_town_hall_level);
  const locked = units.filter((u) => player.village_level < u.unlock_town_hall_level).sort((a, b) => a.unlock_town_hall_level - b.unlock_town_hall_level);

  return (
    <View style={styles.wrap}>
      <ScreenFrame
        title="Armee"
        icon="armee"
        art="armee"
        onBack={onClose}
        top={
          <View style={styles.space}>
            <View style={styles.spaceRow}>
              <Icon name="platz" size={30} />
              <View style={styles.flex}>
                <Bar value={used} max={capacity} height={22} color={free === 0 ? '#E08A12' : '#4DB53A'} label={`${used} von ${capacity} Plätzen${free === 0 ? ' · voll' : ''}`} />
              </View>
            </View>
            {training.length > 0 ? (
              <View style={styles.spaceRow}>
                <Icon name="zeit" size={22} />
                <Countdown
                  until={training.map((t) => t.finish_at)}
                  prefix={`${training.reduce((sum, t) => sum + t.quantity, 0)} in Ausbildung · alle fertig in `}
                  style={styles.timeOnBlue}
                />
              </View>
            ) : null}
            <AmountRow amounts={player} tone="white" style={styles.have} />
          </View>
        }
      >
        {open.map((u) => {
          const cost = getTrainCost(config, u.id, 1, player.faction, buildings);
          const stock = readyByType.get(u.id);
          const ready = stock?.quantity ?? 0;
          const fits = Math.floor(free / u.housing_space);
          const many = fits >= 2 ? Math.min(5, fits) : 5;
          const traits = unitTraits(config, u.id, player.faction);
          const inTraining = training.filter((t) => t.unit_type === u.id);
          const duration = (n: number) => formatSeconds(getTrainCost(config, u.id, n, player.faction, buildings)?.train_time_seconds ?? 0);
          return (
            <Card key={u.id} style={styles.card}>
              <View style={styles.unit}>
                <View style={styles.portrait}>
                  <UnitPicture type={u.id} role={u.role} size={70} />
                  {ready > 0 ? <Txt v="label" tone="white" edge style={styles.ready}>×{ready}</Txt> : null}
                </View>
                <View style={styles.info}>
                  <Txt v="heading" numberOfLines={1} adjustsFontSizeToFit>{u.display_name}</Txt>
                  <View style={styles.meta}>
                    <Txt v="small" tone="soft">{roleLabel(u.role)}</Txt>
                    <View style={styles.housing}><Icon name="platz" size={15} /><Txt v="small" tone="soft">{u.housing_space}</Txt></View>
                  </View>
                  {cost ? <AmountRow amounts={cost} have={player} free="Gratis" /> : null}
                  {inTraining.length > 0 ? (
                    <Countdown
                      until={inTraining.map((t) => t.finish_at)}
                      prefix={`+${inTraining.reduce((sum, t) => sum + t.quantity, 0)} in `}
                      style={styles.time}
                    />
                  ) : null}
                </View>
                <View style={styles.actions}>
                  <View style={styles.trainRow}>
                    <TrainButton n={1} name={u.display_name} time={duration(1)} disabled={fits < 1} onPress={() => onTrain(u.id, 1)} />
                    <TrainButton n={many} name={u.display_name} time={duration(many)} disabled={fits < many} onPress={() => onTrain(u.id, many)} />
                  </View>
                  {stock && ready > 0 ? (
                    <JuicyButton accessibilityRole="button" accessibilityLabel={`${u.display_name} entlassen`} onPress={() => onDisband(stock.id)} style={styles.disband}>
                      <Txt v="small" tone="bad">1 entlassen</Txt>
                    </JuicyButton>
                  ) : null}
                </View>
              </View>
              {traits.length > 0 ? (
                <View style={styles.traits}>
                  {traits.map((t) => (
                    <View key={t.text} style={styles.trait}>
                      <View style={[styles.sign, { backgroundColor: t.good ? colors.good : colors.bad }]}><Icon name={t.good ? 'plus' : 'minus'} size={10} /></View>
                      <Txt v="small" tone={t.good ? 'good' : 'bad'} style={styles.flex}>{t.text}</Txt>
                    </View>
                  ))}
                </View>
              ) : null}
            </Card>
          );
        })}
        <Txt v="small" tone="blueSoft" center>
          {maxLevel ? 'Größte Armee erreicht.' : `Mit Rathaus ${player.village_level + 1} bekommst du ${armyCapacity(config, player.village_level + 1)} Plätze.`} Entlassene Einheiten geben keine Rohstoffe zurück.
        </Txt>
        {locked.length > 0 ? <SectionTitle icon="schloss">Noch gesperrt</SectionTitle> : null}
        <View style={styles.lockedGrid}>
          {locked.map((u) => (
            <View key={u.id} style={styles.lockedTile} accessible accessibilityLabel={`${u.display_name}, ab Rathaus ${u.unlock_town_hall_level}`}>
              <UnitPicture type={u.id} role={u.role} size={52} dim />
              <Txt v="small" center numberOfLines={2} style={styles.lockedName}>{u.display_name}</Txt>
              <Chip icon="haus" style={styles.lockedChip}>ab {u.unlock_town_hall_level}</Chip>
            </View>
          ))}
        </View>
      </ScreenFrame>
    </View>
  );
}

function TrainButton({ n, name, time, disabled, onPress }: { n: number; name: string; time: string; disabled: boolean; onPress: () => void }): React.ReactElement {
  return (
    <GameButton size="sm" disabled={disabled} onPress={onPress} label={`${n} ${name} ausbilden, dauert ${time}`} style={styles.train}>
      <View>
        <Txt v="heading" tone="white" edge center>+{n}</Txt>
        <Txt v="tiny" tone="white" edge center numberOfLines={1}>{time}</Txt>
      </View>
    </GameButton>
  );
}

const styles = StyleSheet.create({
  wrap: { ...StyleSheet.absoluteFill, zIndex: 20 },
  flex: { flex: 1 },
  space: { backgroundColor: colors.navy, borderRadius: radius.lg, padding: space.md, gap: space.sm },
  spaceRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  have: { columnGap: space.lg },
  timeOnBlue: { color: colors.gold, fontSize: 13, fontFamily: fonts.display, fontWeight: 'normal', fontVariant: ['tabular-nums'] },
  card: { padding: space.sm, gap: space.sm },
  unit: { flexDirection: 'row', alignItems: 'center', gap: space.sm + 2 },
  traits: { gap: 2, paddingTop: 6, borderTopWidth: 1.5, borderTopColor: '#E3D0A2' },
  trait: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  sign: { width: 16, height: 16, borderRadius: 8, alignItems: 'center', justifyContent: 'center' },
  portrait: { width: 74, height: 78, borderRadius: radius.md, alignItems: 'center', justifyContent: 'flex-end', overflow: 'hidden', backgroundColor: '#8DB4EC', backgroundImage: gradient('#C6DCFA', '#7FA9E6'), borderWidth: 1.5, borderColor: '#4A76BC' },
  ready: { position: 'absolute', right: 5, bottom: 1, fontSize: 15, lineHeight: 19 },
  info: { flex: 1, gap: 2 },
  meta: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  housing: { flexDirection: 'row', alignItems: 'center', gap: 2 },
  time: { color: colors.warn, fontSize: 12, fontFamily: fonts.display, fontWeight: 'normal', fontVariant: ['tabular-nums'] },
  actions: { gap: 5 },
  trainRow: { flexDirection: 'row', gap: 6 },
  train: { width: 64 },
  disband: { alignItems: 'center', justifyContent: 'center', minHeight: 28, borderRadius: radius.sm, borderWidth: 1.5, borderColor: '#E3A9A0', backgroundColor: '#FFF1EC' },
  lockedGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  lockedTile: { width: '23.4%', alignItems: 'center', gap: 2, paddingVertical: space.sm, paddingHorizontal: 3, borderRadius: radius.md, backgroundColor: colors.cardDim, borderWidth: 1.5, borderColor: '#BFA36C' },
  lockedName: { minHeight: 32 },
  lockedChip: { alignSelf: 'center', backgroundColor: colors.card },
});
