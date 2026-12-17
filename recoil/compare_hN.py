import json,re
mjs=open("valorant-recoil.mjs",encoding="utf-8").read()
m=re.search(r"const DATA = (\{.*?\});\nconst DATA_OM", mjs, re.S)
DATA=json.loads(m.group(1))
ov=json.load(open("openvaim_hN.json",encoding="utf-8"))
MAP={"AK":"vandal","Carbine":"phantom","Burst":"bulldog","BattleRifle":"guardian","HMG":"odin",
 "LMG":"ares","MP5":"spectre","Vector":"stinger","BasePistol":"classic","AutoPistol":"frenzy",
 "Luger":"ghost","Revolver":"sheriff","Leversniper":"marshal","Boltsniper":"operator",
 "Doublesniper":"outlaw","AutoShotgun":"judge","Slim":"shorty","PumpShotgun":"bucky"}
INV={v:k for k,v in MAP.items()}
TOL=2e-4
def feq(a,b):
    try:return abs(float(a)-float(b))<=TOL
    except:return a==b
def curve_eq(a,b):
    if a is None or b is None:return a==b
    if len(a)!=len(b):return False
    for ka,kb in zip(a,b):
        if len(ka)!=len(kb):return False
        for x,y in zip(ka,kb):
            if isinstance(x,str) or isinstance(y,str):
                if str(x)!=str(y):return False
            elif not feq(x,y):return False
    return True
order=["vandal","phantom","bulldog","guardian","odin","ares","spectre","stinger",
 "classic","frenzy","ghost","sheriff","marshal","operator","outlaw","judge","shorty","bucky"]
def g(d,*path):
    for p in path:
        if not isinstance(d,dict) or p not in d:return None
        d=d[p]
    return d
tot=0
detail={}
for ovn in order:
    o=ov.get(ovn,{}); v=DATA.get(ovn,{})
    diffs=[]; det=[]
    # curvas
    if "pitch" in v and not curve_eq(v["pitch"], g(o,"pitch","curve")): diffs.append("pitch")
    if "yaw" in v and not curve_eq(v["yaw"], g(o,"yaw","curve")): diffs.append("yaw")
    if "recovery" in v and not curve_eq(v["recovery"], o.get("recovery")): diffs.append("recovery")
    # escalares
    for key,opath in (("rate",("rate",)),("gunRecovery",("gunRecovery",)),("tapEff",("tapEff",)),
                      ("pitchInc",("pitchDecay","inc")),("yawInc",("yawDecay","inc"))):
        if key in v:
            oo=g(o,*opath)
            if not feq(v[key],oo): diffs.append(key); det.append(f"{key} {oo}->{v[key]}")
    # yawDir
    yd=v.get("yawDir") or {}
    for k in ("baseChance","timeToSwitch","protected"):
        if k in yd:
            oo=g(o,"yawDir",k)
            if not feq(yd[k],oo): diffs.append(f"yawDir.{k}"); det.append(f"{k} {oo}->{yd[k]}")
    # cam
    cam=v.get("cam") or {}
    for k,val in cam.items():
        oo=g(o,"cam",k)
        if isinstance(val,list):
            if not curve_eq(val,oo): diffs.append(f"cam.{k}")
        else:
            if not feq(val,oo): diffs.append(f"cam.{k}"); det.append(f"cam.{k} {oo}->{val}")
    if diffs:
        tot+=1
        print(f"  {ovn:9s} ({INV[ovn]:12s}): {', '.join(diffs)}")
        if det: print(f"             escalares: {'; '.join(det)}")
    else:
        print(f"  {ovn:9s} ({INV[ovn]:12s}): ja identico")
print(f"\narmas com mudanca no hN (recoil/camera): {tot}/18")
