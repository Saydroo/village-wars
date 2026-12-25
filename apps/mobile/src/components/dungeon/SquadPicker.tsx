import React from 'react';
import { StyleSheet, View } from 'react-native';
import { dungeonTraits, getUnitCombatStats, housingUsed, unitHousing, unitsForFaction, type FactionId, type GameConfig } from '@village-wars/shared';
import { colors, gradient, radius, space } from '../../theme';
import { Bar } from '../ui/Bits';
import { GameButton } from '../ui/GameButton';
import { Icon, UnitPicture } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';
import { Txt } from '../ui/Txt';

interface Props {
  config: GameConfig;
  faction: FactionId;
  /** Erforschte Stufen: Leben und Schaden wie im Kampf. */
  levels: Record<string, number> | undefined;
  /** Fertige Einheiten zu Hause. */
  ready: Record<string, number>;
  squad: Record<string, number>;
  capacity: number;
  /** Neue Auswahl; null = wieder automatisch füllen. */
  onChange: (squad: Record<string, number> | null) => void;
}

/** Trupp für den Dungeon zusammenstellen: Der Platz ist knapp, also zählt, wer mitkommt. */
export function SquadPicker({ config, faction, levels, ready, squad, capacity, onChange }: Props): React.ReactElement {
  const list = unitsForFaction(config, faction).filter((u) => (ready[u.id] ?? 0) > 0);
  if (list.length === 0) return <Txt tone="soft">Du hast gerade keine fertigen Einheiten. Bilde zuerst welche aus.</Txt>;
  const used = housingUsed(config, Object.entries(squad).map(([unit_type, quantity]) => ({ unit_type, quantity })));
  const free = capacity - used;
  const set = (type: string, n: number): void => onChange({ ...squad, [type]: n });
  return (
    <View style={styles.box}>
      <View style={styles.row}>
        <Txt v="heading" style={styles.flex}>Dein Trupp</Txt>
        <GameButton title="Leeren" label="Trupp leeren" size="sm" tone="paper" disabled={used === 0} onPress={() => onChange({})} />
        <GameButton title="Auffüllen" size="sm" label="Trupp automatisch auffüllen" onPress={() => onChange(null)} />
      </View>
      <View style={styles.row}>
        <Icon name="platz" size={26} />
        <Bar value={used} max={capacity} height={22} style={styles.flex} color={free === 0 ? '#E08A12' : '#4DB53A'} label={`${used} von ${capacity} Plätzen${free === 0 ? ' · voll' : ''}`} />
      </View>
      {list.map((u) => {
        const n = squad[u.id] ?? 0;
        const have = ready[u.id]!;
        const size = unitHousing(config, u.id);
        const stats = getUnitCombatStats(config, u.id, faction, levels?.[u.id] ?? 1);
        const traits = dungeonTraits(config, u.id, faction);
        const more = n < have && size <= free;
        return (
          <View key={u.id} style={[styles.unit, n > 0 && styles.unitOn]}>
            <View style={styles.portrait}><UnitPicture type={u.id} role={u.role} size={52} dim={n === 0} /></View>
            <View style={styles.info}>
              <View style={styles.name}>
                <Txt v="label" numberOfLines={1} style={styles.shrink}>{u.display_name}</Txt>
                <Icon name="platz" size={14} /><Txt v="small" tone="soft">{size}</Txt>
              </View>
              {stats ? (
                <Txt v="tiny" tone="soft" numberOfLines={1}>
                  {Math.round(stats.hp)} Leben · {stats.dps > 0 ? `${Math.round(stats.dps)} Schaden` : `heilt ${Math.round(stats.hps)}`}
                </Txt>
              ) : null}
              {traits.length > 0 ? (
                <Txt v="tiny" numberOfLines={2}>
                  {traits.map((t, i) => <Txt key={t.text} v="tiny" tone={t.good ? 'good' : 'bad'}>{i > 0 ? ' · ' : ''}{t.text.replace(/ /g, '\u00a0')}</Txt>)}
                </Txt>
              ) : null}
            </View>
            <Step sign="minus" name={u.display_name} disabled={n === 0} onPress={() => set(u.id, n - 1)} />
            <View style={styles.count} accessible accessibilityLabel={`${n} von ${have} ${u.display_name} im Trupp`}>
              <Txt v="title" center>{n}</Txt>
              <Txt v="tiny" tone="soft" center>von {have}</Txt>
            </View>
            <Step sign="plus" name={u.display_name} disabled={!more} onPress={() => set(u.id, n + 1)} />
          </View>
        );
      })}
    </View>
  );
}

function Step({ sign, name, disabled, onPress }: { sign: 'plus' | 'minus'; name: string; disabled: boolean; onPress: () => void }): React.ReactElement {
  return (
    <JuicyButton
      disabled={disabled}
      onPress={onPress}
      hitSlop={6}
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      accessibilityLabel={sign === 'plus' ? `Eine Einheit ${name} mehr` : `Eine Einheit ${name} weniger`}
      style={[styles.step, sign === 'plus' ? styles.plus : styles.minus, disabled && styles.off]}
    >
      <Icon name={sign} size={18} />
    </JuicyButton>
  );
}

const styles = StyleSheet.create({
  box: { gap: space.sm },
  flex: { flex: 1 },
  shrink: { flexShrink: 1 },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  unit: { flexDirection: 'row', alignItems: 'center', gap: 6, padding: 6, borderRadius: radius.md, backgroundColor: colors.cardDim, borderWidth: 1.5, borderColor: 'transparent' },
  unitOn: { backgroundColor: colors.card, borderColor: '#BFA36C' },
  portrait: { width: 54, height: 56, borderRadius: radius.sm, alignItems: 'center', justifyContent: 'flex-end', overflow: 'hidden', backgroundColor: '#8DB4EC', backgroundImage: gradient('#C6DCFA', '#7FA9E6') },
  info: { flex: 1, gap: 1 },
  name: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  count: { width: 46 },
  step: { width: 40, height: 40, borderRadius: radius.sm, alignItems: 'center', justifyContent: 'center', borderBottomWidth: 3 },
  plus: { backgroundColor: colors.good, borderColor: '#1F6B1C' },
  minus: { backgroundColor: colors.bad, borderColor: '#7E1D16' },
  off: { opacity: 0.35 },
});
