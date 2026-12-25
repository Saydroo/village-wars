/** Trupps mit der Dungeon-Grenze durchrechnen (nur Simulation, aendert nichts): npx tsx dungeon_trupp.ts [laeufe]
 *  Ausgabe je Schwierigkeit und Trupp: Siege ueber alle Wellen und den Boss in Prozent (Wellen im Schnitt).
 *  Andere Werte probieren: WERTE='{"boss":{"hp_multiplier":6},"schwer":{"hard":{"army_housing":25}}}' ueberschreibt config.dungeon, "schwer" je Schwierigkeit.
 *  RH='[[4,2],[6,4],[8,6],[10,8]]' = Rathaus und Truppenstufe je Schwierigkeit. */
import fs from 'node:fs'; import * as D from 'C:/Users/Ufuk/Claude Code/Village-Wars/packages/shared/src/index';
const c = JSON.parse(fs.readFileSync('C:/Users/Ufuk/Claude Code/Village-Wars/server/config/game-config.json', 'utf8')), n = Number(process.argv[2] ?? 100);
const { schwer = {}, ...rest } = JSON.parse(process.env.WERTE ?? '{}');
for (const [k, v] of Object.entries(rest)) c.dungeon[k] = v && typeof v === 'object' && !Array.isArray(v) ? { ...c.dungeon[k], ...v } : v;
for (const d of c.dungeon.difficulties) Object.assign(d, schwer[d.id] ?? {});
// Anteile am Platz je Trupp
const TRUPPS: Record<string, Record<string, number>> = {
  Miliz: { militia: 1 }, Bogen: { archer: 1 }, Speer: { spearman: 1 }, 'Speer+Bogen': { spearman: 0.5, archer: 0.5 }, 'Schild+Bogen': { shieldbearer: 0.5, archer: 0.5 }, 'Schild+Armbrust': { shieldbearer: 0.5, crossbowman: 0.5 },
  'Axt+Bogen': { axeman: 0.5, archer: 0.5 }, Ritter: { knight: 1 }, 'Ritter+Bogen': { knight: 0.5, archer: 0.5 }, 'Ritter+Speer+Bogen': { knight: 0.34, spearman: 0.33, archer: 0.33 }, 'Lanze+Bogen': { lancer: 0.5, archer: 0.5 },
  'Katapult+Schild+Bogen': { catapult: 0.3, shieldbearer: 0.35, archer: 0.35 }, 'Ritter+Bogen+Heilerin': { healer: 0.2, knight: 0.4, archer: 0.4 }, 'Speer+Bogen+Heilerin': { healer: 0.2, spearman: 0.4, archer: 0.4 },
  'Ritter+Bogen+Magier': { mage: 0.3, knight: 0.35, archer: 0.35 }, 'Speer+Bogen+Magier': { mage: 0.2, spearman: 0.4, archer: 0.4 }, 'Engel+Ritter+Bogen': { archangel: 0.3, knight: 0.35, archer: 0.35 },
  'Katapult+Schild': { catapult: 0.5, shieldbearer: 0.5 }, 'Katapult+Ritter': { catapult: 0.5, knight: 0.5 }, 'Magier+Schild': { mage: 0.5, shieldbearer: 0.5 }, 'Speer+Heilerin': { spearman: 0.7, healer: 0.3 },
};
const ab = Object.fromEntries((D.unitsForFaction(c, 'humans') as any[]).map((u) => [u.id ?? u.unit_type, u.unlock_town_hall_level]));
const stufen: [number, number][] = JSON.parse(process.env.RH ?? '[[3,1],[6,4],[8,6],[10,8]]');
c.dungeon.difficulties.forEach((d: any, i: number) => {
  const [rh, stufe] = stufen[i]!, platz = Math.min(d.army_housing ?? Infinity, D.armyCapacity(c, rh)), aus: [string, number, number][] = [];
  for (const [name, teil] of Object.entries(TRUPPS)) {
    if (Object.keys(teil).some((u) => ab[u] > rh)) continue;
    const trupp: Record<string, number> = {}; let frei = platz;
    for (const [u, t] of Object.entries(teil)) { trupp[u] = Math.max(1, Math.floor((platz * t) / D.unitHousing(c, u))); frei -= trupp[u]! * D.unitHousing(c, u); }
    for (const u of Object.keys(teil).reverse()) while (frei >= D.unitHousing(c, u)) { trupp[u]!++; frei -= D.unitHousing(c, u); }
    const playerUnitLevels = Object.fromEntries(Object.keys(trupp).map((u) => [u, stufe])); let siege = 0, wellen = 0;
    const kampf = (playerArmy: Record<string, number>, enemyGroups: D.DungeonEnemyGroup[]) => D.simulateDungeonWave(c, { playerArmy, playerFaction: 'humans', playerUnitLevels, enemyGroups, enemyFaction: 'humans' });
    for (let s = 1; s <= n; s++) {
      let a = { ...trupp }, k = 0;
      for (; k < c.dungeon.structure.waves; k++) { const r = kampf(a, D.generateDungeonWave(c, s * 7919, k + 1, d)); if (!r.cleared) break; a = r.survivors; }
      wellen += k; if (k === c.dungeon.structure.waves && kampf(a, D.generateDungeonBoss(c, d)).cleared) siege++;
    }
    aus.push([name, Math.round((100 * siege) / n), wellen / n]);
  }
  aus.sort((a, b) => b[1] - a[1]);
  console.log(`${d.display_name}, ${platz} Plaetze, Rathaus ${rh}, Schnitt ${Math.round(aus.reduce((s, x) => s + x[1], 0) / aus.length)} %: ${aus.map(([t, p, w]) => `${t} ${p} (${w.toFixed(1)})`).join(' | ')}`);
});
