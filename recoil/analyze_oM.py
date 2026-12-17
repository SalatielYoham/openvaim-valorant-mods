import json, os, glob

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CURVES = os.path.join(OUT, "curves")

IM = {"RCIM_Linear": "Linear", "RCIM_Cubic": "Cubic", "RCIM_Constant": "Constant"}

MAP = {
    "AK": "vandal", "Carbine": "phantom", "Burst": "bulldog", "BattleRifle": "guardian",
    "HMG": "odin", "LMG": "ares", "MP5": "spectre", "Vector": "stinger",
    "BasePistol": "classic", "AutoPistol": "frenzy", "Luger": "ghost", "Revolver": "sheriff",
    "Leversniper": "marshal", "Boltsniper": "operator", "Doublesniper": "outlaw",
    "AutoShotgun": "judge", "Slim": "shorty", "PumpShotgun": "bucky",
}

def keys_to_tuples(keys):
    return [[round(k["Time"], 6), round(k["Value"], 6), IM.get(k["InterpMode"], "Linear"),
             round(k["ArriveTangent"], 6), round(k["LeaveTangent"], 6)] for k in keys]

_curve_cache = {}
def ext_curve(object_path):
    """resolve ExternalCurve ObjectPath -> tuplas (via out/curves/<name>.json)."""
    name = os.path.basename(object_path)
    if name.endswith(".0"): name = name[:-2]
    if name in _curve_cache: return _curve_cache[name]
    fp = os.path.join(CURVES, name + ".json")
    if not os.path.exists(fp):
        _curve_cache[name] = None; return None
    d = json.load(open(fp, encoding="utf-8"))
    keys = d[0]["Properties"]["FloatCurve"].get("Keys", [])
    t = keys_to_tuples(keys)
    _curve_cache[name] = t
    return t

def resolve(v):
    """ExternalCurve -> curva; EditorCurveData inline -> curva; senao None."""
    if not isinstance(v, dict): return None
    if v.get("ExternalCurve"):
        return ext_curve(v["ExternalCurve"]["ObjectPath"])
    ecd = v.get("EditorCurveData")
    if isinstance(ecd, dict) and ecd.get("Keys"):
        return keys_to_tuples(ecd["Keys"])
    return None

def weapon_file(internal):
    for f in glob.glob(os.path.join(OUT, internal + "__*.json")):
        if "__Curve_" in os.path.basename(f): continue
        return f
    return None

def idx_of(key, base):
    if key == base: return 0
    return int(key.split("[")[1][:-1])

data = {}
report = []
for internal, ov in MAP.items():
    f = weapon_file(internal)
    if not f:
        report.append((ov, internal, "DUMP FALTANDO")); continue
    d = json.load(open(f, encoding="utf-8"))
    st = [e for e in d if e.get("Type") == "StabilityComponent" and e.get("Name") == "Stability_GEN_VARIABLE"]
    if not st:
        report.append((ov, internal, "SEM StabilityComponent")); continue
    p = st[0]["Properties"]; err = p.get("Error", {})
    entry = {}
    move, tag = {}, {}
    for k, v in err.items():
        if k == "MovementCurves" or k.startswith("MovementCurves["):
            c = resolve(v)
            if c is not None: move[idx_of(k, "MovementCurves")] = c
        elif k == "TaggingOverrideCurves" or k.startswith("TaggingOverrideCurves["):
            c = resolve(v)
            if c is not None: tag[idx_of(k, "TaggingOverrideCurves")] = c
    if move: entry["move"] = {str(i): move[i] for i in sorted(move)}
    if tag:  entry["tag"]  = {str(i): tag[i] for i in sorted(tag)}
    land = resolve(p.get("LandingPenaltyCurve"))
    if land is not None: entry["land"] = land
    if p.get("MinTaggingOverrideSpeedPercent") is not None:
        entry["tagMin"] = p["MinTaggingOverrideSpeedPercent"]
    data[ov] = entry
    report.append((ov, internal, "move=%s tag=%s land=%s tagMin=%s" % (
        list(entry.get("move", {}).keys()), list(entry.get("tag", {}).keys()),
        "y" if "land" in entry else "-", entry.get("tagMin"))))

json.dump(data, open(os.path.join(HERE, "valorant_oM.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

print("=== RELATORIO analyze_oM ===")
for ov, internal, info in report:
    print(f"  {ov:10s} <- {internal:12s} : {info}")
print(f"\narmas: {sum(1 for _,_,i in report if 'FALTANDO' not in i and 'SEM' not in i)}")
