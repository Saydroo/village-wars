// profil.mjs <x> <y> [sek]: JS-Profil (Hermes ueber Metro) waehrend eines Tipps auf den Emulator; App muss laufen
import { execFileSync } from 'node:child_process';
const [x, y, s = '5'] = process.argv.slice(2);
const adb = 'C:/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe';
const list = await (await fetch('http://localhost:8081/json/list')).json();
if (!list.length) { console.log('keine App verbunden'); process.exit(1); }
const ws = new WebSocket(list[0].webSocketDebuggerUrl, { headers: { Origin: 'http://localhost:8081' } });
await new Promise((r, j) => { ws.onopen = r; ws.onerror = (e) => j(new Error('WebSocket ' + e.message)); });
let id = 0; const wait = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (wait.has(d.id)) { wait.get(d.id)(d.result ?? d); wait.delete(d.id); } };
const call = (method, params = {}) => new Promise((r) => { id += 1; wait.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
await call('Profiler.enable'); await call('Profiler.start');
execFileSync(adb, ['-s', 'emulator-5554', 'shell', 'input', 'tap', x, y]);
await new Promise((r) => setTimeout(r, Number(s) * 1000));
const { profile: p } = await Promise.race([call('Profiler.stop'), new Promise((r) => setTimeout(() => r({}), 12000))]);
if (!p) { console.log('kein Profil'); process.exit(1); }
const by = new Map(p.nodes.map((n) => [n.id, n])), par = new Map(); for (const n of p.nodes) for (const c of n.children ?? []) par.set(c, n.id);
const self = new Map(), tot = new Map(); const nm = (n) => `${n.callFrame.functionName || '(anonym)'} ${(n.callFrame.url.match(/&modulesOnly|[^/]+\.bundle/) ? '' : n.callFrame.url.split('/').pop())}:${n.callFrame.lineNumber}`;
p.samples.forEach((sid, i) => { const dt = (p.timeDeltas[i] ?? 0) / 1000; const seen = new Set(); let n = sid, first = true;
  while (n !== undefined) { const k = nm(by.get(n)); if (first) { self.set(k, (self.get(k) ?? 0) + dt); first = false; } if (!seen.has(k)) { seen.add(k); tot.set(k, (tot.get(k) ?? 0) + dt); } n = par.get(n); } });
const top = (m, c) => [...m].sort((a, b) => b[1] - a[1]).slice(0, c).map(([k, v]) => `${Math.round(v)} ms  ${k}`).join('\n');
console.log('SELBST\n' + top(self, 14) + '\n\nGESAMT\n' + top(tot, 45)); process.exit(0);
