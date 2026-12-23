import React from 'react';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { ArmyResponse, Building, GameConfig, Player, ResourceCapacities } from '@village-wars/shared';
import { armyCapacity, housingUsed } from '@village-wars/shared';
import { buttonTones, colors, fonts, gradient, radius, resourceColors, shadows, space } from '../../theme';
import { Badge } from '../ui/Bits';
import { Countdown } from '../ui/Countdown';
import { Gloss, Nudge } from '../ui/Gloss';
import { Icon, type IconName } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';
import { Txt } from '../ui/Txt';
import { fmt } from '../ui/format';
import { buildingName } from './buildingNames';

/** Hoehe der oberen bzw. unteren Bedienung ohne Geraeterand: so viel der Karte liegt darunter. */
export const HUD_TOP = 104;
export const HUD_BOTTOM = 92;

/** Oben: Spieler, Waehrungen, Rohstoffe und was gerade gebaut wird. */
export function TopHud({ player, capacities, buildings, config, onShop, onRanking, onSelectBuilding }: {
  player: Player;
  capacities: ResourceCapacities | null;
  buildings: Building[];
  config: GameConfig;
  onShop: () => void;
  onRanking: () => void;
  onSelectBuilding: (id: string) => void;
}): React.ReactElement {
  const insets = useSafeAreaInsets();
  const works = buildings.filter((b) => b.is_upgrading && b.upgrade_finish_at)
    .sort((a, b) => Date.parse(a.upgrade_finish_at!) - Date.parse(b.upgrade_finish_at!));
  return (
    <View style={[styles.top, { paddingTop: insets.top + 6 }]} pointerEvents="box-none">
      <View style={styles.row} pointerEvents="box-none">
        <JuicyButton
          onPress={onRanking}
          wrapStyle={styles.playerWrap}
          style={styles.player}
          accessibilityRole="button"
          accessibilityLabel={`${player.username}, Rathaus Stufe ${player.village_level}, ${player.trophies} Trophäen. Rangliste öffnen`}
        >
          <View style={styles.level}>
            <Gloss r={9} />
            <Txt v="title" tone="white" edge>{player.village_level}</Txt>
          </View>
          <View style={styles.playerText}>
            <Txt v="heading" tone="white" edge numberOfLines={1}>{player.username}</Txt>
            <View style={styles.trophies}>
              <Icon name="rangliste" size={16} />
              <Txt v="label" tone="gold" edge>{fmt(player.trophies)}</Txt>
            </View>
          </View>
        </JuicyButton>
        <Purse icon="juwel" name="Diamanten" value={player.gems} onPress={onShop} />
        <Purse icon="barren" name="Goldbarren" value={player.gold_bars} onPress={onShop} />
      </View>
      <View style={styles.row} pointerEvents="none">
        <ResourceBar icon="holz" name="Holz" value={player.wood} cap={capacities?.wood} color={resourceColors.wood} />
        <ResourceBar icon="stein" name="Stein" value={player.stone} cap={capacities?.stone} color={resourceColors.stone} />
        <ResourceBar icon="gold" name="Gold" value={player.gold} cap={capacities?.gold} color={resourceColors.gold} />
      </View>
      {works.length > 0 ? (
        <View style={styles.works} pointerEvents="box-none">
          {works.slice(0, 2).map((b) => (
            <JuicyButton key={b.id} onPress={() => onSelectBuilding(b.id)} style={styles.work} accessibilityRole="button" accessibilityLabel={`Baustelle ${buildingName(config, b.building_type, player.faction)}`}>
              <Icon name="bauen" size={18} />
              <Txt v="small" tone="white" numberOfLines={1} style={styles.workName}>{buildingName(config, b.building_type, player.faction)}</Txt>
              <Countdown until={[b.upgrade_finish_at!]} style={styles.workTime} />
            </JuicyButton>
          ))}
          {works.length > 2 ? <View style={styles.work}><Txt v="small" tone="white">+{works.length - 2}</Txt></View> : null}
        </View>
      ) : null}
    </View>
  );
}

function Purse({ icon, name, value, onPress }: { icon: IconName; name: string; value: number; onPress: () => void }): React.ReactElement {
  return (
    <JuicyButton onPress={onPress} hitSlop={6} style={styles.purse} accessibilityRole="button" accessibilityLabel={`${fmt(value)} ${name}. Shop öffnen`}>
      <Icon name={icon} size={24} />
      <Txt v="label" tone="white" edge>{fmt(value)}</Txt>
      <View style={styles.plus}><Icon name="plus" size={11} /></View>
    </JuicyButton>
  );
}

function ResourceBar({ icon, name, value, cap, color }: { icon: IconName; name: string; value: number; cap?: number; color: string }): React.ReactElement {
  const full = cap !== undefined && value >= cap;
  return (
    <View style={styles.resource} accessible accessibilityLabel={`${name}: ${fmt(value)}${cap !== undefined ? ` von ${fmt(cap)}` : ''}`}>
      <View style={styles.resourceBar}>
        <View style={[styles.resourceFill, { backgroundColor: color, width: `${cap ? Math.min(100, (value / cap) * 100) : 0}%` }]} />
        <Txt v="label" tone="white" edge numberOfLines={1} style={styles.resourceValue}>{fmt(value)}</Txt>
        <Txt v="tiny" tone={full ? 'gold' : 'blueSoft'} edge numberOfLines={1} style={styles.resourceCap}>
          {cap === undefined ? ' ' : full ? 'Lager voll' : `max. ${fmt(cap)}`}
        </Txt>
      </View>
      <Icon name={icon} size={34} style={styles.resourceIcon} />
    </View>
  );
}

export interface SideItem {
  id: string;
  icon: IconName;
  label: string;
  badge?: number;
  onPress: () => void;
}

/** Links: was heute zu tun ist (Event, Quests, Erste Schritte). */
export function SideButtons({ items }: { items: SideItem[] }): React.ReactElement {
  const insets = useSafeAreaInsets();
  return (
    <View style={[styles.side, { bottom: insets.bottom + HUD_BOTTOM + space.sm }]} pointerEvents="box-none">
      {items.map((it) => (
        <JuicyButton key={it.id} onPress={it.onPress} style={styles.sideBtn} accessibilityRole="button" accessibilityLabel={`${it.label}${it.badge ? `, ${it.badge} abholbar` : ''}`}>
          <Gloss r={12} />
          <Nudge on={!!it.badge}><Icon name={it.icon} size={36} /></Nudge>
          <Txt v="tiny" tone="white" edge numberOfLines={1}>{it.label}</Txt>
          <Badge count={it.badge} style={styles.corner} />
        </JuicyButton>
      ))}
    </View>
  );
}

/** Unten: die fuenf Hauptwege — Angreifen, Armee, Clan, Menue, Bauen. */
export function Dock({ config, player, army, menuBadge, onAttack, onArmy, onClan, onMenu, onBuild }: {
  config: GameConfig;
  player: Player;
  army: ArmyResponse | null;
  menuBadge: number;
  onAttack: () => void;
  onArmy: () => void;
  onClan: () => void;
  onMenu: () => void;
  onBuild: () => void;
}): React.ReactElement {
  const insets = useSafeAreaInsets();
  const training = army?.training ?? [];
  const used = housingUsed(config, [...(army?.units ?? []), ...training]);
  return (
    <View style={[styles.dock, { paddingBottom: insets.bottom + space.sm }]} pointerEvents="box-none">
      <DockButton big tone="orange" icon="angriff" label="Angriff" hint="Gegner suchen und angreifen" onPress={onAttack} />
      <DockButton icon="armee" label="Armee" hint={`Armee, ${used} von ${armyCapacity(config, player.village_level)} Plätzen belegt`} onPress={onArmy}
        sub={`${used}/${armyCapacity(config, player.village_level)}`}
        top={training.length ? <Countdown until={training.map((t) => t.finish_at)} style={styles.dockTime} /> : null}
      />
      <DockButton icon="clan" label="Clan" onPress={onClan} />
      <DockButton icon="menue" label="Menü" badge={menuBadge} onPress={onMenu} />
      <DockButton big tone="green" icon="bauen" label="Bauen" hint="Gebäude bauen" onPress={onBuild} />
    </View>
  );
}

function DockButton({ big, tone = 'blue', icon, label, hint, sub, badge, top, onPress }: {
  big?: boolean; tone?: 'orange' | 'green' | 'blue'; icon: IconName; label: string; hint?: string; sub?: string; badge?: number; top?: React.ReactNode; onPress: () => void;
}): React.ReactElement {
  const [a, b, edge] = buttonTones[tone];
  return (
    <JuicyButton
      onPress={onPress}
      wrapStyle={big ? styles.dockBig : styles.dockSmall}
      style={[styles.dockBtn, big && styles.dockBtnBig, { backgroundColor: b, backgroundImage: gradient(a, b), borderColor: edge }]}
      accessibilityRole="button"
      accessibilityLabel={hint ?? label}
    >
      <Gloss r={big ? 17 : 12} />
      <Nudge on={!!badge}><Icon name={icon} size={big ? 48 : 34} /></Nudge>
      <Txt v={big ? 'label' : 'tiny'} tone="white" edge numberOfLines={1} adjustsFontSizeToFit>{label}</Txt>
      {sub ? <Txt v="tiny" tone="white" edge numberOfLines={1} style={styles.dockSub}>{sub}</Txt> : null}
      <Badge count={badge} style={styles.corner} />
      {top ? <View style={styles.dockTop}>{top}</View> : null}
    </JuicyButton>
  );
}

const styles = StyleSheet.create({
  top: {
    position: 'absolute', left: 0, right: 0, top: 0, zIndex: 6,
    paddingHorizontal: space.sm, paddingBottom: space.lg, gap: 7,
    // Leichte Abdunklung: auch auf Schnee bleibt alles lesbar (auch die Uhr des Geraets).
    backgroundImage: 'linear-gradient(180deg, rgba(10,24,56,0.72) 0%, rgba(10,24,56,0.38) 62%, rgba(10,24,56,0) 100%)',
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  playerWrap: { flex: 1 },
  player: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  level: {
    width: 46, height: 46, borderRadius: 15, alignItems: 'center', justifyContent: 'center',
    backgroundColor: colors.royal, backgroundImage: gradient('#6EA8F5', '#24528F'),
    borderWidth: 3, borderColor: colors.gold, boxShadow: shadows.float,
  },
  playerText: { flex: 1 },
  trophies: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  purse: {
    flexDirection: 'row', alignItems: 'center', gap: 4, height: 32, paddingLeft: 5, paddingRight: 5,
    borderRadius: radius.full, backgroundColor: colors.glass, borderWidth: 1.5, borderColor: '#4A76BC',
  },
  plus: { width: 19, height: 19, borderRadius: 10, alignItems: 'center', justifyContent: 'center', backgroundColor: '#45A833', borderWidth: 1, borderColor: '#A9E88F' },
  resource: { flex: 1, height: 36, justifyContent: 'center' },
  resourceBar: {
    marginLeft: 14, height: 36, borderRadius: 11, backgroundColor: colors.glass, borderWidth: 1.5, borderColor: '#0A1734',
    overflow: 'hidden', justifyContent: 'center',
  },
  resourceFill: { position: 'absolute', left: 0, top: 0, bottom: 0, opacity: 0.94, backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.48) 0%, rgba(255,255,255,0.08) 46%, rgba(0,0,0,0.08) 54%, rgba(0,0,0,0.20) 100%)' },
  resourceValue: { paddingRight: 7, textAlign: 'right', fontSize: 14, lineHeight: 16, fontVariant: ['tabular-nums'] },
  resourceCap: { paddingRight: 7, textAlign: 'right', fontSize: 9.5, lineHeight: 12 },
  resourceIcon: { position: 'absolute', left: 0 },
  works: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  work: { flexDirection: 'row', alignItems: 'center', gap: 5, height: 28, paddingHorizontal: 9, borderRadius: radius.full, backgroundColor: colors.glass, borderWidth: 1.5, borderColor: '#4A76BC' },
  workName: { maxWidth: 96 },
  workTime: { color: colors.gold, fontSize: 12, fontFamily: fonts.display, fontWeight: 'normal' },
  side: { position: 'absolute', left: space.sm, zIndex: 6, gap: space.sm },
  sideBtn: { width: 62, minHeight: 58, borderRadius: radius.lg, alignItems: 'center', justifyContent: 'center', paddingVertical: 4, backgroundColor: '#24528F', backgroundImage: gradient('#4C86DC', '#1C4180'), borderWidth: 1.5, borderBottomWidth: 4, borderColor: '#0E2450', boxShadow: shadows.float },
  corner: { position: 'absolute', top: -7, right: -6 },
  dock: { position: 'absolute', left: 0, right: 0, bottom: 0, zIndex: 6, flexDirection: 'row', alignItems: 'flex-end', gap: 7, paddingHorizontal: space.sm },
  dockBig: { flex: 1.45 },
  dockSmall: { flex: 1 },
  dockBtn: {
    height: 66, borderRadius: radius.lg, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 2,
    borderWidth: 1.5, borderBottomWidth: 5, boxShadow: '0 0 0 2px rgba(247,190,59,0.9), 0 4px 8px rgba(5,12,30,0.45)',
  },
  dockBtnBig: { height: 80, borderRadius: radius.xl },
  dockSub: { fontSize: 9.5, lineHeight: 11 },
  dockTop: { position: 'absolute', top: -13, backgroundColor: colors.navy, borderRadius: radius.full, borderWidth: 1.5, borderColor: colors.gold, paddingHorizontal: 7, paddingVertical: 1 },
  dockTime: { color: colors.gold, fontSize: 10.5, fontFamily: fonts.display, fontWeight: 'normal' },
});
