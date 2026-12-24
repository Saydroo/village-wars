/** Vor- und Nachteile der Einheiten mit dem echten Spielcode durchrechnen (nur Simulation, aendert nichts): npx tsx staerken_werte.ts
 *  AXT='{"damage_vs_percent":{..}}' setzt probeweise Werte fuer den Axtkaempfer (nichts wird gespeichert), NUR=axeman,militia beschraenkt die Armeen.
 *  Reine Armeen und eine gemischte gegen das Dorf von botfull auf Stufe L, Truppen auf Dorfstufe; Prozent Zerstoerung ohne -> mit config.unit_matchups. */
import fs from 'node:fs'; import * as C from 'C:/Users/Ufuk/Claude Code/Village-Wars/packages/shared/src/index';
const mit = JSON.parse(fs.readFileSync('C:/Users/Ufuk/Claude Code/Village-Wars/server/config/game-config.json', 'utf8')); if (process.env.AXT) mit.unit_matchups.units.axeman = JSON.parse(process.env.AXT); const nur = process.env.NUR?.split(',');
const ohne = { ...mit, unit_matchups: { units: {} } };
const base = fs.readFileSync('C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/botfull_dorf.txt', 'utf8').trim().split('\n').map((l) => l.trim().split('|')).map((r) => ({ id: r[4]!, building_type: r[0]!, grid_x: +r[2]!, grid_y: +r[3]! }));
const ab = (t: string) => mit.buildings_common[t]?.unlock_town_hall_level ?? 1; const H: Record<string, number> = { militia: 1, archer: 1, spearman: 1, knight: 3, catapult: 6, axeman: 2 };
const orte = [[[22, 41], [23, 41], [21, 41]], [[22, 42], [2, 22], [42, 22], [22, 2]]];
function kampf(cfg: any, L: number, army: Record<string, number>, sp: number[][]) {
  const s = C.initBattleState(cfg, { battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: 'humans', isBot: true, defenderBuildings: base.filter((b) => ab(b.building_type) <= L).map((b) => ({ ...b, level: L })), army, attackerUnitLevels: Object.fromEntries(Object.keys(H).map((u) => [u, L])) } as any);
  let n = 0; for (const [t, c] of Object.entries(army)) for (let i = 0; i < c; i++) { const p = sp[n++ % sp.length]!; C.deployUnit(cfg, s, { unit_type: t, x: p[0]!, y: p[1]! }); }
  for (let i = 0; i < 1600 && !s.finished; i++) C.stepBattle(cfg, s, 0.2); return s.destruction_pct;
}
for (const L of [2, 4, 6, 8, 10]) {
  const X = mit.town_hall_levels.upgrade_requirements[L - 1].army_housing; const frei = (u: string) => (C.findUnitDefinition(mit, u, 'humans')?.unlock_town_hall_level ?? 1) <= L;
  const armeen: [string, Record<string, number>][] = Object.keys(H).filter((u) => frei(u) && (!nur || nur.includes(u))).map((u) => [u, { [u]: Math.floor(X / H[u]!) }]);
  const k = L >= 6 ? 2 : 0, r = L >= 4 ? Math.floor((X - 6 * k) * 0.35 / 3) : 0; armeen.push(['gemischt', { ...(r ? { knight: r } : {}), ...(k ? { catapult: k } : {}), spearman: Math.floor((X - 6 * k - 3 * r) / 2), archer: Math.ceil((X - 6 * k - 3 * r) / 2) }]);
  if (L >= 4) armeen.push(['gemischt+Axt', { ...armeen[armeen.length - 1]![1], spearman: 0, axeman: Math.floor((armeen[armeen.length - 1]![1].spearman ?? 0) / 2) }]);
  console.log(`Stufe ${L} (${X} Plaetze): ` + armeen.map(([name, a]) => `${name} ${[ohne, mit].map((c) => Math.round(orte.reduce((x, sp) => x + kampf(c, L, a, sp), 0) / orte.length)).join(' -> ')}`).join(' | '));
}
