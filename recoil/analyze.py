import json, glob, os

OUT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(OUT, "out")

INTERP = {"RCIM_Linear": "linear", "RCIM_Cubic": "cubic", "RCIM_Constant": "constant", "RCIM_None": "none"}

def curve(node):
    """FiringCurve/RichCurve dict -> [[t,v,interp,arrive,leave], ...]"""
    if not isinstance(node, dict):
        return None
    ecd = node.get("EditorCurveData") or node
    keys = ecd.get("Keys") if isinstance(ecd, dict) else None
    if not keys:
        return None
    out = []
    for k in keys:
        out.append([
            round(k.get("Time", 0.0), 6),
            round(k.get("Value", 0.0), 6),
            INTERP.get(k.get("InterpMode", ""), k.get("InterpMode", "")),
            round(k.get("ArriveTangent", 0.0), 6),
            round(k.get("LeaveTangent", 0.0), 6),
        ])
    return out

def exports(d, pred):
    return [e for e in d if pred(e.get("Properties", {}) or {})]

specs = {}
for f in sorted(glob.glob(os.path.join(SRC, "*.json"))):
    name = os.path.basename(f)
    if name.startswith("Curve_") or "__Curve_" in name:
        continue
    d = json.load(open(f, encoding="utf-8"))
    stabs = [e for e in d if e.get("Type") == "StabilityComponent"
             and "PitchRecoil" in (e.get("Properties") or {})]
    if not stabs:
        continue
    # LIVE do PC = Stability_GEN_VARIABLE (NAO FlaggedStability, que e variante experimental/mobile).
    # Confirmado empiricamente: OpenVaim reproduz Stability em frenzy/ares/outlaw/spectre.
    chosen = next((e for e in stabs if e.get("Name") == "Stability_GEN_VARIABLE"), None) or stabs[0]
    stab = chosen["Properties"]
    weapon = name.split("__")[0]

    fs = exports(d, lambda p: p.get("FiringRate") is not None)
    rate = fs[0]["Properties"]["FiringRate"] if fs else None

    ammo = exports(d, lambda p: ("MaxAmmo" in p) and ("Magazine" in (next((e.get("Name","") for e in d if (e.get("Properties") or {}) is p), ""))))
    # simpler: magazine = AmmoComponent cujo Name contem Magazine
    mag = None
    for e in d:
        if e.get("Type") == "AmmoComponent" and "Magazine" in (e.get("Name") or ""):
            mag = (e.get("Properties") or {}).get("MaxAmmo")
            break

    vizs = [e for e in d if e.get("Type") == "StabilityVisualizationComponent"
            and "CameraTuning" in (e.get("Properties") or {})]
    viz = next((e for e in vizs if e.get("Name") == "StabilityVisualization_GEN_VARIABLE"), None) \
          or (vizs[0] if vizs else None)
    cam = None
    if viz:
        ct = viz["Properties"]["CameraTuning"]
        cpt = ct.get("CameraPopTuning", {}) or {}
        ads = ct.get("AdsCameraPopTuning", {}) or {}
        cam = {
            "pitchPopCurve": curve(cpt.get("PitchPopCurve")),
            "yawPopCurve": curve(cpt.get("YawPopCurve")),
            "pitchMinPop": cpt.get("PitchMinPop"),
            "pitchMaxPop": cpt.get("PitchMaxPop"),
            "yawMaxPop": cpt.get("YawMaxPop"),
            "adsPitchPercent": ads.get("WeaponPitchCameraPopPercent"),
            "adsYawPercent": ads.get("WeaponYawCameraPopPercent"),
        }

    ydm = stab.get("YawDirectionManipulator", {}) or {}
    pdec = stab.get("PitchRecoilStabilityDecayRate", {}) or {}
    ydec = stab.get("YawRecoilStabilityDecayRate", {}) or {}

    specs[weapon] = {
        "asset": name,
        "fireRate": rate,
        "magazine": mag,
        "pitchCurve": curve((stab.get("PitchRecoil") or {}).get("FiringCurve")),
        "yawCurve": curve((stab.get("YawRecoil") or {}).get("FiringCurve")),
        "recoveryCurve": curve(stab.get("RecoveryTimeCurve")),
        "gunRecoverySeconds": stab.get("GunRecoveryTimeInSeconds"),
        "tapEfficiency": stab.get("TapEfficiency"),
        "yawSwitch": {
            "baseSwitchChance": ydm.get("BaseYawSwitchChance"),
            "timeToSwitchSeconds": ydm.get("TimeToSwitchYaw"),
            "protectedBulletCount": ydm.get("ProtectedBulletCount"),
        },
        "pitchDecayIncreaseRate": pdec.get("IncreaseRate"),
        "yawDecayIncreaseRate": ydec.get("IncreaseRate"),
        "camera": cam,
    }

json.dump(specs, open(os.path.join(OUT, "valorant_specs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# tabela resumida
def last(c):
    return c[-1][1] if c else None
print(f"{'arma':14} {'rate':>6} {'mag':>4} {'pitchN':>6} {'pitch_last':>10} {'yawN':>5} {'switch(prot/t/ch)':>20} {'camPitchMax':>11} {'adsPop':>7}")
for w, s in specs.items():
    sw = s["yawSwitch"]
    cam = s["camera"] or {}
    print(f"{w:14} {str(s['fireRate']):>6} {str(s['magazine']):>4} "
          f"{len(s['pitchCurve'] or []):>6} {str(last(s['pitchCurve'])):>10} {len(s['yawCurve'] or []):>5} "
          f"{str(sw['protectedBulletCount'])+'/'+str(sw['timeToSwitchSeconds'])+'/'+str(sw['baseSwitchChance']):>20} "
          f"{str(cam.get('pitchMaxPop')):>11} {str(cam.get('adsPitchPercent')):>7}")
print(f"\n{len(specs)} armas -> valorant_specs.json")
