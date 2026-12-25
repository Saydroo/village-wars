/** Dungeon mit dem echten Spielcode durchrechnen (nur Simulation, aendert nichts): npx tsx dungeon_werte.ts [laeufe]
 *  Andere Werte probieren: WERTE='{"splash_share_percent":20}' ueberschreibt Felder von config.dungeon, OHNE=1 schaltet Vor- und Nachteile ab,
 *  EINHEIT='{"lancer":{"speed":"slow"}}' ueberschreibt Felder einer Einheit,
 *  STAERKEN='{"crossbowman":{"damage_vs_percent":{"unit":50}}}' probiert andere Vor- und Nachteile,
 *  STUFE=Albtraum rechnet nur diese Schwierigkeit,
 *  ARMEEN='[["Name",<Truppenstufe>,{"knight":7,"archer":12}]]' rechnet eigene Armeen. */
import fs from 'node:fs'; import * as D from 'C:/Users/Ufuk/Claude Code/Village-Wars/packages/shared/src/index';
const c = JSON.parse(fs.readFileSync('C:/Users/Ufuk/Claude Code/Village-Wars/server/config/game-config.json', 'utf8')); const n = Number(process.argv[2] ?? 100);
Object.assign(c.dungeon, JSON.parse(process.env.WERTE ?? '{}')); if (process.env.OHNE) c.unit_matchups.units = {}; Object.assign(c.unit_matchups.units, JSON.parse(process.env.STAERKEN ?? '{}'));
const andere = JSON.parse(process.env.EINHEIT ?? '{}');
const patch = (o: any): void => { if (Array.isArray(o)) o.forEach(patch); else if (o && typeof o === 'object') { if (o.id in andere && 'housing_space' in o) Object.assign(o, andere[o.id]); Object.values(o).forEach(patch); } }; patch(c);
const armeen: [string, number, Record<string, number>][] = process.env.ARMEEN ? JSON.parse(process.env.ARMEEN) : [
  ['Rathaus 2', 1, { militia: 9, spearman: 10, archer: 6 }], ['Rathaus 4', 2, { knight: 4, spearman: 12, archer: 11 }], ['Rathaus 6', 4, { knight: 7, spearman: 12, archer: 12 }],
  ['Rathaus 8', 6, { knight: 9, spearman: 14, archer: 14 }], ['Rathaus 10', 8, { knight: 12, spearman: 14, archer: 15 }],
  ['RH 6 o.Speer', 4, { militia: 12, knight: 7, archer: 12 }], ['RH10 o.Speer', 8, { militia: 14, knight: 12, archer: 15 }],
];
const z = c.dungeon.structure.waves; console.log(`je ${n} Laeufe: Wellen im Schnitt von ${z} | alle Wellen % | mit Boss % | Ueberlebende nach Sieg %`);
for (const d of c.dungeon.difficulties.filter((x: any) => !process.env.STUFE || x.display_name === process.env.STUFE)) for (const [name, level, armee] of armeen) {
  const playerUnitLevels = Object.fromEntries(Object.keys(armee).map((u) => [u, level])); let w = 0, alle = 0, boss = 0, rest = 0; const start = Object.values(armee).reduce((a, b) => a + b, 0);
  const welle = (a: Record<string, number>, enemyGroups: D.DungeonEnemyGroup[]) => D.simulateDungeonWave(c, { playerArmy: a, playerFaction: 'humans', playerUnitLevels, enemyGroups, enemyFaction: 'humans' });
  for (let s = 1; s <= n; s++) {
    let a = { ...armee }, k = 0;
    for (; k < z; k++) { const r = welle(a, D.generateDungeonWave(c, s * 7919, k + 1, d)); if (!r.cleared) break; a = r.survivors; }
    w += k; if (k < z) continue; alle++;
    const r = welle(a, D.generateDungeonBoss(c, d)); if (r.cleared) { boss++; rest += Object.values(r.survivors).reduce((x, y) => x + y, 0) / start; }
  }
  console.log(d.display_name.padEnd(9), name.padEnd(12), (w / n).toFixed(1), '|', Math.round(100 * alle / n), '|', Math.round(100 * boss / n), '|', boss ? Math.round(100 * rest / boss) : '-');
}
