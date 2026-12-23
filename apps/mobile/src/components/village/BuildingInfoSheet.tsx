import React from 'react';
import { Image, StyleSheet, View, type LayoutChangeEvent } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { Building, GameConfig, Player, ResourceCapacities } from '@village-wars/shared';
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
import { colors, fonts, gradient, radius, space } from '../../theme';
import { AmountRow, Chip } from '../ui/Bits';
import { Countdown } from '../ui/Countdown';
import { GameButton } from '../ui/GameButton';
import { DECOR } from '../ui/headerSources';
import { BuildingPicture, Icon, type IconName } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';
import { CloseButton } from '../ui/Panel';
import { Txt } from '../ui/Txt';
import { fmt, formatMinutes } from '../ui/format';
import { useBack } from '../ui/useBack';
import { buildingName } from './buildingNames';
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
  /** Höhe des Fensters, damit die Karte das Gebäude darüber rückt. */
  onHeight: (height: number) => void;
}

/** Fenster zum ausgewählten Gebäude: Bild, Nutzen, Ausbau und Aktionen. */
export function BuildingInfoSheet({
  config, player, building, buildings, capacities, onUpgrade, onUpgradeWalls, onTrade, onSkip, onMove, onStore, onDelete, onClose, onHeight,
}: Props): React.ReactElement {
  const insets = useSafeAreaInsets();
  useBack(onClose);
  const type = building.building_type;
  const underConstruction = building.level < 1;
  const name = buildingName(config, type, player.faction);
  const tier = tierName(type, building.level);
  const maxLevel = getBuildingMaxLevel(config, type);
  const atMax = maxLevel !== null && building.level >= maxLevel;
  const next = building.level + 1;
  const nextCost = atMax ? null : getUpgradeCost(config, type, next, player.faction, buildings);
  const lockedByTownHall = !!nextCost && needsHigherTownHall(type, next, player.village_level);

  const prod = buildingProductionPerHour(config, type, building.level, player.faction, buildings);
  const effect = buildingEffectText(config, player.faction, type, building.level);
  const nextEffect = effect && !atMax ? buildingEffectText(config, player.faction, type, next) : null;
  // Kurs wie auf dem Server: es zählt der Handelsposten mit der höchsten Stufe.
  const tradeRate = type === 'trade_post' && !underConstruction ? villageEffectPercent(config, player.faction, buildings, 'trade') : 0;

  // Mauern: alle Segmente dieser Stufe auf einmal, so viele der Vorrat hergibt.
  const sameWalls = type === 'wall' ? buildings.filter((b) => b.building_type === 'wall' && b.level === building.level && !b.is_upgrading).length : 0;
  const wallCount = nextCost?.stone ? Math.min(sameWalls, Math.floor(player.stone / nextCost.stone)) : 0;

  const remainingMin = building.is_upgrading && building.upgrade_finish_at
    ? Math.max(0, (Date.parse(building.upgrade_finish_at) - Date.now()) / 60000)
    : 0;

  return (
    <View style={[styles.sheet, { paddingBottom: insets.bottom + space.sm }]} onLayout={(e: LayoutChangeEvent) => onHeight(e.nativeEvent.layout.height)}>
      <View style={styles.head}>
        <View style={styles.picture}><BuildingPicture type={type} level={building.level} size={84} /></View>
        <View style={styles.titles}>
          <Txt v="title" tone="white" edge numberOfLines={1} adjustsFontSizeToFit>{name}</Txt>
          <View style={styles.chips}>
            <Chip tone="gold">{underConstruction ? 'Im Bau' : `Stufe ${building.level}${maxLevel ? ` von ${maxLevel}` : ''}`}</Chip>
            {!underConstruction && tier ? <Chip tone="blue">{tier}</Chip> : null}
          </View>
        </View>
        <CloseButton onPress={onClose} />
      </View>

      <View style={styles.body}>
        {prod.wood > 0 ? <Line icon="holz">Bringt {fmt(Math.round(prod.wood))} Holz pro Stunde</Line> : null}
        {prod.stone > 0 ? <Line icon="stein">Bringt {fmt(Math.round(prod.stone))} Stein pro Stunde</Line> : null}
        {prod.gold > 0 ? <Line icon="gold">Bringt {fmt(Math.round(prod.gold))} Gold pro Stunde</Line> : null}
        {effect ? <Line icon="stern">{effect}</Line> : null}
        {nextEffect ? <Line icon="hoch" soft>Stufe {next}: {nextEffect}</Line> : null}
        {tradeRate > 0 ? <TradePanel player={player} capacities={capacities} rate={tradeRate} onTrade={onTrade} /> : null}

        {building.is_upgrading && building.upgrade_finish_at ? (
          <View style={styles.build}>
            <View style={styles.buildTime}>
              <Icon name="zeit" size={30} />
              <View>
                <Txt v="small" tone="soft">{underConstruction ? 'Wird gebaut' : `Ausbau auf Stufe ${next}`}</Txt>
                <Countdown until={[building.upgrade_finish_at]} style={styles.countdown} />
              </View>
            </View>
            <GameButton title="Sofort fertig" tone="purple" icon="blitz" onPress={onSkip}>
              <AmountRow amounts={{ gold_bars: skipCostBars(config, remainingMin) }} tone="white" size="md" />
            </GameButton>
          </View>
        ) : atMax ? (
          <Line icon="krone">Höchste Stufe erreicht.</Line>
        ) : lockedByTownHall ? (
          <Line icon="schloss">Stufe {next} geht erst ab Rathaus Stufe {next}. Baue zuerst dein Rathaus aus.</Line>
        ) : nextCost ? (
          <>
          <NextLevel type={type} level={building.level} />
          <GameButton onPress={onUpgrade} label={`${name} auf Stufe ${next} ausbauen`} size="lg">
            <Icon name="bauen" size={36} />
            <View>
              <Txt v="heading" tone="white" edge>Ausbau auf Stufe {next}</Txt>
              <View style={styles.costLine}>
                <AmountRow amounts={nextCost} have={player} tone="white" />
                <Icon name="zeit" size={18} />
                <Txt v="label" tone="white" edge>{nextCost.build_time_minutes ? formatMinutes(nextCost.build_time_minutes) : 'sofort'}</Txt>
              </View>
            </View>
          </GameButton>
          </>
        ) : (
          <Line icon="schloss">Dieses Gebäude lässt sich noch nicht ausbauen.</Line>
        )}

        {nextCost && sameWalls > 1 && !lockedByTownHall ? (
          <GameButton
            tone="gold"
            icon="mauer"
            size="sm"
            disabled={wallCount < 1}
            title={wallCount < 1 ? `Zu wenig Stein für ${sameWalls} Mauern` : `${wallCount < sameWalls ? `${wallCount} von ${sameWalls}` : `Alle ${sameWalls}`} Mauern ausbauen`}
            onPress={() => onUpgradeWalls(building.level)}
          >
            {wallCount > 0 ? <AmountRow amounts={{ stone: wallCount * nextCost.stone }} tone="white" /> : null}
          </GameButton>
        ) : null}

        {!building.is_upgrading ? (
          <View style={styles.actions}>
            <Action icon="bewegen" label="Verschieben" onPress={onMove} />
            <Action icon="inventar" label="Einlagern" onPress={onStore} />
            {type !== 'town_hall' ? <Action icon="abriss" label="Abreißen" onPress={onDelete} /> : null}
          </View>
        ) : null}
      </View>
    </View>
  );
}

/** So sieht das Gebaeude jetzt aus und so nach dem Ausbau. */
function NextLevel({ type, level }: { type: string; level: number }): React.ReactElement {
  return (
    <View style={styles.next} accessible accessibilityLabel={`Vorschau auf Stufe ${level + 1}`}>
      <View style={styles.nextSide}>
        <BuildingPicture type={type} level={level} size={76} />
        <Txt v="tiny" tone="soft">Stufe {level}</Txt>
      </View>
      <Icon name="hoch" size={34} style={styles.nextArrow} />
      <View style={styles.nextSide}>
        <Image source={DECOR.strahlen.src} style={styles.nextRays} fadeDuration={0} accessible={false} />
        <BuildingPicture type={type} level={level + 1} size={96} />
        <Txt v="label" tone="good">Stufe {level + 1}</Txt>
      </View>
    </View>
  );
}

function Line({ icon, soft, children }: { icon: IconName; soft?: boolean; children: React.ReactNode }): React.ReactElement {
  return (
    <View style={styles.line}>
      <Icon name={icon} size={22} />
      <Txt tone={soft ? 'soft' : 'ink'} style={styles.lineText}>{children}</Txt>
    </View>
  );
}

function Action({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }): React.ReactElement {
  return (
    <JuicyButton onPress={onPress} wrapStyle={styles.actionWrap} style={styles.action} accessibilityRole="button" accessibilityLabel={label}>
      <Icon name={icon} size={24} />
      <Txt v="label" numberOfLines={1}>{label}</Txt>
    </JuicyButton>
  );
}

const styles = StyleSheet.create({
  sheet: { position: 'absolute', left: 0, right: 0, bottom: 0, zIndex: 10, backgroundColor: colors.paper, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, borderWidth: 3, borderBottomWidth: 0, borderColor: colors.gold },
  next: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: space.lg, borderRadius: radius.lg, borderWidth: 2, borderColor: '#4A76BC', backgroundColor: '#A9CBF4', backgroundImage: gradient('#D5E7FC', '#8DB8EE'), paddingVertical: 4, overflow: 'hidden' },
  nextSide: { width: 116, alignItems: 'center', justifyContent: 'flex-end' },
  nextArrow: { transform: [{ rotate: '90deg' }] },
  nextRays: { position: 'absolute', width: 210, height: 210, top: -58, alignSelf: 'center', opacity: 0.75 },
  head: {
    flexDirection: 'row', alignItems: 'center', gap: space.md, paddingRight: space.md, paddingLeft: 108, height: 66,
    borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, borderBottomWidth: 3, borderBottomColor: colors.gold,
    backgroundColor: colors.royal, backgroundImage: gradient('#3B77CF', '#24528F'),
  },
  // Das Bild ragt über die Kopfzeile hinaus.
  picture: { position: 'absolute', left: 10, bottom: -6, width: 90, height: 90, alignItems: 'center', justifyContent: 'flex-end' },
  titles: { flex: 1, gap: 3 },
  chips: { flexDirection: 'row', gap: 6 },
  body: { padding: space.md, gap: space.sm + 2 },
  line: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  lineText: { flex: 1 },
  build: { gap: space.sm },
  buildTime: { flexDirection: 'row', alignItems: 'center', gap: space.sm, backgroundColor: colors.card, borderRadius: radius.md, borderWidth: 1.5, borderColor: colors.line, padding: space.sm },
  countdown: { color: colors.warn, fontSize: 18, fontFamily: fonts.display, fontWeight: 'normal', fontVariant: ['tabular-nums'] },
  costLine: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  actions: { flexDirection: 'row', gap: space.sm },
  actionWrap: { flex: 1 },
  action: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 5, minHeight: 44, borderRadius: radius.md,
    backgroundColor: colors.card, backgroundImage: gradient('#FFFDF5', '#F1DFB6'), borderWidth: 1.5, borderBottomWidth: 4, borderColor: '#CDAE6E', paddingHorizontal: 4,
  },
});
