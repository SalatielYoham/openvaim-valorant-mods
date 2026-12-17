#!/usr/bin/env node
// Prime//2.0 Karambit -> OpenVaim installer (reversible).
//
// Adds the Prime Karambit melee skin (model + animation + collection entry, white
// swipe trail removed) to an OpenVaim install. It does NOT bundle any VALORANT game
// asset: the viewmodel files are downloaded from the upstream open-aim repo (MIT) at
// install time, or copied from a local open-aim clone you point it at.
//
// Usage:
//   npm install                         # once, to get @electron/asar
//   node install-knife.cjs              # auto-detect OpenVaim, download assets from upstream
//   node install-knife.cjs --open-aim <path-to-open-aim-clone>
//   node install-knife.cjs --openvaim <path-to-openVaim/resources>
//   node install-knife.cjs --thumb <image.webp>     # custom collection thumbnail
//   node install-knife.cjs --uninstall  # restore every backup and remove the skin
//
// Backups: <file>.karambit-backup and app.asar.karambit-backup. Idempotent.
// Tested on OpenVaim 1.4.x (bundle build r20261021-1). Newer builds may move the
// anchors; if an anchor is not found the script stops without changing anything.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const asar = require('@electron/asar');

function argVal(flag) { const i = process.argv.indexOf(flag); return i >= 0 ? process.argv[i + 1] : null; }
const uninstall = process.argv.includes('--uninstall');
const OPEN_AIM_LOCAL = argVal('--open-aim');
const CUSTOM_THUMB = argVal('--thumb');

const RES = path.resolve(argVal('--openvaim') || process.env.OPENVAIM_RESOURCES ||
  path.join(process.env.LOCALAPPDATA || '', 'Programs', 'openVaim', 'resources'));
const SITE = path.join(RES, 'site');
const VM = path.join(SITE, 'aim-viewmodel');
const THUMBS = path.join(SITE, 'aim-ui', 'collection');
const ASAR = path.join(RES, 'app.asar');
const MARK = '/* prime-karambit-adapt */';
const RAW_BASE = 'https://raw.githubusercontent.com/unkwsr/open-aim/main/app/site/aim-viewmodel/';

const ASSETS = [
  'prime-karambit.bin', 'prime-karambit.json', 'prime-karambit.equip.bin', 'prime-karambit.equip.json',
  'prime-karambit.motions.bin', 'prime-karambit.motions.json',
  'prime-karambit-lv1.bin', 'prime-karambit-lv1.json', 'prime-karambit-lv1.equip.bin', 'prime-karambit-lv1.equip.json',
  'prime-karambit-lv1.motions.bin', 'prime-karambit-lv1.motions.json',
  'prime-karambit-color.png', 'prime-karambit-normal.png', 'prime-karambit-aem.png', 'prime-karambit-mrs.png',
  'prime-karambit-fx.bin', 'prime-karambit-fx.json', 'prime-karambit-fx-lv1.bin', 'prime-karambit-fx-lv1.json',
  'prime-karambit-fx-tex-back-arm-mask-nowrap.png', 'prime-karambit-fx-tex-hype-attack-details.png',
  'prime-karambit-fx-tex-melee-assassin-swipegradient-highlight.png', 'prime-karambit-fx-tex-melee-assassin-swipegradient.png',
  'prime-karambit-fx-tex-muzzleflash-hype2-vfx-grayscale.png', 'prime-karambit-fx-tex-wraith-ribbon-pan-mask.png',
];
const THUMB_FILES = ['melee--prime-karambit.webp', 'melee--prime-karambit-lv1.webp'];

function replace1(text, from, to) {
  assert.equal(text.split(from).length - 1, 1, 'anchor not unique/found: ' + from.slice(0, 48));
  return text.split(from).join(to);
}
function editFile(file, transform) {
  const backup = file + '.karambit-backup';
  if (uninstall) {
    if (fs.existsSync(backup)) { fs.copyFileSync(backup, file); fs.rmSync(backup); console.log('revert', path.basename(file)); }
    return;
  }
  assert.ok(fs.existsSync(file), 'missing (wrong OpenVaim path or build?): ' + file);
  let before = fs.readFileSync(file, 'utf8');
  if (before.includes(MARK)) return console.log('already patched', path.basename(file));
  const after = transform(before);
  assert.notEqual(after, before, 'no change: ' + file);
  if (!fs.existsSync(backup)) fs.writeFileSync(backup, before);
  fs.writeFileSync(file, after);
  console.log('patched ', path.basename(file));
}
async function getAsset(name, dest) {
  if (OPEN_AIM_LOCAL) {
    const src = path.join(OPEN_AIM_LOCAL, 'app', 'site', 'aim-viewmodel', name);
    assert.ok(fs.existsSync(src), 'not in local open-aim clone: ' + name);
    fs.copyFileSync(src, dest); return;
  }
  const r = await fetch(RAW_BASE + encodeURIComponent(name));
  if (!r.ok) throw new Error('download failed (' + r.status + '): ' + name);
  fs.writeFileSync(dest, Buffer.from(await r.arrayBuffer()));
}

async function main() {
  assert.ok(fs.existsSync(RES), 'OpenVaim resources not found: ' + RES + '\nPass --openvaim <path>.');

  // ---------- 1. assets + thumbnail + swipe removal ----------
  if (uninstall) {
    for (const f of ASSETS) { const p = path.join(VM, f); if (fs.existsSync(p)) fs.rmSync(p); }
    for (const t of THUMB_FILES) { const p = path.join(THUMBS, t); if (fs.existsSync(p)) fs.rmSync(p); }
    console.log('assets removed');
  } else {
    console.log(OPEN_AIM_LOCAL ? 'copying assets from local clone...' : 'downloading assets from upstream open-aim...');
    for (const f of ASSETS) await getAsset(f, path.join(VM, f));
    // thumbnail: custom image if given, else reuse an existing karambit thumb already in the app
    const ph = CUSTOM_THUMB && fs.existsSync(CUSTOM_THUMB) ? CUSTOM_THUMB : path.join(THUMBS, 'melee--damascus-karambit.webp');
    for (const t of THUMB_FILES) if (fs.existsSync(ph)) fs.copyFileSync(ph, path.join(THUMBS, t));
    console.log('assets:', ASSETS.length, '+ thumbs', THUMB_FILES.length);
    const rs = path.join(__dirname, 'remove-swipe.cjs');
    if (fs.existsSync(rs)) require('node:child_process').execFileSync(process.execPath, [rs, VM], { stdio: 'inherit' });
  }

  // ---------- 2. sigil material routing (mirror prime-kunai -> prime-karambit) ----------
  editFile(path.join(VM, 'vct-sigil-materials.mjs'), t => {
    t = replace1(t, "    /^prime-kunai(-orange|-cyan|-yellow)?$/.test(id) || /* prime-kunai-v1 */",
      "    /^prime-karambit(-lv1)?$/.test(id) || " + MARK + "\n    /^prime-kunai(-orange|-cyan|-yellow)?$/.test(id) || /* prime-kunai-v1 */");
    return replace1(t, "/^prime-kunai/.test(String(id)) ? 'prime-kunai' :",
      "/^prime-karambit(-lv1)?$/.test(String(id)) ? String(id) : /^prime-kunai/.test(String(id)) ? 'prime-kunai' :");
  });

  // ---------- 3. FX bones for the folding blade ----------
  editFile(path.join(VM, 'prime-kunai.mjs'), t => replace1(t,
    "Ro_jiont_B: byName('Ro_jiont_B') }",
    "Ro_jiont_B: byName('Ro_jiont_B'), Blade_Rotate: byName('Blade_Rotate'), MasterWeapon: byName('Skeleton')?.parent ?? byName('Root') } " + MARK));

  // ---------- 4. collection.js inside app.asar ----------
  const bak = ASAR + '.karambit-backup';
  if (uninstall) {
    if (fs.existsSync(bak)) { fs.copyFileSync(bak, ASAR); fs.rmSync(bak); console.log('revert app.asar'); }
    console.log('UNINSTALLED.'); return;
  }
  const staging = path.join(path.dirname(ASAR), 'asar-stage-knife');
  fs.rmSync(staging, { recursive: true, force: true });
  asar.extractAll(ASAR, staging);
  const collFile = path.join(staging, 'collection.js');
  let coll = fs.readFileSync(collFile, 'utf8');
  if (coll.includes(MARK)) { console.log('collection already patched'); }
  else {
    const anchor = '      { id: "damascus-karambit", name: "Champions 2021 Karambit", family: "champions-2021-karambit", variant: "Normal" },';
    const add = anchor + ' ' + MARK + '\n' +
      '      { id: "prime-karambit", name: "Prime Karambit", family: "prime-karambit", swatch: "#e3b23c", variant: "Level 2" },\n' +
      '      { id: "prime-karambit-lv1", name: "Prime Karambit", family: "prime-karambit", swatch: "#d9d9de", variant: "Level 1" },';
    coll = replace1(coll, anchor, add);
    fs.writeFileSync(collFile, coll);
    if (!fs.existsSync(bak)) fs.copyFileSync(ASAR, bak);
    await asar.createPackage(staging, ASAR);
    console.log('collection.js registered + app.asar repacked');
  }
  fs.rmSync(staging, { recursive: true, force: true });
  console.log('INSTALLED. Restart OpenVaim and pick Collection -> Melee -> Prime Karambit.');
}

main().catch(e => { console.error('ERROR:', e.message); process.exit(1); });
