"""Kostenvorschlag 2026-12-22: prueft, ob jede Stufe N mit k Holz-/Stein-/Goldlagern der Stufe N-1 in den Speicher passt, und vergleicht mit dem Rathaus."""
import json
c=json.load(open("C:/Users/Ufuk/Claude Code/Village-Wars/server/config/game-config.json",encoding="utf-8")); B=c["buildings_common"]; M=c["economy"]["resource_cap_multiplier"]
def cap(t,L,k):
    d=B["storage_"+t]; b=d["base_capacity"]; return int((b+k*b*(1+d["capacity_growth_per_level_percent"]/100)**(L-1))*M)
TH={r["level"]:r for r in c["town_hall_levels"]["upgrade_requirements"]}
H=60; D=1440
V={ # Stufe: (Holz, Stein, Gold, Minuten)
"wall (je Segment)":{2:(0,100,0,0),3:(0,180,0,0),4:(0,300,0,0),5:(0,500,0,0),6:(0,800,0,0),7:(0,1200,0,0),8:(0,1800,0,0),9:(0,2700,0,0),10:(0,4000,0,0)},
"watchtower":{2:(1000,500,0,H),3:(1400,700,0,90),4:(2000,1100,0,2*H),5:(3200,2000,0,4*H),6:(5500,3800,0,7*H),7:(9000,6500,0,12*H),8:(15000,11000,0,18*H),9:(24000,18000,0,30*H),10:(37000,28000,0,42*H)},
"cannon":{2:(3000,1900,0,3*H),3:(3600,2400,0,4*H),4:(4400,3000,0,5*H),5:(6000,4200,0,6*H),6:(9000,6500,0,9*H),7:(14000,10500,0,15*H),8:(22000,16500,0,24*H),9:(34000,26000,0,36*H),10:(52000,40000,0,54*H)},
"barracks":{2:(500,100,0,15),3:(900,300,0,30),4:(1800,700,0,H),5:(3500,1500,0,3*H),6:(6500,3000,0,6*H),7:(11000,6000,0,12*H),8:(19000,11000,0,18*H),9:(31000,18000,0,30*H),10:(48000,28000,0,42*H)},
"research_lab":{2:(1800,1200,0,2*H),3:(2200,1600,0,150),4:(3000,2200,0,3*H),5:(5000,3800,0,5*H),6:(8000,6500,0,8*H),7:(13000,10500,0,14*H),8:(21000,17000,0,22*H),9:(33000,27000,0,34*H),10:(50000,42000,0,48*H)},
"hero_hall":{2:(3000,2400,0,4*H),3:(3700,3000,0,5*H),4:(4700,3800,0,6*H),5:(6500,5200,0,7*H),6:(10000,8000,0,10*H),7:(15500,12500,0,16*H),8:(24000,19000,0,24*H),9:(37000,29500,0,36*H),10:(56000,44000,0,54*H)},
"gold_mine":{9:(102000,72000,0,6*D),10:(130000,92000,0,7*D)},
"clan_castle":{6:(42000,33000,3500,7200),7:(56000,44000,5000,7920),8:(72000,57000,7500,8640),9:(92000,73000,11000,9360),10:(120000,95000,16000,10080)}}
# Spezialgebaeude: Baukosten x Faktor je Stufe
F={2:1.2,3:1.5,4:1.9,5:2.5,6:3.5,7:5,8:7,9:10,10:14}; T={2:1,3:1,4:1.25,5:1.5,6:2,7:2.5,8:3.5,9:5,10:7}
for f,v in c["factions_exclusive_content"].items():
    for x in (v.get("exclusive_buildings",[]) if isinstance(v,dict) else []):
        V["* "+x["display_name"]]={L:(round(x["wood_cost"]*F[L],-2),round(x["stone_cost"]*F[L],-2),round(x.get("gold_cost",0)*F[L],-1),round(x["build_time_minutes"]*T[L])) for L in F}
for n,t in V.items():
    need=1; ok=True; prev=None; mx=0
    for L,(w,s,g,m) in t.items():
        k=next((k for k in range(1,9) if w<=cap("wood",L-1,k) and s<=cap("stone",L-1,k) and g<=cap("gold",L-1,k)),99); need=max(need,k)
        if prev and not all(a>=b for a,b in zip((w,s,g,m),prev)): ok=False
        prev=(w,s,g,m); mx=max(mx,w/TH[L]["wood"] if L>=5 else 0,s/TH[L]["stone"] if L>=5 else 0)
    print(f"{n:22} Lager je Sorte noetig: {need} | steigt: {ok} | max. Anteil Rathaus ab Stufe 5: {mx:.0%} | Summe H {sum(x[0] for x in t.values()):,} S {sum(x[1] for x in t.values()):,} G {sum(x[2] for x in t.values()):,} | Zeit {sum(x[3] for x in t.values())/D:.1f} Tage | St.10 {t[10]}")
print("64 Mauern je Stufe:",{L:64*x[1] for L,x in V["wall (je Segment)"].items()})
print("Steinbruch/Holz je h auf 10:",round(150*1.18**9),round(200*1.18**9),"| Gold-Deckel 1 Tresor St.10:",cap("gold",10,1))
json.dump(V,open("C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/ausgabe/kosten_vorschlag.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
