import React from 'react';
import { StyleSheet, View } from 'react-native';
import type { Player, ResourceCapacities } from '@village-wars/shared';
import { tradeReturn } from '@village-wars/shared';
import { colors, radius, space } from '../../theme';
import { AMOUNT_ICONS, AMOUNT_NAMES } from '../ui/Bits';
import { GameButton } from '../ui/GameButton';
import { Icon } from '../ui/Icon';
import { Txt } from '../ui/Txt';
import { fmt } from '../ui/format';

interface Props {
  player: Player;
  capacities: ResourceCapacities | null;
  /** Kurs in Prozent (Stufe des Handelspostens). */
  rate: number;
  onTrade: (from: 'wood' | 'stone', amount: number) => void;
}

const SHARES = [0.1, 0.5, 1];

/** Größte Menge, die vorhanden ist UND deren Ertrag noch ins Lager passt. */
function maxTrade(player: Player, capacities: ResourceCapacities | null, rate: number, from: 'wood' | 'stone'): number {
  const to = from === 'wood' ? 'stone' : 'wood';
  const room = capacities ? Math.max(0, capacities[to] - player[to]) : 0;
  return Math.max(0, Math.min(player[from], Math.floor((room * 100) / rate)));
}

/** Tausch im Handelsposten: je Richtung eine Zeile mit drei Mengen, darunter steht der Ertrag. */
export function TradePanel({ player, capacities, rate, onTrade }: Props): React.ReactElement {
  return (
    <View style={styles.wrap}>
      <Txt v="small" tone="soft">Tauschen: Für 100 bekommst du {rate}.</Txt>
      {(['wood', 'stone'] as const).map((from) => {
        const to = from === 'wood' ? 'stone' : 'wood';
        const max = maxTrade(player, capacities, rate, from);
        return (
          <View key={from} style={styles.row}>
            <View style={styles.way}>
              <Icon name={AMOUNT_ICONS[from]} size={26} />
              <Txt v="heading" tone="soft">›</Txt>
              <Icon name={AMOUNT_ICONS[to]} size={26} />
            </View>
            {SHARES.map((share) => {
              const amount = Math.floor(max * share);
              const received = tradeReturn(amount, rate);
              return (
                <GameButton
                  key={share}
                  size="sm"
                  tone="paper"
                  style={styles.btn}
                  disabled={received < 1}
                  label={`${fmt(amount)} ${AMOUNT_NAMES[from]} gegen ${fmt(received)} ${AMOUNT_NAMES[to]} tauschen`}
                  onPress={() => onTrade(from, amount)}
                >
                  <View>
                    <Txt v="label" center numberOfLines={1}>{fmt(amount)}</Txt>
                    <Txt v="tiny" tone="good" center numberOfLines={1}>+{fmt(received)}</Txt>
                  </View>
                </GameButton>
              );
            })}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: space.sm, backgroundColor: colors.cardDim, borderRadius: radius.md, padding: space.sm },
  row: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  way: { flexDirection: 'row', alignItems: 'center', gap: 2, width: 68 },
  btn: { flex: 1 },
});
