#!/usr/bin/env node
// Removes the white swipe trail from the Prime Karambit attacks: strips the kind:"mesh"
// emitters (Details/Dark/Trail/HighLight) from the attack1/attack2/attack3/heavy sets of
// prime-karambit-fx.json and -fx-lv1.json, keeping idle, equip and the small glow sprites.
// prime-kunai.mjs iterates the sets with .map/play, so removing elements is safe.
// Idempotent, backup <file>.swipe-backup. Run on its own to toggle, or it is called by install-knife.cjs.
//   node remove-swipe.cjs [<openVaim>/resources/site/aim-viewmodel]
const fs = require('node:fs');
const path = require('node:path');

const VM = process.argv[2] || path.join(process.env.LOCALAPPDATA || '', 'Programs', 'openVaim', 'resources', 'site', 'aim-viewmodel');
const ATTACK_SETS = ['attack1', 'attack2', 'attack3', 'heavy'];
const files = ['prime-karambit-fx.json', 'prime-karambit-fx-lv1.json'];

for (const f of files) {
  const p = path.join(VM, f);
  if (!fs.existsSync(p)) { console.log('missing, skipped:', f); continue; }
  const backup = p + '.swipe-backup';
  const src = fs.existsSync(backup) ? fs.readFileSync(backup, 'utf8') : fs.readFileSync(p, 'utf8');
  if (!fs.existsSync(backup)) fs.writeFileSync(backup, src); // keep the original (with the swipe)
  const d = JSON.parse(src);
  let removed = 0;
  for (const s of ATTACK_SETS) {
    if (!Array.isArray(d.sets?.[s])) continue;
    const before = d.sets[s].length;
    d.sets[s] = d.sets[s].filter(el => el.kind !== 'mesh');
    removed += before - d.sets[s].length;
  }
  d.note = (d.note || '') + ' | swipe-arc meshes removed from attacks (white trail off).';
  fs.writeFileSync(p, JSON.stringify(d));
  console.log('ok', f, '- attack meshes removed:', removed);
}
