import React from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { BattleHeroStats, FactionId, GameConfig } from '@village-wars/shared';
import { findUnitDefinition } from '@village-wars/shared';
import { colors, gradient, radius, space } from '../../theme';
import { Gloss } from '../ui/Gloss';
import { Icon, UnitPicture } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';
import { Txt } from '../ui/Txt';

/** Höhe der Leiste ohne Geräterand. */
export const DEPLOY_BAR = 128;

interface Props {
  config: GameConfig;
  faction: FactionId;
  /** Verbleibende Einheiten je Typ. */
  reserve: Record<string, number>;
  selectedType: string | null;
  onSelect: (type: string) => void;
  /** Einsatzbereiter Held (Roadmap P6) — eigener Anzeigename in der Leiste. */
  hero?: BattleHeroStats | null;
}

/** Untere Leiste im Kampf: Einheit wählen, dann aufs Feld tippen. */
export const DeployBar = React.memo(function DeployBar({ config, faction, reserve, selectedType, onSelect, hero }: Props): React.ReactElement {
  const insets = useSafeAreaInsets();
  const nameOf = (type: string) =>
    hero && type === hero.unit_type ? hero.display_name : (findUnitDefinition(config, type, faction)?.display_name ?? type);
  const types = Object.keys(reserve);
  return (
    <View style={[styles.wrap, { paddingBottom: insets.bottom + 6 }]}>
      <Txt v="small" tone="white" edge center numberOfLines={1}>
        {types.length === 0 ? 'Keine Einheiten. Bilde zuerst in der Armee welche aus.' : selectedType ? `${nameOf(selectedType)}: Tippe außerhalb der roten Fläche` : 'Wähle eine Einheit'}
      </Txt>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.content}>
        {types.map((t) => {
          const left = reserve[t] ?? 0;
          const active = selectedType === t;
          const disabled = left <= 0;
          const isHero = !!hero && t === hero.unit_type;
          return (
            <JuicyButton
              key={t}
              disabled={disabled}
              onPress={() => onSelect(t)}
              accessibilityRole="button"
              accessibilityLabel={`${nameOf(t)}, noch ${left}`}
              accessibilityState={{ selected: active, disabled }}
              style={[styles.item, isHero && styles.itemHero, active && styles.itemActive, disabled && styles.itemEmpty]}
            >
              <Gloss r={11} />
              {isHero ? <Icon name="held" size={56} /> : <UnitPicture type={t} role={findUnitDefinition(config, t, faction)?.role} size={62} />}
              <Txt v="heading" tone="white" edge style={styles.count}>×{left}</Txt>
              <View style={styles.nameWrap}>
                <Txt v="tiny" tone="white" center numberOfLines={1} adjustsFontSizeToFit>{nameOf(t)}</Txt>
              </View>
            </JuicyButton>
          );
        })}
      </ScrollView>
    </View>
  );
});

const styles = StyleSheet.create({
  wrap: {
    position: 'absolute', left: 0, right: 0, bottom: 0, zIndex: 6, gap: 6, paddingTop: 6,
    backgroundColor: 'rgba(18,40,79,0.93)', backgroundImage: gradient('rgba(38,82,150,0.94)', 'rgba(14,32,66,0.96)'), borderTopWidth: 3, borderTopColor: colors.gold,
  },
  content: { paddingHorizontal: space.sm, paddingTop: 2, gap: space.sm, minWidth: '100%', justifyContent: 'center' },
  item: {
    width: 74, height: 92, borderRadius: radius.md, overflow: 'hidden', alignItems: 'center', justifyContent: 'flex-start',
    backgroundColor: '#7FA9E6', backgroundImage: gradient('#C6DCFA', '#6E9BDD'), borderWidth: 2.5, borderBottomWidth: 5, borderColor: '#1B3F7C',
  },
  // Gleiche Raender wie sonst, damit beim Auswaehlen nichts springt.
  itemActive: { borderColor: colors.gold, backgroundColor: '#FFE08A', backgroundImage: gradient('#FFF3C9', '#F3BE48') },
  itemHero: { backgroundColor: '#E9C063', backgroundImage: gradient('#FFE9AE', '#E2AE3E') },
  itemEmpty: { opacity: 0.4 },
  count: { position: 'absolute', top: 1, right: 4 },
  nameWrap: { position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: 3, paddingVertical: 2, backgroundColor: 'rgba(13,29,64,0.86)' },
});
