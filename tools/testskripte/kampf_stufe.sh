#!/bin/bash
# kampf_stufe.sh <stufe>: Kampf (kampf_miliz.sh) gegen botfull, dessen Gebaeude dafuer auf Stufe N stehen, plus Handelsposten; stellt botfull danach wieder her
cd "$(dirname "$0")"; Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At -v ON_ERROR_STOP=1 "$@" | tr -d '\r'; }
P="(select id from players where username='botfull')"; stand(){ Q -c "select count(*)||' Gebaeude, Stufensumme '||sum(level) from buildings where player_id=$P"; }
[ "$(Q -c "select to_regclass('vw_sicher_bot') is null")" = t ] || { echo "Sicherung existiert schon"; exit 1; }
Q -c "create table vw_sicher_bot as select id,level from buildings where player_id=$P"; echo "botfull vorher: $(stand)"
trap 'Q -c "begin; delete from buildings b where player_id=$P and not exists (select 1 from vw_sicher_bot s where s.id=b.id); update buildings b set level=s.level from vw_sicher_bot s where s.id=b.id; drop table vw_sicher_bot; commit"; echo "botfull zurueck: $(stand)"' EXIT
Q -c "update buildings set level=$1 where player_id=$P; insert into buildings(player_id,building_type,level,grid_x,grid_y) values ($P,'trade_post',$1,21,25)"
bash kampf_miliz.sh
