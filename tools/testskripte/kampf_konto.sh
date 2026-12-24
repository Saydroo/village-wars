#!/bin/bash
# kampf_konto.sh sichern|zurueck|stand: Spielerzeile und Einheiten von emuclan vor einem Handtest sichern und danach wiederherstellen
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At -v ON_ERROR_STOP=1 "$@" | tr -d '\r'; }
P="(select id from players where username='emuclan')"
stand(){ Q -c "select 'Holz '||wood||' Stein '||stone||' Gold '||gold||' Trophaeen '||trophies||' | '||coalesce((select string_agg(unit_type||' '||quantity,', ' order by unit_type) from units where player_id=$P),'') from players where username='emuclan'"; }
case "$1" in
sichern) Q -c "create schema handtest; create table handtest.players as select * from players where id=$P; create table handtest.units as select * from units where player_id=$P" && echo "gesichert: $(stand)";;
zurueck) S=$(Q -c "select string_agg(quote_ident(column_name)||'=s.'||quote_ident(column_name), ', ') from information_schema.columns where table_schema='public' and table_name='players' and column_name<>'id' and is_generated='NEVER'")
 Q -c "begin; update players p set $S from handtest.players s where s.id=p.id; delete from units where player_id=$P; insert into units select * from handtest.units; drop schema handtest cascade; commit" && echo "zurueck: $(stand)";;
stand) stand;; esac
