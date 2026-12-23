import React, { useMemo, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import type { Building, FactionId, GameConfig, InventoryItem, Player, UpgradeCost } from '@village-wars/shared';
import { getPlacementCost } from '@village-wars/shared';
import { colors, gradient, radius, space } from '../../theme';
import { AmountRow, Chip, Tabs } from '../ui/Bits';
import { BuildingPicture, type IconName } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';
import { Empty, Sheet } from '../ui/Panel';
import { Txt } from '../ui/Txt';
import { formatMinutes } from '../ui/format';
import { buildingName } from './buildingNames';

type Group = 'economy' | 'defense' | 'army' | 'inventory';

const GROUP_OF: Record<string, Group> = {
  lumber_camp: 'economy', quarry: 'economy', gold_mine: 'economy', storage_wood: 'economy', storage_stone: 'economy', storage_gold: 'economy',
  wall: 'defense', watchtower: 'defense', cannon: 'defense',
  barracks: 'army', research_lab: 'army', hero_hall: 'army', clan_castle: 'army',
};

interface Placeable {
  id: string;
  name: string;
  unlock: number;
  cost: UpgradeCost | null;
  group: Group;
}

/** Platzierbare Gebaeude (gemeinsam + fraktionsexklusiv), nach Freischaltung sortiert. */
function placeables(config: GameConfig, faction: FactionId): Placeable[] {
  const out: Placeable[] = [];
  for (const [id, def] of Object.entries(config.buildings_common)) {
    // Das Rathaus steht schon.
    if (id === 'description' || typeof def !== 'object' || id === 'town_hall') continue;
    const d = def as { display_name?: string; unlock_town_hall_level?: number };
    out.push({ id, name: d.display_name ?? id, unlock: d.unlock_town_hall_level ?? 1, cost: getPlacementCost(config, id, faction), group: GROUP_OF[id] ?? 'economy' });
  }
  for (const b of config.factions_exclusive_content[faction]?.exclusive_buildings ?? []) {
    out.push({ id: b.id, name: b.display_name, unlock: b.unlock_town_hall_level, cost: getPlacementCost(config, b.id, faction), group: GROUP_OF[b.id] ?? 'economy' });
  }
  return out.sort((a, b) => a.unlock - b.unlock);
}

const EMPTY_COST = {};

/** Baukatalog mit Bildern, Kosten und Bauzeit; dazu die eingelagerten Gebaeude. */
export function BuildSheet({ config, player, buildings, inventory, start, onSelect, onSelectInventory, onClose }: {
  config: GameConfig;
  player: Player;
  buildings: Building[];
  inventory: InventoryItem[];
  /** Reiter beim Oeffnen. */
  start?: Group;
  onSelect: (type: string) => void;
  onSelectInventory: (item: InventoryItem) => void;
  onClose: () => void;
}): React.ReactElement {
  const [group, setGroup] = useState<Group>(start ?? 'economy');
  const items = useMemo(() => placeables(config, player.faction), [config, player.faction]);
  const built = (type: string) => buildings.filter((b) => b.building_type === type).length;
  const tabs: { id: Group; title: string; icon: IconName; badge?: number }[] = [
    { id: 'economy', title: 'Vorräte', icon: 'holz' },
    { id: 'defense', title: 'Schutz', icon: 'mauer' },
    { id: 'army', title: 'Armee', icon: 'angriff' },
    { id: 'inventory', title: 'Inventar', icon: 'inventar', badge: inventory.length },
  ];
  return (
    <Sheet title="Bauen" icon="bauen" onClose={onClose} maxHeight={0.7}>
      <Tabs tabs={tabs} active={group} onChange={setGroup} style={styles.tabs} />
      <ScrollView contentContainerStyle={styles.grid} showsVerticalScrollIndicator={false}>
        {group === 'inventory' ? (
          inventory.length === 0 ? (
            <Empty icon="inventar">Hier liegen Gebäude, die du mit „Einlagern“ vom Feld nimmst.</Empty>
          ) : (
            inventory.map((it) => (
              <Tile key={it.id} name={buildingName(config, it.building_type, player.faction)} type={it.building_type} level={it.level} onPress={() => onSelectInventory(it)}>
                <Chip icon="hoch">Stufe {it.level}</Chip>
              </Tile>
            ))
          )
        ) : (
          items.filter((i) => i.group === group).map((it) => {
            const locked = player.village_level < it.unlock;
            const n = built(it.id);
            return (
              <Tile key={it.id} name={it.name} type={it.id} level={1} locked={locked} count={n} onPress={() => onSelect(it.id)}>
                {locked ? (
                  <Chip icon="schloss">Rathaus {it.unlock}</Chip>
                ) : (
                  <>
                    <AmountRow amounts={it.cost ?? EMPTY_COST} have={player} free="Gratis" style={styles.cost} />
                    <Txt v="tiny" tone="soft">{it.cost?.build_time_minutes ? formatMinutes(it.cost.build_time_minutes) : 'sofort fertig'}</Txt>
                  </>
                )}
              </Tile>
            );
          })
        )}
      </ScrollView>
    </Sheet>
  );
}

function Tile({ name, type, level, locked, count, onPress, children }: {
  name: string; type: string; level: number; locked?: boolean; count?: number; onPress: () => void; children: React.ReactNode;
}): React.ReactElement {
  return (
    <JuicyButton
      disabled={locked}
      onPress={onPress}
      wrapStyle={styles.tileWrap}
      style={[styles.tile, locked && styles.tileLocked]}
      accessibilityRole="button"
      accessibilityLabel={name}
      accessibilityState={{ disabled: !!locked }}
    >
      <View style={[styles.picture, locked && styles.pictureLocked]}><BuildingPicture type={type} level={level} size={88} dim={locked} /></View>
      {count ? <Txt v="tiny" tone="white" style={styles.count}>×{count}</Txt> : null}
      <Txt v="label" center numberOfLines={1} adjustsFontSizeToFit>{name}</Txt>
      <View style={styles.info}>{children}</View>
    </JuicyButton>
  );
}

const styles = StyleSheet.create({
  tabs: { margin: space.md, marginBottom: 0 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm, padding: space.md },
  tileWrap: { width: '31.7%' },
  tile: { alignItems: 'center', borderRadius: radius.lg, borderWidth: 2, borderBottomWidth: 5, borderColor: '#CDAE6E', backgroundColor: colors.card, backgroundImage: gradient('#FFFDF5', '#F6E6C0'), paddingHorizontal: 5, paddingTop: 5, paddingBottom: space.sm, minHeight: 168 },
  tileLocked: { backgroundColor: colors.cardDim, backgroundImage: gradient('#EFE2C4', '#DFCDA4') },
  picture: { alignSelf: 'stretch', height: 92, alignItems: 'center', justifyContent: 'center', marginBottom: 4, borderRadius: radius.md, backgroundColor: '#A9CBF4', backgroundImage: gradient('#D5E7FC', '#8DB8EE') },
  pictureLocked: { backgroundColor: '#C9BFA4', backgroundImage: gradient('#DDD3B8', '#BDB08E') },
  count: { position: 'absolute', top: 6, right: 6, backgroundColor: colors.royal, borderRadius: radius.sm, paddingHorizontal: 6, paddingVertical: 1, overflow: 'hidden' },
  info: { alignItems: 'center', gap: 1, marginTop: 3 },
  cost: { justifyContent: 'center', columnGap: 6 },
});
