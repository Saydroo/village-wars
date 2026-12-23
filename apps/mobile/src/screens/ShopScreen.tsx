import React, { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import type { IapPackage, ShopSkin } from '@village-wars/shared';
import { AmountRow, Chip, Tabs } from '../components/ui/Bits';
import { GameButton } from '../components/ui/GameButton';
import { BuildingPicture, Icon, UnitPicture } from '../components/ui/Icon';
import { Card, Empty, ErrorBar, Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { Txt } from '../components/ui/Txt';
import { fmt } from '../components/ui/format';
import { useAppStore } from '../store';
import { colors, radius, space } from '../theme';

type Tab = 'skins' | 'bars';

const TARGET_LABEL: Record<string, string> = { unit: 'Einheit', building: 'Gebäude', village_theme: 'Dorf-Farben' };

/**
 * Shop (Phase 5): Farbdesigns (rein kosmetisch, gegen Goldbarren) und Goldbarren-Pakete.
 * Goldbarren sind die einzige käufliche Währung, kein Pay-to-Win.
 */
export function ShopScreen(): React.ReactElement {
  const { player, shopSkins, barPackages, p5Loading, p5Error, loadShop, buySkinAction, applySkinAction, buyBarsAction } = useAppStore();
  const [tab, setTab] = useState<Tab>('skins');

  useEffect(() => {
    void loadShop();
  }, [loadShop]);

  const bars = player?.gold_bars ?? 0;
  const waiting = p5Loading && shopSkins.length === 0 && barPackages.length === 0;
  return (
    <ScreenFrame
      title="Shop"
      icon="shop" art="shop"
      right={<AmountRow amounts={{ gold_bars: bars }} tone="white" size="md" free="0" />}
      top={
        <View style={styles.top}>
          <Tabs tabs={[{ id: 'skins', title: 'Farbdesigns', icon: 'stern' }, { id: 'bars', title: 'Goldbarren', icon: 'barren' }]} active={tab} onChange={setTab} />
          <ErrorBar message={p5Error} onClose={() => useAppStore.setState({ p5Error: null })} />
        </View>
      }
    >
      {waiting ? <Loading /> : tab === 'skins' ? (
        <>
          {shopSkins.length === 0 ? <Empty icon="shop" dark>Gerade gibt es keine Farbdesigns.</Empty> : null}
          <View style={styles.grid}>
            {shopSkins.map((s) => (
              <SkinTile key={s.id} skin={s} bars={bars} onBuy={() => void buySkinAction(s.id)} onApply={() => void applySkinAction(s.id, !s.applied)} />
            ))}
          </View>
          <Txt v="small" tone="blueSoft" center>Farbdesigns ändern nur das Aussehen, keine Kampf- oder Rohstoffwerte.</Txt>
        </>
      ) : (
        <>
          {barPackages.length === 0 ? <Empty icon="barren" dark>Gerade gibt es keine Pakete.</Empty> : null}
          <View style={styles.grid}>
            {barPackages.map((p, i) => <BarTile key={p.product_id} pkg={p} step={i} loading={p5Loading} onBuy={() => void buyBarsAction(p.product_id)} />)}
          </View>
          <Txt v="small" tone="blueSoft" center>
            Testbetrieb: Käufe laufen hier nur zur Probe und kosten nichts. In der fertigen App bezahlst du über den Apple- oder Google-Store.
          </Txt>
        </>
      )}
    </ScreenFrame>
  );
}

function SkinTile({ skin, bars, onBuy, onApply }: { skin: ShopSkin; bars: number; onBuy: () => void; onApply: () => void }): React.ReactElement {
  const color = (skin.preview_data?.primary as string) ?? (skin.preview_data?.ground as string) ?? colors.royal;
  const accent = (skin.preview_data?.accent as string) ?? colors.gold;
  return (
    <Card tone={skin.applied ? 'gold' : 'plain'} style={styles.tile}>
      <View style={[styles.preview, { backgroundColor: color, borderColor: accent }]}>
        {skin.target_type === 'building' ? <BuildingPicture type={skin.target_id} level={5} size={86} />
          : skin.target_type === 'unit' ? <UnitPicture type={skin.target_id} size={86} />
          : <Icon name="karte" size={70} />}
        {skin.rarity === 'rare' ? <Chip tone="purple" icon="stern" style={styles.rare}>Selten</Chip> : null}
      </View>
      <Txt v="heading" center numberOfLines={1} adjustsFontSizeToFit>{skin.name}</Txt>
      <Txt v="small" tone="soft" center>{TARGET_LABEL[skin.target_type] ?? skin.target_type}</Txt>
      {skin.owned ? (
        <GameButton title={skin.applied ? 'Aktiv' : 'Anwenden'} icon={skin.applied ? 'haken' : undefined} tone={skin.applied ? 'paper' : 'green'} size="sm" onPress={onApply} />
      ) : (
        <GameButton tone="gold" size="sm" disabled={bars < skin.price_bars} label={`${skin.name} für ${skin.price_bars} Goldbarren kaufen`} onPress={onBuy}>
          <AmountRow amounts={{ gold_bars: skin.price_bars }} tone="white" size="md" free="Gratis" />
        </GameButton>
      )}
    </Card>
  );
}

function BarTile({ pkg, step, loading, onBuy }: { pkg: IapPackage; step: number; loading: boolean; onBuy: () => void }): React.ReactElement {
  return (
    <Card style={styles.tile}>
      <View style={[styles.preview, styles.previewBars]}><Icon name="barren" size={Math.min(88, 52 + step * 9)} /></View>
      <Txt v="title" center>{fmt(pkg.bars)}</Txt>
      <Txt v="small" tone="soft" center>{pkg.display_name}</Txt>
      <GameButton title={`${pkg.price_eur.toFixed(2).replace('.', ',')} €`} size="sm" disabled={loading} label={`${pkg.bars} Goldbarren kaufen`} onPress={onBuy} />
    </Card>
  );
}

const styles = StyleSheet.create({
  top: { gap: space.sm },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.md },
  tile: { width: '48.4%', padding: space.sm, gap: 4 },
  preview: { height: 100, borderRadius: radius.md, borderWidth: 3, alignItems: 'center', justifyContent: 'center' },
  previewBars: { backgroundColor: '#CFE0FA', borderColor: '#8DB4EC' },
  rare: { position: 'absolute', top: 4, left: 4 },
});
