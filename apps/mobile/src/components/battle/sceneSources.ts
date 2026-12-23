// Erzeugt von tools/build_ui_szenen.py, nicht von Hand aendern.
import type { MapSeason } from '@village-wars/shared';

export interface ScenePart { src: number; w: number; h: number }
export const SCENE = {
  ballon_hinten: { src: require('../../assets/ui/szene/ballon_hinten.webp') as number, w: 713, h: 1149 },
  spaeher: { src: require('../../assets/ui/szene/spaeher.webp') as number, w: 713, h: 1149 },
  ballon_vorn: { src: require('../../assets/ui/szene/ballon_vorn.webp') as number, w: 713, h: 1149 },
  banner_blau: { src: require('../../assets/ui/szene/banner_blau.webp') as number, w: 560, h: 579 },
  banner_rot: { src: require('../../assets/ui/szene/banner_rot.webp') as number, w: 560, h: 579 },
  schwerter: { src: require('../../assets/ui/szene/schwerter.webp') as number, w: 620, h: 575 },
  fernrohr: { src: require('../../assets/ui/szene/fernrohr.webp') as number, w: 760, h: 754 },
  flamme: { src: require('../../assets/ui/szene/flamme.webp') as number, w: 220, h: 351 },
  wolke_a: { src: require('../../assets/ui/szene/wolke_a.webp') as number, w: 1100, h: 447 },
  wolke_b: { src: require('../../assets/ui/szene/wolke_b.webp') as number, w: 1100, h: 429 },
  wolke_c: { src: require('../../assets/ui/szene/wolke_c.webp') as number, w: 1100, h: 413 },
} as const satisfies Record<string, ScenePart>;

/** Platz fuer ein Gebaeude: Kennung, Mitte unten (Anteil der Inselbreite und -hoehe), Breite (Anteil der Inselbreite). */
export type IslandSlot = readonly [string, number, number, number];
export interface Island { src: number; ratio: number; slots: readonly IslandSlot[] }
export const ISLANDS: Record<MapSeason, readonly Island[]> = {
  spring: [
    { src: require('../../assets/ui/szene/insel_a_spring.webp') as number, ratio: 1.6537, slots: [['town_hall', 0.4977, 0.5793, 0.4308], ['a', 0.2867, 0.6423, 0.2706], ['b', 0.6891, 0.6358, 0.2706], ['c', 0.4898, 0.6943, 0.1933]] },
    { src: require('../../assets/ui/szene/insel_b_spring.webp') as number, ratio: 1.3928, slots: [['town_hall', 0.5474, 0.5972, 0.4588], ['a', 0.3228, 0.6537, 0.2882], ['b', 0.7512, 0.6479, 0.2882], ['c', 0.5391, 0.7003, 0.2059]] },
    { src: require('../../assets/ui/szene/insel_c_spring.webp') as number, ratio: 1.6755, slots: [['town_hall', 0.4803, 0.6152, 0.4171], ['a', 0.2761, 0.677, 0.262], ['b', 0.6657, 0.6706, 0.262], ['c', 0.4728, 0.728, 0.1872]] },
  ],
  summer: [
    { src: require('../../assets/ui/szene/insel_a_summer.webp') as number, ratio: 1.6537, slots: [['town_hall', 0.4977, 0.5793, 0.4308], ['a', 0.2867, 0.6423, 0.2706], ['b', 0.6891, 0.6358, 0.2706], ['c', 0.4898, 0.6943, 0.1933]] },
    { src: require('../../assets/ui/szene/insel_b_summer.webp') as number, ratio: 1.3928, slots: [['town_hall', 0.5474, 0.5972, 0.4588], ['a', 0.3228, 0.6537, 0.2882], ['b', 0.7512, 0.6479, 0.2882], ['c', 0.5391, 0.7003, 0.2059]] },
    { src: require('../../assets/ui/szene/insel_c_summer.webp') as number, ratio: 1.6755, slots: [['town_hall', 0.4803, 0.6152, 0.4171], ['a', 0.2761, 0.677, 0.262], ['b', 0.6657, 0.6706, 0.262], ['c', 0.4728, 0.728, 0.1872]] },
  ],
  autumn: [
    { src: require('../../assets/ui/szene/insel_a_autumn.webp') as number, ratio: 1.6537, slots: [['town_hall', 0.4977, 0.5793, 0.4308], ['a', 0.2867, 0.6423, 0.2706], ['b', 0.6891, 0.6358, 0.2706], ['c', 0.4898, 0.6943, 0.1933]] },
    { src: require('../../assets/ui/szene/insel_b_autumn.webp') as number, ratio: 1.3928, slots: [['town_hall', 0.5474, 0.5972, 0.4588], ['a', 0.3228, 0.6537, 0.2882], ['b', 0.7512, 0.6479, 0.2882], ['c', 0.5391, 0.7003, 0.2059]] },
    { src: require('../../assets/ui/szene/insel_c_autumn.webp') as number, ratio: 1.6755, slots: [['town_hall', 0.4803, 0.6152, 0.4171], ['a', 0.2761, 0.677, 0.262], ['b', 0.6657, 0.6706, 0.262], ['c', 0.4728, 0.728, 0.1872]] },
  ],
  winter: [
    { src: require('../../assets/ui/szene/insel_a_winter.webp') as number, ratio: 1.6537, slots: [['town_hall', 0.4977, 0.5793, 0.4308], ['a', 0.2867, 0.6423, 0.2706], ['b', 0.6891, 0.6358, 0.2706], ['c', 0.4898, 0.6943, 0.1933]] },
    { src: require('../../assets/ui/szene/insel_b_winter.webp') as number, ratio: 1.3928, slots: [['town_hall', 0.5474, 0.5972, 0.4588], ['a', 0.3228, 0.6537, 0.2882], ['b', 0.7512, 0.6479, 0.2882], ['c', 0.5391, 0.7003, 0.2059]] },
    { src: require('../../assets/ui/szene/insel_c_winter.webp') as number, ratio: 1.6755, slots: [['town_hall', 0.4803, 0.6152, 0.4171], ['a', 0.2761, 0.677, 0.262], ['b', 0.6657, 0.6706, 0.262], ['c', 0.4728, 0.728, 0.1872]] },
  ],
};

/** Kampfplatz im Dungeon in Weltpixeln: Groesse, Bodenmitte (Abstand von oben), Flammen ab Bodenmitte (die letzten zwei am Tor). */
export const ARENA = { src: require('../../assets/ui/szene/arena.webp') as number, w: 660, h: 1240, floor: 710, fires: [[-50, -230], [254, -128], [-288, -49], [-6, 92], [139, -236], [277, -168]] } as const;

/** Rathaus je Stufe, Bildkante = Kante der Zeichnung. */
export const TOWN_HALLS: readonly ScenePart[] = [
  { src: require('../../assets/ui/szene/rathaus_1.webp') as number, w: 400, h: 397 },
  { src: require('../../assets/ui/szene/rathaus_2.webp') as number, w: 400, h: 437 },
  { src: require('../../assets/ui/szene/rathaus_3.webp') as number, w: 400, h: 453 },
  { src: require('../../assets/ui/szene/rathaus_4.webp') as number, w: 397, h: 460 },
  { src: require('../../assets/ui/szene/rathaus_5.webp') as number, w: 389, h: 460 },
  { src: require('../../assets/ui/szene/rathaus_6.webp') as number, w: 354, h: 459 },
  { src: require('../../assets/ui/szene/rathaus_7.webp') as number, w: 312, h: 460 },
  { src: require('../../assets/ui/szene/rathaus_8.webp') as number, w: 335, h: 460 },
  { src: require('../../assets/ui/szene/rathaus_9.webp') as number, w: 312, h: 461 },
  { src: require('../../assets/ui/szene/rathaus_10.webp') as number, w: 316, h: 459 },
];

/** Breite der Zeichnung im quadratischen Gebaeudebild (Anteil der Kante), unten mittig. */
export const PICTURE_WIDTH: Readonly<Record<string, number>> = {
  barracks_1: 0.933, barracks_2: 0.923, barracks_3: 1.0, barracks_4: 0.952, barracks_5: 0.971, barracks_6: 0.938, barracks_7: 0.74, barracks_8: 0.861, barracks_9: 0.837, barracks_10: 0.865,
  cannon_1: 0.904, cannon_2: 0.957, cannon_3: 0.769, cannon_4: 0.827, cannon_5: 0.865, cannon_6: 0.784, cannon_7: 0.644, cannon_8: 0.76, cannon_9: 0.918, cannon_10: 1.0,
  clan_castle_1: 0.707, clan_castle_2: 0.76, clan_castle_3: 0.726, clan_castle_4: 0.663, clan_castle_5: 0.692, clan_castle_6: 0.625, clan_castle_7: 0.558, clan_castle_8: 0.587, clan_castle_9: 0.538, clan_castle_10: 0.663,
  gold_mine_1: 1.0, gold_mine_2: 1.0, gold_mine_3: 1.0, gold_mine_4: 0.865, gold_mine_5: 0.913, gold_mine_6: 0.788, gold_mine_7: 0.75, gold_mine_8: 0.817, gold_mine_9: 0.865, gold_mine_10: 0.841,
  hero_hall_1: 1.0, hero_hall_2: 1.0, hero_hall_3: 1.0, hero_hall_4: 1.0, hero_hall_5: 1.0, hero_hall_6: 0.942, hero_hall_7: 0.726, hero_hall_8: 0.808, hero_hall_9: 0.942, hero_hall_10: 0.812,
  lumber_camp_1: 1.0, lumber_camp_2: 1.0, lumber_camp_3: 1.0, lumber_camp_4: 1.0, lumber_camp_5: 1.0, lumber_camp_6: 0.764, lumber_camp_7: 0.817, lumber_camp_8: 0.87, lumber_camp_9: 0.938, lumber_camp_10: 0.846,
  quarry_1: 1.0, quarry_2: 0.995, quarry_3: 0.942, quarry_4: 0.942, quarry_5: 0.88, quarry_6: 0.788, quarry_7: 0.846, quarry_8: 0.798, quarry_9: 0.837, quarry_10: 0.837,
  research_lab_1: 0.904, research_lab_2: 0.764, research_lab_3: 0.803, research_lab_4: 0.764, research_lab_5: 0.76, research_lab_6: 0.678, research_lab_7: 0.673, research_lab_8: 0.712, research_lab_9: 0.721, research_lab_10: 0.721,
  storage_gold_1: 1.0, storage_gold_2: 1.0, storage_gold_3: 1.0, storage_gold_4: 1.0, storage_gold_5: 1.0, storage_gold_6: 0.962, storage_gold_7: 0.942, storage_gold_8: 0.889, storage_gold_9: 0.865, storage_gold_10: 0.904,
  storage_stone_1: 1.0, storage_stone_2: 1.0, storage_stone_3: 1.0, storage_stone_4: 1.0, storage_stone_5: 1.0, storage_stone_6: 0.904, storage_stone_7: 0.875, storage_stone_8: 0.976, storage_stone_9: 1.0, storage_stone_10: 0.952,
  storage_wood_1: 1.0, storage_wood_2: 1.0, storage_wood_3: 1.0, storage_wood_4: 1.0, storage_wood_5: 1.0, storage_wood_6: 0.817, storage_wood_7: 0.837, storage_wood_8: 0.856, storage_wood_9: 0.875, storage_wood_10: 0.942,
  trade_post_1: 1.0, trade_post_2: 0.923, trade_post_3: 0.952, trade_post_4: 0.918, trade_post_5: 0.875, trade_post_6: 0.76, trade_post_7: 0.779, trade_post_8: 0.75, trade_post_9: 0.788, trade_post_10: 0.721,
  watchtower_1: 0.596, watchtower_2: 0.587, watchtower_3: 0.572, watchtower_4: 0.587, watchtower_5: 0.567, watchtower_6: 0.562, watchtower_7: 0.5, watchtower_8: 0.519, watchtower_9: 0.529, watchtower_10: 0.596,
};
