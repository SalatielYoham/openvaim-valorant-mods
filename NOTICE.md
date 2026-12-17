# Notice

This repository contains **only installer scripts and analysis tooling**. It ships **no
VALORANT game data or assets**.

- **Recoil / camera / movement** values are extracted from *your own* VALORANT install at
  runtime by the dumper (`recoil/`), using FModel-derived mappings and keys that you
  provide. Nothing extracted is committed here (see `.gitignore`).
- **Prime Karambit viewmodel** files (mesh, textures, animations) are downloaded by
  `knife/install-knife.cjs` from the upstream open-aim project
  (<https://github.com/unkwsr/open-aim>, MIT) at install time, or copied from a local clone
  you point it at. They are **not** stored in this repo.

VALORANT and all related assets are trademarks and copyright of **Riot Games, Inc.** This
project is an unofficial, non-commercial fan tool, not affiliated with or endorsed by Riot
Games. It modifies a **local copy** of the third-party OpenVaim aim trainer on your own
machine. Do not redistribute extracted game assets. Use at your own risk.

OpenVaim: <https://github.com/unkwsr/open-aim> (MIT).
