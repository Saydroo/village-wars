#!/bin/bash
# lesezeit.sh: zaehlt, wie oft beim Kartenaufbau auf den UI-Thread gewartet wird (Sonde in villageAnim.ts, danach alter Stand)
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
F="/c/Users/Ufuk/Claude Code/Village-Wars/apps/mobile/src/rendering/villageAnim.ts"; S=/c/Users/Ufuk/AppData/Local/Temp/claude/s/329108284639/scratchpad; cp "$F" $S/p_anim; trap 'cp $S/p_anim "$F"; $A shell am force-stop com.villagewars.app; echo "Sonde uebrig: $(grep -c TEMP-PROBE "$F")"' EXIT
python - "$(cygpath -m "$F")" <<'PY'
import sys
p=sys.argv[1]; b=open(p,"rb").read().decode(); a="  if (v) return select("
assert b.count(a)==1
b=b.replace(a,"  if (v) probe(v as unknown as SharedValue<unknown>);\n"+a)
b+="""
// TEMP-PROBE
const seen = new WeakSet<object>(); let n = 0, ms = 0, vs = 0, timer: ReturnType<typeof setTimeout> | null = null;
function probe(v: SharedValue<unknown>): void {
  if (seen.has(v)) return; seen.add(v); vs += 1;
  const d = Object.getOwnPropertyDescriptor(v, 'value');
  if (!d?.get || !d.configurable) { console.log('TEMP-PROBE nicht konfigurierbar ' + JSON.stringify(d && { c: d.configurable })); return; }
  Object.defineProperty(v, 'value', { ...d, get() { const t = performance.now(); const r = d.get!.call(v); ms += performance.now() - t; n += 1;
    if (!timer) timer = setTimeout(() => { console.log(`TEMP-PROBE ${n} Lesezugriffe, ${Math.round(ms)} ms gewartet, ${vs} Werte bisher`); n = 0; ms = 0; timer = null; }, 0); return r; } });
}
"""
open(p,"wb").write(b.encode())
PY
$A logcat -c; bash start.sh; sleep 7; echo "Tipp $($A shell date +%H:%M:%S.%3N)"; $A shell input tap 165 1800; sleep 6
$A logcat -d -v time | grep -a "ReactNativeJS" | cut -c7-420 | sed 's/I\/ReactNativeJS//' | grep -av "Running \"" | head -20
