/** Vor- und Nachteile einer Einheit durchrechnen (nur Simulation, nichts wird gespeichert).
 *  npx tsx einheit_werte.ts <einheit> <stufe...>      z. B.  npx tsx einheit_werte.ts crossbowman 4 6 8 10
 *  V='{"A":{"damage_vs_percent":{"defense":50}}}'     Vorschlaege; "jetzt" (Stand der Config) laeuft immer mit
 *  V='{"B":{"einheit":{"hp":300,"heal_per_second":20},"damage_vs_percent":{..}}}'   "einheit" ueberschreibt dazu Felder der Einheit selbst
 *  ARMEEN='{"gemischt":{"knight":0.35,"crossbowman":0.65}}'   Anteile an den Armeeplaetzen; ohne Angabe nur die Einheit allein
 *  TEIL=0.5 rechnet mit halb voller Armee (volle Armeen schaffen oft 100 %, dann sieht man keinen Unterschied).
 *  PLAETZE=2 rechnet probeweise mit so vielen Armeeplaetzen je Stueck.
 *  Ausgabe je Vorschlag: Prozent Zerstoerung / Prozent der Truppen, die am Ende noch leben.
 *  Gegner ist das Dorf von botfull auf Stufe L, Truppen auf Dorfstufe; Mittel aus acht Einsetz-Orten. */
import fs from 'node:fs'; import * as C from '../../packages/shared/src/index';
const P = 'C:/Users/Ufuk/Claude Code/Village-Wars/'; const mit = JSON.parse(fs.readFileSync(P + 'server/config/game-config.json', 'utf8'));
const [einheit, ...stufen] = process.argv.slice(2) as [string, ...string[]];
const V: Record<string, any> = { jetzt: undefined, ...JSON.parse(process.env.V ?? '{}') };
const ARMEEN: Record<string, Record<string, number>> = { allein: { [einheit]: 1 }, ...JSON.parse(process.env.ARMEEN ?? '{}') };
const base = fs.readFileSync(P + 'tools/testskripte/botfull_dorf.txt', 'utf8').trim().split('\n').map((l) => l.trim().split('|')).map((r) => ({ id: r[4]!, building_type: r[0]!, grid_x: +r[2]!, grid_y: +r[3]! }));
const ab = (t: string) => mit.buildings_common[t]?.unlock_town_hall_level ?? 1;
const alle: Record<string, number> = {};                          // Einheit -> Armeeplaetze (Grundeinheiten stehen als Schluessel, Fraktionseinheiten mit id)
(function such(o: any, k = '') { if (o && typeof o === 'object') { if (o.housing_space) alle[o.id ?? k] = o.housing_space; for (const [n, x] of Object.entries(o)) such(x, n); } })(mit);
if (process.env.PLAETZE) alle[einheit] = Number(process.env.PLAETZE);
const felder = (o: any, w: any): void => { if (o && typeof o === 'object') { if (o.id === einheit && 'housing_space' in o) Object.assign(o, w); Object.values(o).forEach((x) => felder(x, w)); } };
const plaetze = (u: string) => { if (!alle[u]) throw new Error('unbekannte Einheit: ' + u); return alle[u]; };
const um = (x: number, y: number) => [[x, y], [x + 1, y], [x - 1, y], [x, y + 1]];
const orte = [um(22, 41), um(22, 3), um(3, 22), um(41, 22), um(8, 38), um(36, 38), um(8, 8), um(36, 8)];   // Seiten und Ecken
function kampf(cfg: any, L: number, army: Record<string, number>, sp: number[][]) {
  const s = C.initBattleState(cfg, { battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: 'humans', isBot: true, defenderBuildings: base.filter((b) => ab(b.building_type) <= L).map((b) => ({ ...b, level: L })), army, attackerUnitLevels: Object.fromEntries(Object.keys(army).map((u) => [u, L])) } as any);
  let n = 0; for (const [t, c] of Object.entries(army)) for (let i = 0; i < c; i++) { const p = sp[n++ % sp.length]!; C.deployUnit(cfg, s, { unit_type: t, x: p[0]!, y: p[1]! }); }
  for (let i = 0; i < 1600 && !s.finished; i++) C.stepBattle(cfg, s, 0.2); const u = Object.values(s.units as any) as any[]; return [s.destruction_pct, 100 * u.filter((x) => x.hp > 0).length / n] as const;
}
for (const L of stufen.map(Number)) {
  const X = mit.town_hall_levels.upgrade_requirements[L - 1].army_housing * Number(process.env.TEIL ?? 1);
  for (const [name, anteile] of Object.entries(ARMEEN)) {
    const army = Object.fromEntries(Object.entries(anteile).map(([u, a]) => [u, Math.floor((X * a) / plaetze(u) + 1e-6)]));
    console.log(`Stufe ${L} ${name} (${Object.values(army).join('+')}): ` + Object.entries(V).filter(([v]) => army[einheit] || v === 'jetzt').map(([v, w]) => {
      const c = structuredClone(mit); if (w) { const { einheit: f, ...st } = w; c.unit_matchups.units[einheit] = st; if (f) felder(c, f); }
      const e = orte.map((sp) => kampf(c, L, army, sp)); const m = (i: 0 | 1) => Math.round(e.reduce((x, k) => x + k[i], 0) / e.length); return `${v} ${m(0)}/${m(1)}`; }).join(' | '));
  }
}
