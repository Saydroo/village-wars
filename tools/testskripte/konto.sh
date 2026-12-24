#!/bin/bash
# konto.sh sichern|zurueck: Gebaeude und Vorraete von emuclan sichern und wiederherstellen (fuer Geraetetests)
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At -v ON_ERROR_STOP=1 "$@" | tr -d '\r'; }
P="(select id from players where username='emuclan')"
stand(){ Q -c "select 'Holz '||wood||' Stein '||stone||' Gold '||gold||' RH '||village_level||' | '||(select string_agg(t||l||'x'||n,' ' order by t,l) from (select building_type t,level l,count(*) n from buildings where player_id=$P group by 1,2) q) from players where id=$P"; }
case "$1" in
sichern) [ "$(Q -c "select to_regclass('vw_sicher_b') is not null")" = t ] && { echo "Sicherung existiert schon"; exit 1; }
 Q -c "create table vw_sicher_b as select * from buildings where player_id=$P; create table vw_sicher_p as select id,wood,stone,gold,village_level from players where id=$P"; echo "gesichert: $(stand)";;
zurueck) Q -c "begin; delete from buildings b where player_id=$P and not exists (select 1 from vw_sicher_b s where s.id=b.id); update buildings b set level=s.level,grid_x=s.grid_x,grid_y=s.grid_y,is_upgrading=s.is_upgrading,upgrade_started_at=s.upgrade_started_at,upgrade_finish_at=s.upgrade_finish_at from vw_sicher_b s where s.id=b.id; update players p set wood=s.wood,stone=s.stone,gold=s.gold,village_level=s.village_level from vw_sicher_p s where s.id=p.id; drop table vw_sicher_b, vw_sicher_p; commit"; echo "zurueck: $(stand)";;
stand) stand;; esac
