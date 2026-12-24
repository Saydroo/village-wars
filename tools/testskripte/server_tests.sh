#!/bin/bash
# server_tests.sh: Server-Tests auf 4 Prozesse verteilt, jeder mit eigener Testdatenbank (VW_Postgres muss laufen)
H="$(cd "$(dirname "$0")" && pwd)"; L="$H/ausgabe/tests"; mkdir -p "$L"; rm -f "$L"/t_server_?.txt; cd "$H/../../server"
LANGE='Voller Live-Kampf|Held im Kampf'   # die beiden laengsten Kampftests (27 s) laufen neben den uebrigen
lauf(){ g=$1; d=$2; shift 2; TEST_DATABASE_URL="postgresql://postgres@localhost:55432/village_wars_test_$g" npx --no-install tsx --test --test-force-exit "$@" "$(cygpath -m "$H/server/srv_$d.test.ts")" > "$L/t_server_$g.txt" 2>&1; echo "server $g Exit $?: $(grep -aE 'ℹ (tests|pass|fail|skipped|duration)' "$L/t_server_$g.txt" | tr '\n' ' ')"; }
lauf a a --test-skip-pattern="$LANGE" & lauf d a --test-name-pattern="$LANGE" & lauf b b & lauf c c & wait
echo "Server zusammen bestanden: $(cat "$L"/t_server_?.txt | grep -acE '^\s*✔')"
grep -ahE "✖|AssertionError|Error:" "$L"/t_server_?.txt | sort -u | head -12
