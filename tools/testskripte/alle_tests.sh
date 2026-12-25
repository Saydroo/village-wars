#!/bin/bash
# alle_tests.sh: alle Tests und Typpruefungen gleichzeitig. Gedrosselt aufrufen: python tools/leise.py bash tools/testskripte/alle_tests.sh
H="$(cd "$(dirname "$0")" && pwd)"; L="$H/ausgabe/tests"; mkdir -p "$L"; cd "$H/../.."
(npm run test -w @village-wars/shared > "$L/t_shared.txt" 2>&1; echo "shared Exit $?: $(grep -aE 'ℹ (tests|pass|fail)' "$L/t_shared.txt" | tr '\n' ' ')") &
(bash "$H/server_tests.sh") &
(npm run test:types > "$L/t_types.txt" 2>&1; echo "test:types Exit $?") & (npm run typecheck > "$L/t_tc.txt" 2>&1; echo "typecheck Exit $?") &
(node "$H/anmeldung_pruefen.mjs" > "$L/t_anmeldung.txt" 2>&1; echo "Anmeldung Exit $?: $(grep -c '✔' "$L/t_anmeldung.txt") bestanden") &
(cd apps/mobile && npx --no-install tsc --noEmit > "$L/t_mob.txt" 2>&1; echo "Mobile tsc Exit $?") & wait
grep -ahE "error TS|✖|AssertionError" "$L"/t_{shared,types,tc,mob,anmeldung}.txt | sort -u | head -12
