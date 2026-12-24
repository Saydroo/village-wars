#!/bin/bash
# wirkung_test2.sh: Tausch, Labor, Held, Armee ohne App-Neustart antippen (Dorf muss offen sein)
cd "$(dirname "$0")"; eval "$(sed -n '/^export MSYS/p;/^Q()/p;/^dump()/p;/^texte()/p;/^tipp()/p' wirkung_test.sh)"
bild(){ $A exec-out screencap -p > ausgabe/$1.png; }
$A shell input tap 120 1450; sleep 1; dump; tipp "→ [0-9.]+ &#129704;"; sleep 2; bild w_tausch; bash konto.sh stand | cut -d'|' -f1
for m in Labor Held; do $A shell input tap 655 377; sleep 1; dump; tipp "$m"; sleep 2; dump; echo "== $m"; texte "🔒|&#128274;|erst ab|Erst ab|Lvl|Level" | sort -u | head -5; bild w_$m; $A shell input keyevent 4; sleep 1; dump; tipp "(Dorf|Zurück)"; sleep 1; done
$A shell input tap 445 377; sleep 1; dump; echo "== Armee"; texte "Miliz|⏱|&#9201;" | head -4; bild w_armee
