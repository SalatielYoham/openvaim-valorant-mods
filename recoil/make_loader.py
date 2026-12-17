import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
specs = json.load(open(os.path.join(HERE, "valorant_specs.json"), encoding="utf-8"))

# interno (Valorant) -> nome OpenVaim
MAP = {
    "AK": "vandal", "Carbine": "phantom", "Burst": "bulldog", "BattleRifle": "guardian",
    "HMG": "odin", "LMG": "ares", "MP5": "spectre", "Vector": "stinger",
    "BasePistol": "classic", "AutoPistol": "frenzy", "Luger": "ghost", "Revolver": "sheriff",
    "Leversniper": "marshal", "Boltsniper": "operator", "Doublesniper": "outlaw",
    "AutoShotgun": "judge", "Slim": "shorty", "PumpShotgun": "bucky",
}

INTERP = {"linear": "Linear", "cubic": "Cubic", "constant": "Constant"}

def tup(curve):
    """curva -> tuplas [t,v,"Linear"/"Cubic"/"Constant",arrive,leave] (formato nativo da tabela hN)."""
    if not curve:
        return None
    return [[t, v, INTERP.get(interp, "Linear"), arrive, leave] for t, v, interp, arrive, leave in curve]

def build_cam(cam):
    """override de cam so com valores que o Valorant define (None = default UE, deixa o do app)."""
    if not cam:
        return None
    out = {}
    if cam.get("pitchPopCurve"): out["popPitch"] = tup(cam["pitchPopCurve"])
    if cam.get("yawPopCurve"):   out["popYaw"] = tup(cam["yawPopCurve"])
    if cam.get("pitchMinPop") is not None: out["pitchMinPop"] = cam["pitchMinPop"]
    if cam.get("pitchMaxPop") is not None: out["pitchMaxPop"] = cam["pitchMaxPop"]
    if cam.get("yawMinPop")   is not None: out["yawMinPop"]   = cam["yawMinPop"]
    if cam.get("yawMaxPop")   is not None: out["yawMaxPop"]   = cam["yawMaxPop"]
    if cam.get("adsPitchPercent") is not None: out["adsFollowPitch"] = cam["adsPitchPercent"]
    if cam.get("adsYawPercent")   is not None: out["adsFollowYaw"]   = cam["adsYawPercent"]
    return out or None

data = {}
report = []
for internal, ov in MAP.items():
    s = specs.get(internal)
    if not s:
        report.append((ov, internal, "FALTANDO"))
        continue
    entry = {}
    if s.get("pitchCurve"):    entry["pitch"] = tup(s["pitchCurve"])
    if s.get("yawCurve"):      entry["yaw"] = tup(s["yawCurve"])
    if s.get("recoveryCurve"): entry["recovery"] = tup(s["recoveryCurve"])
    if s.get("fireRate") is not None:           entry["rate"] = s["fireRate"]
    if s.get("gunRecoverySeconds") is not None: entry["gunRecovery"] = s["gunRecoverySeconds"]
    if s.get("tapEfficiency") is not None:      entry["tapEff"] = s["tapEfficiency"]
    for src, dst in (("pitchDecayIncreaseRate", "pitchInc"), ("yawDecayIncreaseRate", "yawInc")):
        if s.get(src) is not None:
            entry[dst] = s[src]
    sw = s.get("yawSwitch") or {}
    yd = {}
    if sw.get("baseSwitchChance")    is not None: yd["baseChance"]   = sw["baseSwitchChance"]
    if sw.get("timeToSwitchSeconds") is not None: yd["timeToSwitch"] = sw["timeToSwitchSeconds"]
    if sw.get("protectedBulletCount") is not None: yd["protected"]   = sw["protectedBulletCount"]
    if yd:
        entry["yawDir"] = yd
    cam = build_cam(s.get("camera"))
    if cam:
        entry["cam"] = cam
    data[ov] = entry
    report.append((ov, internal, ",".join(entry.keys())))

blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

# dados de movimentacao (oM): gerados por analyze_oM.py
om_path = os.path.join(HERE, "valorant_oM.json")
data_om = json.load(open(om_path, encoding="utf-8")) if os.path.exists(om_path) else {}
blob_om = json.dumps(data_om, ensure_ascii=False, separators=(",", ":"))

mjs = '''// valorant-recoil.mjs - override de recoil + camera extraido dos paks do VALORANT (build release-13.11, dados 13.09)
// Gerado por valdump/make_loader.py a partir de valorant_specs.json (CUE4Parse headless).
// Muta a tabela de simulacao do OpenVaim (hN, resolver pN) in-place: curvas de pitch/yaw, recovery,
// yawDir (troca de direcao), cadencia e a camera (cam.popPitch/popYaw/min/max/adsFollow).
// Tambem muta a tabela de MOVIMENTO (oM, resolver fM): move (andar/correr/agachar/pular por estado),
// tag (penalidade ao levar tiro), land (pouso) e tagMin.
// Nao altera a logica do app; apenas substitui os numeros das armas por valores reais do Valorant.
const DATA = %s;
const DATA_OM = %s;

function applyMovement(oM){
  if(!oM || typeof oM !== "object") return 0;
  let m = 0;
  for(const name in DATA_OM){
    const g = oM[name];
    if(!g || typeof g !== "object"){ continue; }
    const o = DATA_OM[name];
    if(o.move && Array.isArray(g.move)){ for(const k in o.move){ g.move[+k] = o.move[k]; } }
    if(o.tag  && Array.isArray(g.tag)){  for(const k in o.tag){  g.tag[+k]  = o.tag[k];  } }
    if(o.land) g.land = o.land;
    if(typeof o.tagMin === "number") g.tagMin = o.tagMin;
    m++;
  }
  return m;
}

export function applyValorantRecoil(hN, oM){
  if(!hN || typeof hN !== "object"){ console.warn("[val-recoil] tabela hN ausente"); return 0; }
  let n = 0, cam = 0;
  for(const name in DATA){
    const g = hN[name];
    if(!g || typeof g !== "object"){ continue; }
    const o = DATA[name];
    if(o.pitch && g.pitch && typeof g.pitch === "object") g.pitch.curve = o.pitch;
    if(o.yaw   && g.yaw   && typeof g.yaw   === "object") g.yaw.curve   = o.yaw;
    if(o.recovery) g.recovery = o.recovery;
    if(typeof o.rate        === "number") g.rate = o.rate;
    if(typeof o.gunRecovery === "number") g.gunRecovery = o.gunRecovery;
    if(typeof o.tapEff      === "number") g.tapEff = o.tapEff;
    if(typeof o.pitchInc === "number" && g.pitchDecay && typeof g.pitchDecay === "object") g.pitchDecay.inc = o.pitchInc;
    if(typeof o.yawInc   === "number" && g.yawDecay   && typeof g.yawDecay   === "object") g.yawDecay.inc   = o.yawInc;
    if(o.yawDir && g.yawDir && typeof g.yawDir === "object"){
      if(typeof o.yawDir.baseChance   === "number") g.yawDir.baseChance   = o.yawDir.baseChance;
      if(typeof o.yawDir.timeToSwitch === "number") g.yawDir.timeToSwitch = o.yawDir.timeToSwitch;
      if(typeof o.yawDir.protected    === "number") g.yawDir.protected    = o.yawDir.protected;
    }
    if(o.cam && g.cam && typeof g.cam === "object"){ for(const k in o.cam){ g.cam[k] = o.cam[k]; } cam++; }
    n++;
  }
  const mov = applyMovement(oM);
  let smp = "sem vandal";
  try{
    const v = hN.vandal, vm = oM && oM.vandal;
    if(v){ smp = "vandal sw(prot/tts/chance)=" + v.yawDir.protected + "/" + v.yawDir.timeToSwitch + "/" + v.yawDir.baseChance +
      " | camMaxPitch=" + v.cam.pitchMaxPop + " popPico=" + (v.cam.popPitch ? v.cam.popPitch[1][1] : "?") +
      (vm && vm.tag && vm.tag[0] && vm.tag[0][1] ? (" | tagPico=t" + vm.tag[0][1][0] + "/v" + vm.tag[0][1][1]) : " | tag=?"); }
  }catch(e){ smp = "erro lendo vandal: " + e; }
  try{ globalThis.__valRecoil = { applied: n, camera: cam, movimento: mov, weapons: Object.keys(DATA), sample: (hN.vandal||null), sampleMov: (oM&&oM.vandal)||null, data: DATA }; }catch(e){}
  console.log("[val-recoil] Valorant: recoil=" + n + " camera=" + cam + " movimento=" + mov + " | " + smp);
  try{ showToast(n, cam, mov, smp); }catch(e){}
  return n;
}

function showToast(n, cam, mov, smp){
  if(typeof document === "undefined") return;
  const put = ()=>{
    const d = document.createElement("div");
    d.id = "__valRecoilToast";
    d.innerHTML = "<b>VALORANT: recoil " + n + " / camera " + cam + " / movimento " + mov + "</b><br><span style='font-weight:400;opacity:.9'>" + (smp||"") + "</span>";
    d.style.cssText = "position:fixed;left:16px;bottom:16px;z-index:2147483647;background:#ff4655;color:#fff;" +
      "font:600 13px/1.5 system-ui,sans-serif;padding:10px 16px;border-radius:8px;box-shadow:0 4px 16px rgba(0,0,0,.5);" +
      "max-width:640px;pointer-events:none;opacity:0;transition:opacity .2s";
    document.body.appendChild(d);
    requestAnimationFrame(()=>{ d.style.opacity = "1"; });
    setTimeout(()=>{ d.style.opacity = "0"; setTimeout(()=>d.remove(), 300); }, 6000);
  };
  if(document.body) put(); else document.addEventListener("DOMContentLoaded", put);
}
''' % (blob, blob_om)

out = os.path.join(HERE, "valorant-recoil.mjs")
open(out, "w", encoding="utf-8", newline="\n").write(mjs)

print("=== RELATORIO make_loader (alvo hN) ===")
for ov, internal, fields in report:
    print(f"  {ov:10s} <- {internal:12s} : {fields}")
print(f"\narmas: {sum(1 for _,_,f in report if f!='FALTANDO')}  |  {out}  ({os.path.getsize(out)} bytes)")
