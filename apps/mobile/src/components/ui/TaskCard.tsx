import React from 'react';
import { StyleSheet, View } from 'react-native';
import { colors, gradient, radius, space } from '../../theme';
import { AmountRow, Bar, type Amounts } from './Bits';
import { GameButton } from './GameButton';
import { Icon, type IconName } from './Icon';
import { Card } from './Panel';
import { Txt } from './Txt';
import { fmt } from './format';

interface Props {
  icon: IconName;
  title: string;
  text?: string;
  value: number;
  target: number;
  reward: Amounts;
  /** offen, abholbar, abgeholt oder noch gesperrt. */
  state: 'open' | 'ready' | 'done' | 'locked';
  /** Beschriftung der Leiste statt „3 / 5". */
  progress?: string;
  /** Rechts oben, z. B. Stufe eines Erfolgs. */
  extra?: React.ReactNode;
  onClaim: () => void;
}

/** Aufgabe mit Fortschritt und Belohnung: Quests, Erfolge, Erste Schritte und Events sehen gleich aus. */
export function TaskCard({ icon, title, text, value, target, reward, state, progress, extra, onClaim }: Props): React.ReactElement {
  const ready = state === 'ready';
  return (
    <Card tone={ready ? 'gold' : state === 'open' ? 'plain' : 'dim'} style={state === 'locked' && styles.locked}>
      <View style={styles.top}>
        <View style={[styles.icon, ready && styles.iconReady]}><Icon name={icon} size={42} /></View>
        <View style={styles.text}>
          <View style={styles.titleRow}>
            <Txt v="heading" style={styles.title}>{title}</Txt>
            {extra}
          </View>
          {text ? <Txt v="small" tone="soft">{text}</Txt> : null}
        </View>
      </View>
      {state === 'done' || state === 'locked' ? null : (
        <Bar value={value} max={target} color={ready ? '#4DB53A' : '#3F7FDB'} label={progress ?? `${fmt(Math.min(value, target))} / ${fmt(target)}`} />
      )}
      <View style={styles.bottom}>
        <AmountRow amounts={reward} size="md" style={styles.reward} />
        {ready ? (
          <GameButton title="Abholen" size="sm" cue="reward" label={`${title}: Belohnung abholen`} onPress={onClaim} />
        ) : state === 'done' ? (
          <View style={styles.state}><Icon name="haken" size={22} /><Txt v="label" tone="good">Abgeholt</Txt></View>
        ) : state === 'locked' ? (
          <View style={styles.state}><Icon name="schloss" size={20} /><Txt v="label" tone="soft">Noch gesperrt</Txt></View>
        ) : null}
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  top: { flexDirection: 'row', gap: space.md, alignItems: 'center' },
  icon: {
    width: 56, height: 56, borderRadius: radius.md, alignItems: 'center', justifyContent: 'center',
    backgroundColor: '#8DB4EC', backgroundImage: gradient('#C6DCFA', '#7FA9E6'), borderWidth: 1.5, borderColor: '#4A76BC',
  },
  iconReady: { backgroundColor: '#F2C04A', backgroundImage: gradient('#FFE9AE', '#F0B93C'), borderColor: colors.goldDark },
  text: { flex: 1, gap: 2 },
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  title: { flex: 1 },
  bottom: { flexDirection: 'row', alignItems: 'center', gap: space.sm, minHeight: 30 },
  reward: { flex: 1 },
  state: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  locked: { opacity: 0.75 },
});
