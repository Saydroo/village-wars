/** Werte-Vorschlag Schildtraegerin durchrechnen (nur Simulation): npx tsx schild_werte.ts <stufe...>
 *  AXT='{"damage_vs_percent":{..}}' setzt probeweise Werte fuer den Axtkaempfer (nichts wird gespeichert), NUR=axeman,militia beschraenkt die Armeen.
 *  Reine Armeen und eine gemischte gegen das Dorf von botfull auf Stufe L, Truppen auf Dorfstufe; Prozent Zerstoerung ohne -> mit config.unit_matchups. */
import fs from 'node:fs'; import * as C from 'C:/Users/Ufuk/Claude Code/Village-Wars/packages/shared/src/index';
const mit = JSON.parse(fs.readFileSync('C:/Users/Ufuk/Claude Code/Village-Wars/server/config/game-config.json', 'utf8')); if (process.env.AXT) mit.unit_matchups.units.axeman = JSON.parse(process.env.AXT); const nur = process.env.NUR?.split(',');
const ohne = { ...mit, unit_matchups: { units: {} } };
const base = fs.readFileSync('C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/botfull_dorf.txt', 'utf8').trim().split('\n').map((l) => l.trim().split('|')).map((r) => ({ id: r[4]!, building_type: r[0]!, grid_x: +r[2]!, grid_y: +r[3]! }));
const ab = (t: string) => mit.buildings_common[t]?.unlock_town_hall_level ?? 1; const H: Record<string, number> = { militia: 1, archer: 1, spearman: 1, knight: 3, catapult: 6, axeman: 2, shieldbearer: 2 };
const orte = [[[22, 41], [23, 41], [21, 41]], [[22, 42], [2, 22], [42, 22], [22, 2]]];
function kampf(cfg: any, L: number, army: Record<string, number>, sp: number[][]) {
  const s = C.initBattleState(cfg, { battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: 'humans', isBot: true, defenderBuildings: base.filter((b) => ab(b.building_type) <= L).map((b) => ({ ...b, level: L })), army, attackerUnitLevels: Object.fromEntries(Object.keys(H).map((u) => [u, L])) } as any);
  let n = 0; for (const [t, c] of Object.entries(army)) for (let i = 0; i < c; i++) { const p = sp[n++ % sp.length]!; C.deployUnit(cfg, s, { unit_type: t, x: p[0]!, y: p[1]! }); }
  for (let i = 0; i < 1600 && !s.finished; i++) C.stepBattle(cfg, s, 0.2); return s.destruction_pct;
}
const V: Record<string, any> = {
  jetzt: null,
  A: { damage_from_percent: { watchtower: -50, cannon: -50 } },
  B: { damage_vs_percent: { wall: -50, resource: -50 }, damage_from_percent: { watchtower: -50, cannon: -50 } },
  C: { damage_vs_percent: { wall: -50 }, damage_from_percent: { watchtower: -25, cannon: -50 } },
};
for (const L of process.argv.slice(2).map(Number)) {
  const X = mit.town_hall_levels.upgrade_requirements[L - 1].army_housing; const f = Math.floor;
  const t = f(X * 0.35);                                         // 35 % der Plaetze fuer die Frontlinie
  const armeen: [string, Record<string, number>][] = [['nur Schild', { shieldbearer: f(X / 2) }], ['nur Bogen', { archer: X }],
    ['Ritter+Bogen', { knight: f(t / 3), archer: X - 3 * f(t / 3) }], ['Schild+Bogen', { shieldbearer: f(t / 2), archer: X - 2 * f(t / 2) }],
    ['Miliz+Bogen', { militia: t, archer: X - t }], ['Schild+Axt+Bogen', { shieldbearer: f(t / 2), axeman: f(t / 2), archer: X - 2 * f(t / 2) - 2 * f(t / 2) }]];
  for (const [n, a] of armeen) {
    const nurJetzt = !a.shieldbearer;
    console.log(`Stufe ${L} ${n}: ` + Object.entries(V).filter(([v]) => !nurJetzt || v === 'jetzt').map(([v, w]) => {
      const c = structuredClone(mit); if (w) c.unit_matchups.units.shieldbearer = w;
      return `${v} ${Math.round(orte.reduce((x, sp) => x + kampf(c, L, a, sp), 0) / orte.length)}`; }).join(' | '));
  }
}
