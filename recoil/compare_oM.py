import json
val = json.load(open("valorant_oM.json", encoding="utf-8"))
ov  = json.load(open("openvaim_oM.json", encoding="utf-8"))
MAP = {"AK":"vandal","Carbine":"phantom","Burst":"bulldog","BattleRifle":"guardian","HMG":"odin",
 "LMG":"ares","MP5":"spectre","Vector":"stinger","BasePistol":"classic","AutoPistol":"frenzy",
 "Luger":"ghost","Revolver":"sheriff","Leversniper":"marshal","Boltsniper":"operator",
 "Doublesniper":"outlaw","AutoShotgun":"judge","Slim":"shorty","PumpShotgun":"bucky"}
INV={v:k for k,v in MAP.items()}
TOL=2e-4
def feq(a,b): 
    try: return abs(float(a)-float(b))<=TOL
    except: return a==b
def curve_eq(a,b):
    if a is None or b is None: return a==b
    if len(a)!=len(b): return False
    for ka,kb in zip(a,b):
        if len(ka)!=len(kb): return False
        for x,y in zip(ka,kb):
            if isinstance(x,str) or isinstance(y,str):
                if str(x)!=str(y): return False
            elif not feq(x,y): return False
    return True
NAMES={0:"andar",1:"correr",2:"erro-base",3:"agachar",4:"pular",5:"idx5",6:"idx6"}
order=["vandal","phantom","bulldog","guardian","odin","ares","spectre","stinger",
 "classic","frenzy","ghost","sheriff","marshal","operator","outlaw","judge","shorty","bucky"]
tot_mudou=0
for ovn in order:
    v=val.get(ovn,{}); o=ov.get(ovn,{})
    diffs=[]
    # move
    for k in sorted((v.get("move") or {}), key=lambda x:int(x)):
        i=int(k); vc=v["move"][k]; oc=(o.get("move") or [None]*7)[i] if i < len(o.get("move") or []) else None
        if not curve_eq(vc,oc):
            diffs.append(f"move[{i}]({NAMES[i]})")
    # tag
    for k in sorted((v.get("tag") or {}), key=lambda x:int(x)):
        i=int(k); vc=v["tag"][k]; oc=(o.get("tag") or [None]*7)[i] if i < len(o.get("tag") or []) else None
        if not curve_eq(vc,oc):
            diffs.append(f"tag[{i}]")
    # land
    if "land" in v and not curve_eq(v["land"], o.get("land")):
        diffs.append("land")
    # tagMin
    if "tagMin" in v and not feq(v["tagMin"], o.get("tagMin")):
        diffs.append(f"tagMin({o.get('tagMin')}->{v['tagMin']})")
    if diffs:
        tot_mudou+=1
        print(f"  {ovn:9s} ({INV[ovn]:12s}): MUDOU -> {', '.join(diffs)}")
    else:
        print(f"  {ovn:9s} ({INV[ovn]:12s}): ja identico")
print(f"\narmas com mudanca no oM: {tot_mudou}/18")

# detalhe do tagging (delta mais comum): mostrar valor antigo vs novo por arma
print("\n--- detalhe tagging (tag[0] 2a chave: tempo,valor) ---")
for ovn in order:
    v=val.get(ovn,{}); o=ov.get(ovn,{})
    vt=(v.get("tag") or {}).get("0"); ot=(o.get("tag") or [None])[0] if o.get("tag") else None
    def pk(c): return (c[1][0],c[1][1]) if (c and len(c)>1) else None
    if vt is not None:
        print(f"  {ovn:9s}: OpenVaim {pk(ot)} -> Valorant {pk(vt)}")
    else:
        print(f"  {ovn:9s}: Valorant sem tagging (mantido)")
