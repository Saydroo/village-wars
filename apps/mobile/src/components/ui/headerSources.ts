// Erzeugt von tools/build_ui_kopfbilder.py, nicht von Hand aendern.
import type { MapSeason } from '@village-wars/shared';

export type HeaderArt = 'shop' | 'labor' | 'clan' | 'held' | 'armee' | 'quests' | 'pass' | 'erfolge' | 'rangliste' | 'dungeon' | 'event';
export const HEADERS: Record<HeaderArt, Record<MapSeason, number>> = {
  shop: { spring: require('../../assets/ui/kopf/shop_spring.webp') as number, summer: require('../../assets/ui/kopf/shop_summer.webp') as number, autumn: require('../../assets/ui/kopf/shop_autumn.webp') as number, winter: require('../../assets/ui/kopf/shop_winter.webp') as number },
  labor: { spring: require('../../assets/ui/kopf/labor_spring.webp') as number, summer: require('../../assets/ui/kopf/labor_summer.webp') as number, autumn: require('../../assets/ui/kopf/labor_autumn.webp') as number, winter: require('../../assets/ui/kopf/labor_winter.webp') as number },
  clan: { spring: require('../../assets/ui/kopf/clan_spring.webp') as number, summer: require('../../assets/ui/kopf/clan_summer.webp') as number, autumn: require('../../assets/ui/kopf/clan_autumn.webp') as number, winter: require('../../assets/ui/kopf/clan_winter.webp') as number },
  held: { spring: require('../../assets/ui/kopf/held_spring.webp') as number, summer: require('../../assets/ui/kopf/held_summer.webp') as number, autumn: require('../../assets/ui/kopf/held_autumn.webp') as number, winter: require('../../assets/ui/kopf/held_winter.webp') as number },
  armee: { spring: require('../../assets/ui/kopf/armee_spring.webp') as number, summer: require('../../assets/ui/kopf/armee_summer.webp') as number, autumn: require('../../assets/ui/kopf/armee_autumn.webp') as number, winter: require('../../assets/ui/kopf/armee_winter.webp') as number },
  quests: { spring: require('../../assets/ui/kopf/quests_spring.webp') as number, summer: require('../../assets/ui/kopf/quests_summer.webp') as number, autumn: require('../../assets/ui/kopf/quests_autumn.webp') as number, winter: require('../../assets/ui/kopf/quests_winter.webp') as number },
  pass: { spring: require('../../assets/ui/kopf/pass_spring.webp') as number, summer: require('../../assets/ui/kopf/pass_summer.webp') as number, autumn: require('../../assets/ui/kopf/pass_autumn.webp') as number, winter: require('../../assets/ui/kopf/pass_winter.webp') as number },
  erfolge: { spring: require('../../assets/ui/kopf/erfolge_spring.webp') as number, summer: require('../../assets/ui/kopf/erfolge_summer.webp') as number, autumn: require('../../assets/ui/kopf/erfolge_autumn.webp') as number, winter: require('../../assets/ui/kopf/erfolge_winter.webp') as number },
  rangliste: { spring: require('../../assets/ui/kopf/rangliste_spring.webp') as number, summer: require('../../assets/ui/kopf/rangliste_summer.webp') as number, autumn: require('../../assets/ui/kopf/rangliste_autumn.webp') as number, winter: require('../../assets/ui/kopf/rangliste_winter.webp') as number },
  dungeon: { spring: require('../../assets/ui/kopf/dungeon_spring.webp') as number, summer: require('../../assets/ui/kopf/dungeon_summer.webp') as number, autumn: require('../../assets/ui/kopf/dungeon_autumn.webp') as number, winter: require('../../assets/ui/kopf/dungeon_winter.webp') as number },
  event: { spring: require('../../assets/ui/kopf/event_spring.webp') as number, summer: require('../../assets/ui/kopf/event_summer.webp') as number, autumn: require('../../assets/ui/kopf/event_autumn.webp') as number, winter: require('../../assets/ui/kopf/event_winter.webp') as number },
};

/** Schmuckteile: Bild und Seitenverhaeltnis (Breite / Hoehe). */
export const DECOR = {
  band_blau: { src: require('../../assets/ui/kopf/band_blau.webp') as number, ratio: 3.762 },
  band_rot: { src: require('../../assets/ui/kopf/band_rot.webp') as number, ratio: 3.762 },
  band_grau: { src: require('../../assets/ui/kopf/band_grau.webp') as number, ratio: 3.762 },
  ecke: { src: require('../../assets/ui/kopf/ecke.webp') as number, ratio: 1.015 },
  truhe_zu: { src: require('../../assets/ui/kopf/truhe_zu.webp') as number, ratio: 1.269 },
  truhe_auf: { src: require('../../assets/ui/kopf/truhe_auf.webp') as number, ratio: 0.827 },
  lorbeer: { src: require('../../assets/ui/kopf/lorbeer.webp') as number, ratio: 1.092 },
  podest: { src: require('../../assets/ui/kopf/podest.webp') as number, ratio: 2.431 },
  dungeontor: { src: require('../../assets/ui/kopf/dungeontor.webp') as number, ratio: 1.097 },
  jubel_ritter: { src: require('../../assets/ui/kopf/jubel_ritter.webp') as number, ratio: 0.742 },
  jubel_miliz: { src: require('../../assets/ui/kopf/jubel_miliz.webp') as number, ratio: 0.700 },
  jubel_schuetze: { src: require('../../assets/ui/kopf/jubel_schuetze.webp') as number, ratio: 0.561 },
  strahlen: { src: require('../../assets/ui/kopf/strahlen.webp') as number, ratio: 1.000 },
} as const;

export const PATTERN = require('../../assets/ui/kopf/muster.webp') as number;
export const TITLE_ART = require('../../assets/ui/kopf/titel.webp') as number;
