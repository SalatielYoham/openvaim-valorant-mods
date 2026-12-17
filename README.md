# OpenVaim VALORANT Mods

Installer tooling for two mods to the [OpenVaim](https://github.com/unkwsr/open-aim) aim
trainer:

1. **Prime//2.0 Karambit** melee skin — model + animations + Collection entry, with the
   white attack swipe trail removed. *(easy, ~1 minute)*
2. **VALORANT-accurate recoil loader** — overrides OpenVaim's per-weapon recoil, camera and
   movement tables with values extracted from the live VALORANT build, applied to all
   weapons. *(advanced; needs .NET + your VALORANT install)*

> This repo ships **no game assets**. The knife files are pulled from the upstream open-aim
> repo at install time; the recoil values are extracted from *your own* VALORANT install.
> See [NOTICE.md](NOTICE.md). Unofficial fan tool, not affiliated with Riot Games.

Everything is **reversible** (per-file backups) and **idempotent** (safe to re-run).
Tested on **OpenVaim 1.4.x** (bundle build `r20261021-1`). A different build may have
moved an anchor — the scripts stop without changing anything if so.

---

## Requirements

- **Node.js 18+** (for the knife installer; uses built-in `fetch`).
- **OpenVaim** installed (default path `%LOCALAPPDATA%\Programs\openVaim`).
- For the recoil loader only: **.NET 10 SDK**, **PowerShell**, **Python 3**, and a local
  **VALORANT** install + its FModel mappings/AES key.

Close OpenVaim before installing. After installing, restart it.

---

## 1. Prime Karambit skin

```bash
git clone https://github.com/SalatielYoham/openvaim-valorant-mods
cd openvaim-valorant-mods
npm install
node knife/install-knife.cjs
```

Then restart OpenVaim and pick **Collection → Melee → Prime Karambit** (two variants:
Level 2 spins open on draw, Level 1 is a plain draw).

Options:

| flag | meaning |
|------|---------|
| `--open-aim <path>` | copy the viewmodel files from a local open-aim clone instead of downloading |
| `--openvaim <path>` | OpenVaim `resources` folder, if not at the default location |
| `--thumb <image>` | use your own Collection thumbnail (`.webp`); otherwise an existing karambit thumb is reused |
| `--uninstall` | restore every backup and remove the skin |

**White attack trail:** removed by default (`knife/remove-swipe.cjs`, called automatically).
To bring it back, restore `prime-karambit-fx*.json.swipe-backup`, or re-run the installer
after deleting those backups.

**What it changes** (each with a `.karambit-backup`): the viewmodel assets under
`resources/site/aim-viewmodel/`, the material/FX routing in `vct-sigil-materials.mjs` and
`prime-kunai.mjs` (mirrors the existing `prime-kunai` family to `prime-karambit`), and the
skin registry `collection.js` **inside `app.asar`** (extracted, edited, repacked;
`app.asar.karambit-backup`).

---

## 2. Recoil / camera / movement loader

This overrides the live per-weapon tables (`hN` = recoil+camera, `oM` = movement) that the
simulation reads, with values pulled from VALORANT.

### a) Dump the specs from your VALORANT install

Set these (they change every VALORANT patch — get the `.usmap` and AES key from
[FModel](https://fmodel.app) pointed at your game):

```powershell
$env:VALORANT_PAKS  = "C:\Riot Games\VALORANT\live\ShooterGame\Content\Paks"
$env:VALORANT_USMAP = "C:\path\to\VALORANT_<build>_zs.usmap"
$env:VALORANT_AES   = "0x...."
cd recoil
& "C:\Program Files\dotnet\dotnet.exe" run -c Release    # writes recoil/out/*.json
```

### b) Build the loader module

```bash
python analyze.py        # out/*.json  -> valorant_specs.json   (recoil + camera)
python analyze_oM.py     # out/*.json  -> valorant_oM.json      (movement)
python make_loader.py    # -> valorant-recoil.mjs
```

### c) Inject into OpenVaim

```powershell
powershell -ExecutionPolicy Bypass -File install-loader.ps1
```

Finds the renderer bundle(s) that define the recoil resolver, backs them up (`.valbak`),
injects an `import` + a call that mutates `hN`/`oM` in place, and copies the module into
`site/local` and `base/local`. Restart OpenVaim.

Uninstall: `powershell -ExecutionPolicy Bypass -File install-loader.ps1 -Uninstall`.

Optional comparison helpers (`compare_hN.py`, `compare_oM.py`, `conv_*.mjs`) diff the
VALORANT specs against what OpenVaim ships; they need the bundle literals extracted into
`hN_literal.txt` / `oM_literal.txt` first.

---

## Notes & caveats

- **Updating OpenVaim re-downloads its bundles and wipes both mods.** Just re-run the
  installers afterwards.
- Anchors are build-specific. On an unsupported build an install stops cleanly (no partial
  changes) rather than corrupting the app.
- Internal → OpenVaim weapon map (for the recoil pipeline) is in `recoil/movement_map.json`.
- The live PC stability component is `Stability_GEN_VARIABLE` (not `FlaggedStability_*`,
  which is experimental/mobile) — the analyzers select it accordingly.

See [NOTICE.md](NOTICE.md) for the asset/copyright notice.
