import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { Player, ResourceCapacities } from '@village-wars/shared';
import { tradeReturn } from '@village-wars/shared';

interface Props {
  player: Player;
  capacities: ResourceCapacities | null;
  /** Kurs in Prozent (Stufe des Handelspostens). */
  rate: number;
  onTrade: (from: 'wood' | 'stone', amount: number) => void;
}

const ICON = { wood: '🪵', stone: '🪨' } as const;
const SHARES = [0.1, 0.5, 1];

/** Größte Menge, die vorhanden ist UND deren Ertrag noch ins Lager passt. */
function maxTrade(player: Player, capacities: ResourceCapacities | null, rate: number, from: 'wood' | 'stone'): number {
  const to = from === 'wood' ? 'stone' : 'wood';
  const room = capacities ? Math.max(0, capacities[to] - player[to]) : 0;
  return Math.max(0, Math.min(player[from], Math.floor((room * 100) / rate)));
}

/** Tausch-Knöpfe des Handelspostens: je Richtung 10 %, 50 % oder alles Mögliche. */
export function TradePanel({ player, capacities, rate, onTrade }: Props): React.ReactElement {
  return (
    <View style={styles.wrap}>
      {(['wood', 'stone'] as const).map((from) => {
        const to = from === 'wood' ? 'stone' : 'wood';
        const max = maxTrade(player, capacities, rate, from);
        return (
          <View key={from} style={styles.row}>
            {SHARES.map((share) => {
              const amount = Math.floor(max * share);
              const received = tradeReturn(amount, rate);
              const disabled = received < 1;
              return (
                <Pressable
                  key={share}
                  disabled={disabled}
                  onPress={() => onTrade(from, amount)}
                  style={[styles.btn, disabled && styles.disabled]}
                >
                  <Text style={styles.text} numberOfLines={1} adjustsFontSizeToFit>
                    {amount.toLocaleString('de-DE')} {ICON[from]} → {received.toLocaleString('de-DE')} {ICON[to]}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: 6 },
  row: { flexDirection: 'row', gap: 6 },
  btn: {
    flex: 1,
    borderRadius: 10,
    paddingVertical: 10,
    paddingHorizontal: 4,
    alignItems: 'center',
    backgroundColor: '#1f3a2a',
    borderWidth: 1,
    borderColor: '#2f6b45',
  },
  disabled: { opacity: 0.4 },
  text: { color: '#d5f5e0', fontSize: 11, fontWeight: '700' },
});
