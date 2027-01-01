// Atelier de construction : rendu 3D par blocs, construction animée, balade et édition.
import * as THREE from './three.min.js';

const $ = (id) => document.getElementById(id);
const CH = 16;                       // taille des tronçons de maillage (x, z)
const OMBRE = [0.55, 0.7, 0.85, 1];  // occlusion ambiante (0 = coin bouché)

// ---------------------------------------------------------------- monde
let X = 0, Y = 0, Z = 0, vox = null, ordre = null, sol = true, meta = {};
let pal = [];                 // infos des blocs (index k-1)
const palIndex = new Map();   // id complet -> k
const infosCache = new Map(); // id -> info (requêtes /api/bloc)
let coupe = Infinity;         // couper au-dessus de y
let maxY = 1;

const I = (x, y, z) => x + X * (z + Z * y);
const dedans = (x, y, z) => x >= 0 && y >= 0 && z >= 0 && x < X && y < Y && z < Z;
function infoA(x, y, z) {
  if (!dedans(x, y, z) || y > coupe) return null;
  const k = vox[I(x, y, z)];
  return k ? pal[k - 1] : null;
}
const plein = (x, y, z) => { const p = infoA(x, y, z); return !!(p && p.opaque); };

function ajouterPalette(info) {
  if (palIndex.has(info.id)) return palIndex.get(info.id);
  pal.push(info);
  palIndex.set(info.id, pal.length);
  return pal.length;
}

// ---------------------------------------------------------------- API
async function api(url, corps) {
  const r = await fetch(url, corps ? { method: 'POST', body: JSON.stringify(corps) } : undefined);
  const d = await r.json();
  if (!r.ok) throw new Error(d.erreur || r.statusText);
  return d;
}
async function info(id) {
  if (!infosCache.has(id)) infosCache.set(id, await api('/api/bloc?id=' + encodeURIComponent(id)));
  return infosCache.get(id);
}
function etat(txt, erreur = false) { const e = $('etat'); e.textContent = txt; e.classList.toggle('erreur', erreur); }

// ---------------------------------------------------------------- rendu
const canvas = $('vue');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene();
const CIEL = new THREE.Color('#a9cdf0');
scene.background = CIEL;
scene.fog = new THREE.Fog(CIEL, 150, 700);
const camera = new THREE.PerspectiveCamera(70, 1, 0.05, 3000);
camera.rotation.order = 'YXZ';

function texture() { // petit grain 16×16 avec un liseré : l'aspect « bloc » sans textures du jeu
  const c = document.createElement('canvas'); c.width = c.height = 16;
  const g = c.getContext('2d'); const im = g.createImageData(16, 16);
  let s = 7;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 256; i++) {
    const x = i % 16, y = (i / 16) | 0;
    let v = 215 + rnd() * 40;
    if (x === 0 || y === 0) v *= 0.86;
    if (x === 15 || y === 15) v *= 0.92;
    im.data.set([v, v, v, 255], i * 4);
  }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestMipmapLinearFilter;
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
const TEX = texture();
const U = { uT: { value: 1e9 }, uChute: { value: 7 } };
function materiau(opts) {
  const m = new THREE.MeshBasicMaterial({ vertexColors: true, map: TEX, ...opts });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uT = U.uT; sh.uniforms.uChute = U.uChute;
    sh.vertexShader = 'attribute float aOrdre;\nuniform float uT;\nuniform float uChute;\n' +
      sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
        float tt = clamp((uT - aOrdre) / 0.45, 0.0, 1.0);
        transformed.y += (1.0 - tt) * (1.0 - tt) * uChute;
        if (uT < aOrdre) transformed = vec3(0.0, -10000.0, 0.0);`);
  };
  return m;
}
let MAT = materiau({});
let MAT_T = materiau({ transparent: true, opacity: 0.55, depthWrite: false, side: THREE.DoubleSide });
let ATLAS = null; // {tex, cols, lignes} quand les textures du jeu sont chargées
async function chargerAtlas(t) {
  if (!t || !t.actif) return;
  const tex = await new THREE.TextureLoader().loadAsync('/api/atlas.png?' + Date.now());
  tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.generateMipmaps = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  ATLAS = { tex, cols: t.atlas.cols, lignes: t.atlas.lignes };
  MAT = materiau({ map: tex, alphaTest: 0.5 });
  MAT_T = materiau({ map: tex, transparent: true, depthWrite: false });
  try { // sol infini : la vraie texture du dessus de l'herbe, teintée
    const herbe = await info('minecraft:grass_block');
    const t = herbe.modele[0].el.map((e) => e.faces.up && e.faces.up[0]).find(Boolean);
    const T = tex.image.width / ATLAS.cols, c = document.createElement('canvas');
    c.width = c.height = T;
    c.getContext('2d').drawImage(tex.image, (t % ATLAS.cols) * T, Math.floor(t / ATLAS.cols) * T, T, T, 0, 0, T, T);
    const st = new THREE.CanvasTexture(c);
    st.magFilter = THREE.NearestFilter; st.colorSpace = THREE.SRGBColorSpace;
    st.wrapS = st.wrapT = THREE.RepeatWrapping; st.repeat.set(4000, 4000);
    solMesh.material.map = st; solMesh.material.color.set(herbe.teinte || '#91bd59');
  } catch (e) { solMesh.material.map = null; }
  solMesh.material.needsUpdate = true;
}
// coordonnées dans l'atlas (tuile t, u/v en pixels 0..16 du modèle)
function uvAtlas(t, u, v) {
  u = Math.min(15.98, Math.max(0.02, u)); v = Math.min(15.98, Math.max(0.02, v));
  return [((t % ATLAS.cols) + u / 16) / ATLAS.cols, 1 - (Math.floor(t / ATLAS.cols) + v / 16) / ATLAS.lignes];
}
function styleIcone(el, p) {
  el.style.background = p.couleur;
  const t = ATLAS && p.modele && icone(p.modele);
  if (!t) return;
  el.style.backgroundImage = 'url(/api/atlas.png)';
  el.style.backgroundSize = `${ATLAS.cols * 100}% ${ATLAS.lignes * 100}%`;
  el.style.backgroundPosition = `${(t % ATLAS.cols) / (ATLAS.cols - 1) * 100}% ${Math.floor(t / ATLAS.cols) / Math.max(1, ATLAS.lignes - 1) * 100}%`;
  el.style.imageRendering = 'pixelated';
}
function icone(m) {
  for (const part of m) for (const e of part.el) for (const d of ['north', 'south', 'up', 'east']) if (e.faces[d] && e.faces[d][0]) return e.faces[d][0];
  return 0;
}

const solMesh = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000),
  new THREE.MeshBasicMaterial({ color: '#6f9e45', map: TEX.clone() }));
solMesh.material.map.repeat.set(4000, 4000);
solMesh.rotation.x = -Math.PI / 2;
scene.add(solMesh);

const surbrillance = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(1.01, 1.01, 1.01)),
  new THREE.LineBasicMaterial({ color: 0x111111 }));
surbrillance.visible = false;
scene.add(surbrillance);

// ------------------------------------------------- maillage par tronçons
const troncons = new Map(); // "cx,cz" -> {o: Mesh, t: Mesh}
const sales = new Set();

function cache(x, y, z, o, k) { // la face tournée vers (x,y,z) est-elle cachée ?
  if (y < 0) return true;
  if (!dedans(x, y, z) || y > coupe) return false;
  const i = I(x, y, z), k2 = vox[i];
  if (!k2) return false;
  const p = pal[k2 - 1];
  if (p.opaque) return ordre[i] <= o;
  return p.transparent && pal[k - 1].nom === p.nom;
}
const TEINTE = [[0.6, 0.6], [1, 0.5], [0.8, 0.8]]; // [axe][+,-]
const COINS_P = [[0, 0], [1, 0], [1, 1], [0, 1]], COINS_N = [[0, 0], [0, 1], [1, 1], [1, 0]];
const couleurs = new Map();
function couleur(hex) {
  if (!couleurs.has(hex)) couleurs.set(hex, new THREE.Color(hex));
  return couleurs.get(hex);
}
function hash(x, y, z) { let h = (x * 374761393 + y * 668265263 + z * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }

// --- vrais modèles Minecraft (elements des fichiers models/block/*.json)
const DIRS = { down: [0, -1, 0], up: [0, 1, 0], north: [0, 0, -1], south: [0, 0, 1], west: [-1, 0, 0], east: [1, 0, 0] };
function coinsFace(d, f, t) { // [haut-gauche, bas-gauche, bas-droite, haut-droite] vus de l'extérieur
  const [x0, y0, z0] = f, [x1, y1, z1] = t;
  switch (d) {
    case 'north': return [[x1, y1, z0], [x1, y0, z0], [x0, y0, z0], [x0, y1, z0]];
    case 'south': return [[x0, y1, z1], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1]];
    case 'west': return [[x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1]];
    case 'east': return [[x1, y1, z1], [x1, y0, z1], [x1, y0, z0], [x1, y1, z0]];
    case 'up': return [[x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0]];
    default: return [[x0, y0, z1], [x0, y0, z0], [x1, y0, z0], [x1, y0, z1]];
  }
}
function uvDefaut(d, f, t) {
  const [x0, y0, z0] = f, [x1, y1, z1] = t;
  return { north: [16 - x1, 16 - y1, 16 - x0, 16 - y0], south: [x0, 16 - y1, x1, 16 - y0],
    west: [z0, 16 - y1, z1, 16 - y0], east: [16 - z1, 16 - y1, 16 - z0, 16 - y0],
    up: [x0, z0, x1, z1], down: [x0, 16 - z1, x1, 16 - z0] }[d];
}
function tourner(p, axe, deg, c) { // rotation autour d'un axe passant par c
  if (!deg) return p;
  const r = deg * Math.PI / 180, cs = Math.cos(r), sn = Math.sin(r);
  const x = p[0] - c[0], y = p[1] - c[1], z = p[2] - c[2];
  if (axe === 'x') return [p[0], y * cs - z * sn + c[1], y * sn + z * cs + c[2]];
  if (axe === 'y') return [x * cs + z * sn + c[0], p[1], -x * sn + z * cs + c[2]];
  return [x * cs - y * sn + c[0], x * sn + y * cs + c[1], p[2]];
}
const CENTRE = [8, 8, 8], ZERO = [0, 0, 0];
function emettreModele(b, x, y, z, p, k, o) {
  const tint = p.teinte ? couleur(p.teinte) : null;
  for (const part of p.modele) for (const e of part.el) {
    const r = e.rot;
    for (const d in e.faces) {
      const [t, uvF, cull, teint, rotF] = e.faces[d];
      let n = DIRS[d];
      n = tourner(tourner(n, 'x', -part.x, ZERO), 'y', -part.y, ZERO).map(Math.round);
      if (cull) {
        const c = tourner(tourner(DIRS[cull], 'x', -part.x, ZERO), 'y', -part.y, ZERO).map(Math.round);
        if (cache(x + c[0], y + c[1], z + c[2], o, k)) continue;
      }
      const uv = uvF || uvDefaut(d, e.de, e.a);
      const uvs = [[uv[0], uv[1]], [uv[0], uv[3]], [uv[2], uv[3]], [uv[2], uv[1]]];
      const dec = ((rotF || 0) / 90) | 0;
      let ombre = 1;
      if (e.ombre !== false) ombre = n[1] > 0 ? 1 : n[1] < 0 ? 0.5 : n[2] ? 0.8 : 0.6;
      const tt = teint && tint ? tint : null;
      const base = b.p.length / 3, ao = [];
      const coins = coinsFace(d, e.de, e.a);
      for (let c = 0; c < 4; c++) {
        let q = coins[c];
        if (r) q = tourner(q, r.axis, r.angle, r.origin);
        q = tourner(tourner(q, 'x', -part.x, CENTRE), 'y', -part.y, CENTRE);
        b.p.push(x + q[0] / 16, y + q[1] / 16, z + q[2] / 16);
        let f = 3;
        if (p.opaque && cull) { // occlusion ambiante des cubes pleins
          const a = n[0] ? 0 : n[1] ? 1 : 2, u = (a + 1) % 3, v = (a + 2) % 3;
          const nb = [x + n[0], y + n[1], z + n[2]];
          const cu = q[u] > 8, cv = q[v] > 8;
          const s1 = [...nb], s2 = [...nb]; s1[u] += cu ? 1 : -1; s2[v] += cv ? 1 : -1;
          const cc = [...s1]; cc[v] += cv ? 1 : -1;
          const a1 = plein(...s1), a2 = plein(...s2);
          f = a1 && a2 ? 0 : 3 - a1 - a2 - plein(...cc);
        }
        ao.push(f);
        const l = ombre * OMBRE[f];
        if (tt) b.c.push(tt.r * l, tt.g * l, tt.b * l); else b.c.push(l, l, l);
        const [uu, vv] = uvs[(c + dec) % 4];
        b.u.push(...uvAtlas(t, uu, vv));
        b.o.push(o);
      }
      if (ao[0] + ao[2] < ao[1] + ao[3]) b.i.push(base + 1, base + 2, base + 3, base + 1, base + 3, base);
      else b.i.push(base, base + 1, base + 2, base, base + 2, base + 3);
    }
  }
}

function construireTroncon(cx, cz) {
  const B = [{ p: [], c: [], u: [], o: [], i: [] }, { p: [], c: [], u: [], o: [], i: [] }];
  const yHaut = Math.min(Y - 1, coupe);
  for (let y = 0; y <= yHaut; y++)
    for (let z = cz * CH; z < Math.min(Z, cz * CH + CH); z++)
      for (let x = cx * CH; x < Math.min(X, cx * CH + CH); x++) {
        const id = I(x, y, z), k = vox[id];
        if (!k) continue;
        const p = pal[k - 1];
        if (p.vide) continue;
        const o = ordre[id];
        if (ATLAS && p.modele) { emettreModele(B[p.translucide ? 1 : 0], x, y, z, p, k, o); continue; }
        const b = B[(ATLAS ? p.translucide : p.transparent) ? 1 : 0];
        const col = couleur(p.couleur), j = (p.lumiere ? 1.25 : 0.93) + hash(x, y, z) * 0.12;
        const pos = [x, y, z];
        const boites = p.boites, entier = boites.length === 1 && boites[0][4] === 1 && boites[0][0] === 0 &&
          boites[0][1] === 0 && boites[0][2] === 0 && boites[0][3] === 1 && boites[0][5] === 1;
        for (const bx of boites) {
          const lo = [bx[0], bx[1], bx[2]], hi = [bx[3], bx[4], bx[5]];
          for (let a = 0; a < 3; a++) for (const s of [1, -1]) {
            const bord = s > 0 ? hi[a] === 1 : lo[a] === 0;
            const nb = [x, y, z]; nb[a] += s;
            if (bord && cache(nb[0], nb[1], nb[2], o, k)) continue;
            const u = (a + 1) % 3, v = (a + 2) % 3, coins = s > 0 ? COINS_P : COINS_N;
            const base = b.p.length / 3, ao = [];
            for (const [cu, cv] of coins) {
              const q = [0, 0, 0];
              q[a] = s > 0 ? hi[a] : lo[a]; q[u] = cu ? hi[u] : lo[u]; q[v] = cv ? hi[v] : lo[v];
              b.p.push(pos[0] + q[0], pos[1] + q[1], pos[2] + q[2]);
              let f = 3;
              if (entier) {
                const s1 = [...nb], s2 = [...nb]; s1[u] += cu ? 1 : -1; s2[v] += cv ? 1 : -1;
                const cc = [...s1]; cc[v] += cv ? 1 : -1;
                const a1 = plein(...s1), a2 = plein(...s2);
                f = a1 && a2 ? 0 : 3 - a1 - a2 - plein(...cc);
              }
              ao.push(f);
              const t = TEINTE[a][s > 0 ? 0 : 1] * j * OMBRE[f];
              b.c.push(col.r * t, col.g * t, col.b * t);
              if (ATLAS) b.u.push(...uvAtlas(0, q[u] * 16, q[v] * 16)); else b.u.push(q[u], q[v]);
              b.o.push(o);
            }
            if (ao[0] + ao[2] < ao[1] + ao[3]) b.i.push(base + 1, base + 2, base + 3, base + 1, base + 3, base);
            else b.i.push(base, base + 1, base + 2, base, base + 2, base + 3);
          }
        }
      }
  const cle = cx + ',' + cz;
  const ancien = troncons.get(cle);
  if (ancien) for (const m of [ancien.o, ancien.t]) if (m) { scene.remove(m); m.geometry.dispose(); }
  const res = {};
  B.forEach((b, n) => {
    if (!b.i.length) return;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(b.p, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(b.c, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(b.u, 2));
    g.setAttribute('aOrdre', new THREE.Float32BufferAttribute(b.o, 1));
    g.setIndex(b.i);
    g.computeBoundingSphere();
    g.boundingSphere.radius += U.uChute.value;
    const m = new THREE.Mesh(g, n ? MAT_T : MAT);
    if (n) m.renderOrder = 1;
    scene.add(m);
    res[n ? 't' : 'o'] = m;
  });
  troncons.set(cle, res);
}
function toutReconstruire() {
  for (const t of troncons.values()) for (const m of [t.o, t.t]) if (m) { scene.remove(m); m.geometry.dispose(); }
  troncons.clear();
  for (let cx = 0; cx * CH < X; cx++) for (let cz = 0; cz * CH < Z; cz++) construireTroncon(cx, cz);
}
function salir(x, z) {
  for (const [dx, dz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const cx = Math.floor((x + dx) / CH), cz = Math.floor((z + dz) / CH);
    if (cx >= 0 && cz >= 0 && cx * CH < X && cz * CH < Z) sales.add(cx + ',' + cz);
  }
}

// ---------------------------------------------------------------- chargement
function decoder(b64) {
  const s = atob(b64), u = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
  return new Uint16Array(u.buffer);
}
function encoder(arr) {
  const u = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength);
  let s = '';
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
  return btoa(s);
}

function calculerOrdre() {
  const D = +$('duree').value;
  maxY = 1;
  for (let i = 0; i < vox.length; i++) if (vox[i] && !pal[vox[i] - 1].vide) maxY = Math.max(maxY, Math.floor(i / (X * Z)));
  const cx = X / 2, cz = Z / 2, r = Math.hypot(cx, cz) || 1;
  for (let y = 0; y < Y; y++) for (let z = 0; z < Z; z++) for (let x = 0; x < X; x++) {
    const i = I(x, y, z);
    ordre[i] = D * (0.78 * y / maxY + 0.17 * Math.hypot(x - cx, z - cz) / r + 0.05 * hash(x, y, z));
  }
}

function charger(d) {
  [X, Y, Z] = d.taille;
  vox = decoder(d.blocs);
  ordre = new Float32Array(vox.length);
  pal = []; palIndex.clear();
  d.infos.forEach((inf) => { ajouterPalette(inf); infosCache.set(inf.id, inf); });
  meta = d.meta || {};
  sol = !!meta.sol;
  solMesh.position.set(X / 2, sol ? 0.88 : -0.005, Z / 2);
  if (d.nom) $('nom').value = d.nom;
  historique.length = 0; refaire.length = 0;
  calculerOrdre();
  $('coupe').max = Y; $('coupe').value = Y; coupe = Infinity; $('coupe-val').textContent = 'tout';
  toutReconstruire();
  U.uT.value = 0;
  orbite.cible.set(X / 2, maxY * 0.36, Z / 2);
  orbite.dist = Math.max(X, Z, maxY * 1.4) * 1.15;
  scene.fog.near = orbite.dist * 1.5; scene.fog.far = orbite.dist * 5 + 200;
  remplirBarre();
  resume();
}
function resume(extra = '') {
  let n = 0;
  for (let i = 0; i < vox.length; i++) if (vox[i] && !pal[vox[i] - 1].vide) n++;
  etat(`${$('nom').value} · ${X}×${Y}×${Z} · ${n.toLocaleString('fr-FR')} blocs${extra ? '\n' + extra : ''}`);
}
function exporterVolume() {
  return { nom: $('nom').value, taille: [X, Y, Z], palette: pal.map((p) => p.id), blocs: encoder(vox), meta };
}

// ---------------------------------------------------------------- édition
const historique = [], refaire = [];
let airK = 0;
function poser(x, y, z, k, groupe) {
  if (y >= Y) agrandir(y + 1);
  const i = I(x, y, z);
  groupe.push([x, y, z, vox[i], k]);
  vox[i] = k; ordre[i] = -1;
  salir(x, z);
}
function agrandir(h) { // ajoute des couches en hauteur (l'ordre x,z,y le permet sans recopie)
  h = Math.min(h + 4, 384);
  const v = new Uint16Array(X * Z * h); v.set(vox); vox = v;
  const o = new Float32Array(X * Z * h); o.set(ordre); ordre = o;
  Y = h; $('coupe').max = Y; if (coupe === Infinity) $('coupe').value = Y;
}
function air() {
  if (!airK) airK = ajouterPalette({ id: 'minecraft:air', nom: 'air', couleur: '#000000', boites: [], vide: true, opaque: false, transparent: false, traversable: true });
  return airK;
}
function appliquer(groupe, inverse) {
  for (const [x, y, z, avant, apres] of inverse ? [...groupe].reverse() : groupe) {
    const i = I(x, y, z); vox[i] = inverse ? avant : apres; ordre[i] = -1; salir(x, z);
  }
}
function annuler() { const g = historique.pop(); if (g) { appliquer(g, true); refaire.push(g); } }
function retablir() { const g = refaire.pop(); if (g) { appliquer(g, false); historique.push(g); } }
function valider(g) { if (g.length) { historique.push(g); refaire.length = 0; if (historique.length > 500) historique.shift(); } }

function casser(cible) {
  if (!cible || cible.sol) return;
  const g = [], p = cible.info;
  poser(cible.x, cible.y, cible.z, air(), g);
  if (p.nom.endsWith('_door')) for (const dy of [-1, 1]) {
    const q = infoA(cible.x, cible.y + dy, cible.z);
    if (q && q.nom === p.nom) poser(cible.x, cible.y + dy, cible.z, air(), g);
  }
  valider(g);
}
function regard() {
  const d = new THREE.Vector3(); camera.getWorldDirection(d);
  return Math.abs(d.x) > Math.abs(d.z) ? (d.x > 0 ? 'east' : 'west') : (d.z > 0 ? 'south' : 'north');
}
const OPP = { north: 'south', south: 'north', east: 'west', west: 'east' };
async function placer(cible) {
  if (!cible) return;
  const x = cible.x + cible.n[0], y = cible.y + cible.n[1], z = cible.z + cible.n[2];
  if (x < 0 || z < 0 || x >= X || z >= Z || y < 0) { etat('Hors de la zone de construction.', true); return; }
  if (y > coupe) { etat('Au-dessus de la coupe : remonte le curseur « Voir l\'intérieur ».', true); return; }
  if (mode === 'balade' && joueurOccupe(x, y, z)) return;
  let id = barre[choisie];
  if (!id) return;
  const base = await info(id);
  if (base.dirige) {
    const r = regard();
    const vers = /(stairs|door|trapdoor|fence_gate|bed)/.test(base.nom) ? r : OPP[r];
    id = id.replace(/facing=\w+/, 'facing=' + vers);
  }
  if (/_(slab|stairs|trapdoor)/.test(base.nom) && (cible.n[1] === -1 || (cible.n[1] === 0 && cible.fy > 0.5)))
    id = id.replace(/type=bottom/, 'type=top').replace(/half=bottom/, 'half=top');
  const k = ajouterPalette(await info(id));
  const g = [];
  poser(x, y, z, k, g);
  if (base.nom.endsWith('_door')) poser(x, y + 1, z, ajouterPalette(await info(id.replace('half=lower', 'half=upper'))), g);
  valider(g);
}

// lancer de rayon dans la grille (Amanatides & Woo)
function viser(o, d, max) {
  let x = Math.floor(o.x), y = Math.floor(o.y), z = Math.floor(o.z);
  const sx = Math.sign(d.x), sy = Math.sign(d.y), sz = Math.sign(d.z);
  const tdx = Math.abs(1 / d.x), tdy = Math.abs(1 / d.y), tdz = Math.abs(1 / d.z);
  let tx = d.x ? (sx > 0 ? x + 1 - o.x : o.x - x) * tdx : Infinity;
  let ty = d.y ? (sy > 0 ? y + 1 - o.y : o.y - y) * tdy : Infinity;
  let tz = d.z ? (sz > 0 ? z + 1 - o.z : o.z - z) * tdz : Infinity;
  let n = [0, 0, 0], t = 0;
  for (let pas = 0; pas < 2000 && t <= max; pas++) {
    if (y < 0 && x >= 0 && z >= 0 && x < X && z < Z && !sol) return { x, y, z, n: [0, 1, 0], sol: true, fy: 0 };
    const p = infoA(x, y, z);
    if (p && !p.vide && !p.fluide) return { x, y, z, n, info: p, fy: o.y + d.y * t - y };
    if (y < -1 && sy <= 0) return null;
    if (tx < ty && tx < tz) { x += sx; t = tx; tx += tdx; n = [-sx, 0, 0]; }
    else if (ty < tz) { y += sy; t = ty; ty += tdy; n = [0, -sy, 0]; }
    else { z += sz; t = tz; tz += tdz; n = [0, 0, -sz]; }
  }
  return null;
}

// ---------------------------------------------------------------- barre de blocs
let barre = Array(9).fill(null), choisie = 0;
function remplirBarre() {
  const compte = new Map();
  for (let i = 0; i < vox.length; i++) if (vox[i]) compte.set(vox[i], (compte.get(vox[i]) || 0) + 1);
  const tri = [...compte.entries()].filter(([k]) => !pal[k - 1].vide && !pal[k - 1].fluide)
    .sort((a, b) => b[1] - a[1]).map(([k]) => pal[k - 1]);
  const vus = new Set(), choix = [];
  for (const p of tri) if (!vus.has(p.nom) && choix.length < 9) { vus.add(p.nom); choix.push(p.id); }
  barre = [...choix, ...Array(9).fill(null)].slice(0, 9);
  dessinerBarre();
  dessinerNuancier(tri);
}
function dessinerBarre() {
  const h = $('hotbar'); h.innerHTML = '';
  barre.forEach((id, n) => {
    const b = document.createElement('button');
    b.className = 'case' + (n === choisie ? ' choisie' : '');
    const inf = id && infosCache.get(id);
    if (inf) styleIcone(b, inf); else b.style.background = '#2a2e35';
    b.title = inf ? inf.nom : 'vide';
    b.innerHTML = `<span>${n + 1}</span>`;
    b.onclick = () => { choisie = n; dessinerBarre(); };
    h.appendChild(b);
  });
}
async function mettreEnBarre(id) {
  await info(id);
  barre[choisie] = id; dessinerBarre();
}
let courants = [];
function dessinerNuancier(projet = []) {
  const n = $('nuancier'); n.innerHTML = '';
  const vus = new Set();
  for (const p of [...projet, ...courants]) {
    if (vus.has(p.nom) || p.vide) continue;
    vus.add(p.nom);
    if (!infosCache.has(p.id)) infosCache.set(p.id, p);
    const b = document.createElement('button');
    b.className = 'pastille'; styleIcone(b, p); b.title = p.nom;
    b.setAttribute('aria-label', p.nom);
    b.onclick = () => mettreEnBarre(p.id);
    n.appendChild(b);
  }
}
const FR = { lanterne: 'lantern', verre: 'glass', vitre: 'pane', bois: 'planks', pierre: 'stone', brique: 'brick',
  escalier: 'stairs', dalle: 'slab', porte: 'door', barriere: 'fence', laine: 'wool', tapis: 'carpet', torche: 'torch',
  coffre: 'chest', tonneau: 'barrel', feuille: 'leaves', eau: 'water', sable: 'sand', chene: 'oak', sapin: 'spruce',
  bouleau: 'birch', cerisier: 'cherry', muret: 'wall', trappe: 'trapdoor', lit: 'bed', etagere: 'bookshelf',
  fleur: 'potted', paille: 'hay', cuivre: 'copper', or: 'gold', fer: 'iron', terre: 'dirt', herbe: 'grass', bambou: 'bamboo' };
let tousBlocs = [];
$('cherche').addEventListener('input', () => {
  const q = $('cherche').value.trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const r = $('resultats'); r.innerHTML = '';
  if (q.length < 2) return;
  const mots = q.split(/\s+/).map((m) => FR[m] || FR[m.replace(/s$/, '')] || m);
  tousBlocs.filter((n) => mots.every((m) => n.includes(m))).slice(0, 40).forEach((n) => {
    const b = document.createElement('button');
    b.textContent = n;
    b.onclick = () => mettreEnBarre(n.includes(':') ? n : 'minecraft:' + n).catch((e) => etat(e.message, true));
    r.appendChild(b);
  });
});

// ---------------------------------------------------------------- caméra : vue d'ensemble
const orbite = { cible: new THREE.Vector3(), dist: 60, theta: Math.PI * 0.8, phi: 1.0 };
function placerOrbite() {
  const { cible, dist, theta, phi } = orbite;
  camera.position.set(cible.x + dist * Math.sin(phi) * Math.sin(theta), cible.y + dist * Math.cos(phi),
    cible.z + dist * Math.sin(phi) * Math.cos(theta));
  camera.lookAt(cible);
}
let souris = null, glisse = null;
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('pointerdown', (e) => {
  if (mode !== 'orbite') return;
  glisse = { x: e.clientX, y: e.clientY, b: e.button, bouge: 0 };
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', (e) => {
  const r = canvas.getBoundingClientRect();
  souris = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  if (!glisse || mode !== 'orbite') return;
  const dx = e.clientX - glisse.x, dy = e.clientY - glisse.y;
  glisse.bouge += Math.abs(dx) + Math.abs(dy); glisse.x = e.clientX; glisse.y = e.clientY;
  if (glisse.bouge < 5) return;
  if (glisse.b === 0 && !e.shiftKey) {
    orbite.theta -= dx * 0.006;
    orbite.phi = Math.min(Math.PI / 2 - 0.02, Math.max(0.08, orbite.phi - dy * 0.006));
  } else {
    const k = orbite.dist * 0.0016;
    const droite = new THREE.Vector3(Math.cos(orbite.theta), 0, -Math.sin(orbite.theta));
    const avant = new THREE.Vector3(-Math.sin(orbite.theta), 0, -Math.cos(orbite.theta));
    orbite.cible.addScaledVector(droite, -dx * k).addScaledVector(avant, dy * k);
  }
});
canvas.addEventListener('pointerup', (e) => {
  if (!glisse || mode !== 'orbite') return;
  const g = glisse; glisse = null;
  if (g.bouge >= 5) return;
  const c = viserSouris();
  if (g.b === 0) casser(c);
  else if (g.b === 2) placer(c).catch((er) => etat(er.message, true));
  else if (g.b === 1 && c && c.info) mettreEnBarre(c.info.id);
});
canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  if (mode === 'orbite') orbite.dist = Math.min(1500, Math.max(3, orbite.dist * Math.pow(1.0015, e.deltaY)));
  else { choisie = (choisie + (e.deltaY > 0 ? 1 : 8)) % 9; dessinerBarre(); }
}, { passive: false });
const rayon = new THREE.Raycaster();
function viserSouris() {
  if (!souris || !vox) return null;
  rayon.setFromCamera(souris, camera);
  return viser(rayon.ray.origin, rayon.ray.direction, 2000);
}

// ---------------------------------------------------------------- balade à la première personne
let mode = 'orbite';
const joueur = { p: new THREE.Vector3(), v: new THREE.Vector3(), yaw: 0, pitch: 0, sol: false, vol: false };
const touches = new Set();
const L = 0.3, H = 1.8, YEUX = 1.62;
function solide(x, y, z) {
  if (!dedans(x, Math.max(y, 0), z)) return y < (sol ? 1 : 0); // hors zone : le sol
  if (y < 0) return true;
  const k = vox[I(x, y, z)];
  return !!k && !pal[k - 1].traversable;
}
function collision(p) {
  for (let x = Math.floor(p.x - L); x <= Math.floor(p.x + L); x++)
    for (let y = Math.floor(p.y); y <= Math.floor(p.y + H - 0.001); y++)
      for (let z = Math.floor(p.z - L); z <= Math.floor(p.z + L); z++) if (solide(x, y, z)) return true;
  return false;
}
function joueurOccupe(x, y, z) {
  const p = joueur.p;
  return x + 1 > p.x - L && x < p.x + L && z + 1 > p.z - L && z < p.z + L && y + 1 > p.y && y < p.y + H;
}
function bouger(axe, d) {
  const p = joueur.p;
  p[axe] += d;
  if (!collision(p)) return false;
  if (axe === 'y') {
    if (d < 0) { p.y = Math.floor(p.y) + 1; joueur.sol = true; } else p.y = Math.floor(p.y + H) - H - 0.001;
    joueur.v.y = 0;
  } else {
    p[axe] -= d;
    if (joueur.sol && !joueur.vol) { // marche automatique d'un bloc
      p.y += 1.05; p[axe] += d;
      const libre = !collision(p);
      p.y -= 1.05; p[axe] -= d;
      if (libre) joueur.v.y = 7.2;
    }
  }
  return true;
}
function apparaitre() {
  joueur.p.set(X / 2, sol ? 1 : 0, Z + 4);
  joueur.v.set(0, 0, 0); joueur.yaw = 0; joueur.pitch = -0.15; joueur.vol = false;
}
function majJoueur(dt) {
  const j = joueur, av = (touches.has('KeyW') ? 1 : 0) - (touches.has('KeyS') ? 1 : 0);
  const dr = (touches.has('KeyD') ? 1 : 0) - (touches.has('KeyA') ? 1 : 0);
  const vit = j.vol ? 12 : touches.has('ShiftLeft') ? 6 : 4.3;
  const fx = -Math.sin(j.yaw), fz = -Math.cos(j.yaw), rx = Math.cos(j.yaw), rz = -Math.sin(j.yaw);
  let mx = fx * av + rx * dr, mz = fz * av + rz * dr;
  const l = Math.hypot(mx, mz) || 1;
  j.v.x = (mx / l) * vit; j.v.z = (mz / l) * vit;
  if (j.vol) j.v.y = ((touches.has('Space') ? 1 : 0) - (touches.has('ShiftLeft') || touches.has('ShiftRight') ? 1 : 0)) * vit;
  else {
    if (touches.has('Space') && j.sol) j.v.y = 8.4;
    j.v.y = Math.max(-50, j.v.y - 28 * dt);
  }
  const n = Math.ceil(Math.max(Math.abs(j.v.x), Math.abs(j.v.y), Math.abs(j.v.z)) * dt / 0.3) || 1;
  j.sol = false;
  for (let s = 0; s < n; s++) {
    bouger('x', j.v.x * dt / n); bouger('z', j.v.z * dt / n);
    if (bouger('y', j.v.y * dt / n) && j.vol) j.sol = false;
  }
  if (j.p.y < -30) apparaitre();
  camera.position.set(j.p.x, j.p.y + YEUX, j.p.z);
  camera.rotation.set(j.pitch, j.yaw, 0);
}
function changerMode(m) {
  mode = m;
  document.body.classList.toggle('balade', m === 'balade');
  $('mode-orbite').classList.toggle('actif', m === 'orbite');
  $('mode-balade').classList.toggle('actif', m === 'balade');
  if (m === 'balade') { if (vox) apparaitre(); }
  else { if (document.pointerLockElement) document.exitPointerLock(); camera.rotation.order = 'YXZ'; }
}
$('mode-orbite').onclick = () => changerMode('orbite');
$('mode-balade').onclick = () => changerMode('balade');
$('entrer-go').onclick = () => canvas.requestPointerLock();
canvas.addEventListener('click', () => { if (mode === 'balade' && !document.pointerLockElement) canvas.requestPointerLock(); });
document.addEventListener('pointerlockchange', () => document.body.classList.toggle('verrou', !!document.pointerLockElement));
document.addEventListener('mousemove', (e) => {
  if (mode !== 'balade' || !document.pointerLockElement) return;
  joueur.yaw -= e.movementX * 0.0025;
  joueur.pitch = Math.max(-1.55, Math.min(1.55, joueur.pitch - e.movementY * 0.0025));
});
document.addEventListener('mousedown', (e) => {
  if (mode !== 'balade' || !document.pointerLockElement) return;
  const d = new THREE.Vector3(); camera.getWorldDirection(d);
  const c = viser(camera.position, d, 7);
  if (e.button === 0) casser(c);
  else if (e.button === 2) placer(c).catch((er) => etat(er.message, true));
  else if (e.button === 1 && c && c.info) { e.preventDefault(); mettreEnBarre(c.info.id); }
});
const saisie = (e) => /INPUT|TEXTAREA|SELECT/.test(e.target.tagName);
document.addEventListener('keydown', (e) => {
  if (saisie(e)) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? retablir() : annuler(); return; }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') { e.preventDefault(); retablir(); return; }
  if (e.code === 'KeyB') changerMode(mode === 'balade' ? 'orbite' : 'balade');
  if (/^Digit[1-9]$/.test(e.code)) { choisie = +e.code.slice(5) - 1; dessinerBarre(); }
  if (mode === 'balade') {
    if (e.code === 'KeyF') { joueur.vol = !joueur.vol; joueur.v.y = 0; }
    if (e.code === 'Space') e.preventDefault();
    touches.add(e.code);
  }
});
document.addEventListener('keyup', (e) => touches.delete(e.code));
window.addEventListener('blur', () => touches.clear());

// ---------------------------------------------------------------- boucle
let avant = performance.now();
function boucle(t) {
  const dt = Math.min(0.05, (t - avant) / 1000); avant = t;
  U.uT.value += dt;
  if (mode === 'balade' && vox) majJoueur(dt); else placerOrbite();
  for (const c of sales) { const [cx, cz] = c.split(',').map(Number); construireTroncon(cx, cz); }
  sales.clear();
  let c = null;
  if (vox) {
    if (mode === 'balade') { const d = new THREE.Vector3(); camera.getWorldDirection(d); c = viser(camera.position, d, 7); }
    else if (!glisse) c = viserSouris();
  }
  surbrillance.visible = !!(c && c.info);
  if (surbrillance.visible) surbrillance.position.set(c.x + 0.5, c.y + 0.5, c.z + 0.5);
  $('info-bloc').textContent = c && c.info ? `${c.info.nom}  (${c.x}, ${c.y}, ${c.z})` : '';
  renderer.render(scene, camera);
  requestAnimationFrame(boucle);
}
function redimensionner() {
  const r = canvas.parentElement.getBoundingClientRect();
  renderer.setSize(r.width, r.height, false);
  camera.aspect = r.width / r.height; camera.updateProjectionMatrix();
}
new ResizeObserver(redimensionner).observe(canvas.parentElement);

// ---------------------------------------------------------------- panneau
// --- « Que veux-tu bâtir ? » : le programme est la seule source de vérité
let echelle = 'ville', REFS = {}, graine = 0;
const NOMS_TYPES = { maison: 'Maison', mairie: 'Mairie', guilde: 'Guilde', tour: 'Tour', cathedrale: 'Cathédrale ou temple', chateau: 'Château', pyramide: 'Pyramide', place: 'Place de marché' };
const GENRES = ['cathedrale', 'chateau', 'guilde', 'pyramide']; // éléments dont on choisit le genre
const NOMS_STYLES = { medieval: 'médiéval', nordique: 'nordique, viking', desert: 'désert, Égypte', grec: 'grec', marocain: 'marocain' };
const NOMS_TAILLES = { mini: 'très petit' };
const SERVICES = { mairie: 'mairie', aventuriers: 'guilde des aventuriers', marchands: 'guilde des marchands' };
const REMPARTS = { naturel: 'naturels', cercle: 'en cercle', carre: 'carrés' };
const MONUMENTS = ['cathedrale', 'chateau', 'guilde', 'pyramide', 'tour'];
function choisirEchelle(e) {
  echelle = e;
  for (const b of document.querySelectorAll('#echelles button')) b.classList.toggle('actif', b.dataset.e === e);
  $('f-batiment').hidden = e !== 'batiment';
  $('f-ensemble').hidden = e === 'batiment';
  const n = { village: 12, bourg: 25, ville: 40 };   // le nombre d'office suit l'échelle, un nombre choisi reste
  if (n[e] && Object.values(n).includes(+$('n-maisons').value)) {
    $('n-maisons').value = n[e]; $('c-remparts').checked = e !== 'village'; $('c-remparts').dispatchEvent(new Event('change'));
  }
  for (const id of ['b-guilde', 'b-mairie', 'b-petites']) $(id).hidden = e === 'village';   // jamais dans un village
  if (e === 'village') { $('c-guilde').checked = false; $('c-guilde').dispatchEvent(new Event('change')); }
  $('note-services').textContent = e === 'village' ? 'Pas de mairie ni de guilde dans un village : choisis un bourg ou une ville.' : 'La mairie et les deux petites guildes sont posées près de la place centrale.';
  remplirRefs();
}
function remplirRefs() {
  const t = echelle === 'batiment' ? $('type').value : 'ville';
  const liste = REFS[t] || [];
  const avant = $('ref').value;
  $('ref').replaceChildren(...(t === 'pyramide' || t === 'guilde' ? [] : [new Option(liste.length ? (t === 'maison' ? 'maison à colombages simple' : 'au hasard (bâtisses validées)') : '—', '')]),
    ...liste.map((r) => new Option(`${r.dediee ? '★ ' : ''}${r.nom} (${r.lieu})`, r.id)));
  $('ref').disabled = !liste.length;
  if (liste.some((r) => r.id === avant)) $('ref').value = avant;
  majTaille();
}
function majTaille() { // ★ = reconstruite à l'identique : sa taille et son style sont les siens
  const r = (REFS[$('type').value] || []).find((x) => x.id === $('ref').value);
  const fixe = echelle === 'batiment' && !!(r && r.dediee);
  const place = $('type').value === 'place';
  $('taille').disabled = fixe || place || $('type').value === 'mairie'; $('style').disabled = fixe || (echelle === 'batiment' && $('type').value === 'pyramide'); // le genre de pyramide dit déjà les blocs
  $('b-emplacements').hidden = !place;
  $('l-largeur').textContent = place ? 'Largeur' : 'Largeur max'; $('l-profondeur').textContent = place ? 'Profondeur' : 'Profondeur max';
  $('note-terrain').textContent = place ? 'Taille exacte en blocs. Vide : juste ce qu\'il faut pour les échoppes, avec 7 blocs entre deux comptoirs.'
    : 'En blocs, pour tenir dans ton terrain. Laisse vide si tu as la place.';
  $('note-ref').hidden = !fixe;
}
$('ref').addEventListener('change', majTaille);
document.querySelectorAll('#echelles button').forEach((b) => { b.onclick = () => choisirEchelle(b.dataset.e); });
$('type').addEventListener('change', remplirRefs);
for (const m of [...MONUMENTS, 'remparts']) {
  const c = $('c-' + m), n = $(m === 'remparts' ? 'forme' : 'n-' + m);
  const maj = () => { n.disabled = !c.checked; if ($('g-' + m)) $('g-' + m).hidden = !c.checked; };
  c.addEventListener('change', maj); maj();
}
function programme() {
  const p = { echelle, style: $('style').value, graine, nom: '' };
  if (echelle === 'batiment') {
    Object.assign(p, { type: $('type').value, taille: $('taille').value, reference: $('ref').value || null,
      largeur: +$('largeur').value || null, profondeur: +$('profondeur').value || null });
    if (p.type === 'place') { p.emplacements = +$('emplacements').value || null; p.nom = `place_${p.style}`; }
    else if (p.type === 'mairie') { p.taille = 'petit'; p.nom = `mairie_${p.style}`; }
    else if (p.type === 'guilde') p.nom = `guilde_${p.reference === 'marchands' ? 'marchands_' : ''}${p.style}_${p.taille}`;
    else p.nom = !$('note-ref').hidden ? p.reference : `${p.type}_${p.reference || p.style}_${p.taille}`;
  } else {
    p.type = echelle; p.taille = 'moyen';
    p.maisons = Math.max(1, +$('n-maisons').value || 1); p.n = p.maisons;
    for (const m of MONUMENTS) p[m] = $('c-' + m).checked ? Math.max(1, +$('n-' + m).value || 1) : 0;
    p.ref_cathedrale = $('g-cathedrale').value; p.ref_chateau = $('g-chateau').value; p.style_guilde = $('g-guilde').value; p.ref_pyramide = $('g-pyramide').value;
    if (echelle === 'village') p.guilde = 0;
    p.sans = [...($('c-mairie').checked ? [] : ['mairie']), ...($('c-petites').checked ? [] : ['aventuriers', 'marchands'])];
    p.remparts = $('c-remparts').checked ? $('forme').value : 'aucun';
    p.reference = $('ref').value || null;
    p.nom = `${echelle}_${p.style}_${p.maisons}`;
  }
  return p;
}
function remplirDepuis(p) { // la phrase comprise remplit le formulaire
  choisirEchelle(p.echelle);
  $('style').value = p.style;
  if (p.echelle === 'batiment') { $('type').value = p.type; if ([...$('taille').options].some((o) => o.value === p.taille)) $('taille').value = p.taille;
    $('largeur').value = p.largeur || ''; $('profondeur').value = p.profondeur || ''; if (p.type === 'place') $('emplacements').value = p.emplacements || ''; remplirRefs(); }
  else {
    $('n-maisons').value = p.maisons;
    for (const m of MONUMENTS) { $('c-' + m).checked = p[m] > 0; if (p[m]) $('n-' + m).value = p[m]; $('c-' + m).dispatchEvent(new Event('change')); }
    $('g-cathedrale').value = p.ref_cathedrale || ''; $('g-chateau').value = p.ref_chateau || ''; $('g-guilde').value = p.style_guilde || ''; $('g-pyramide').value = p.ref_pyramide || 'egyptienne';
    $('c-mairie').checked = !(p.sans || []).includes('mairie'); $('c-petites').checked = !(p.sans || []).includes('marchands');
    const r = p.remparts || (p.echelle === 'village' ? 'aucun' : 'naturel');
    $('c-remparts').checked = r !== 'aucun'; if (r !== 'aucun') $('forme').value = r;
    $('c-remparts').dispatchEvent(new Event('change'));
  }
  if (p.reference || !['pyramide', 'guilde'].includes(p.type)) $('ref').value = p.reference || '';
  majTaille();
  graine = p.graine || 0;
}
async function occupe(bouton, fn) {
  bouton.disabled = true;
  try { await fn(); } catch (e) { etat(e.message, true); } finally { bouton.disabled = false; }
}
function decrire(c) {
  const n = (c.details || {}).lits;
  return decrireSeul(c) + (n === undefined ? '' : ` · ${n} lit${n > 1 ? 's' : ''}`);
}
function decrireSeul(c) {
  const det = c.details || {};
  const mons = (det.monuments || []).map(([t, r]) => (NOMS_TYPES[t] || t) + (r ? ` (inspiré de ${r})` : '')).join(', ');
  if (c.taille === 'unique') return `${c.inspire}, reconstruit pour lui-même`;
  if (c.type === 'place') return `Place de marché ${c.style} de ${c.taille} · ${(det.emplacements || []).length} emplacements d'échoppes`;
  if (c.type === 'maison' && c.inspire) return `${c.inspire} ${c.style}`;
  if (c.type === 'mairie') return `Mairie ${c.style}`;
  if (c.type === 'guilde') return `${c.taille === 'mini' ? 'Très petite g' : 'G'}uilde des ${c.reference === 'marchands' ? 'marchands' : 'aventuriers'} ${c.style}`;
  if (c.type === 'pyramide') return `Pyramide ${c.reference === 'maya' ? 'maya' : 'égyptienne'}, taille ${c.taille}, d'après « ${c.inspire} »`;
  if (c.echelle === 'batiment') return `${NOMS_TYPES[c.type] || c.type} ${c.style} ${c.taille}` + (c.inspire ? `, inspiré de ${c.inspire}` : '');
  return `${c.echelle} ${c.style} · ${det.maisons ?? c.maisons} maisons` + (mons ? ` · ${mons}` : '') + ((det.services || []).length ? ' · près de la place : ' + det.services.map((s) => SERVICES[s.type]).join(', ') : '') +
    (c.remparts && c.remparts !== 'aucun' ? ` · remparts ${REMPARTS[c.remparts]}` : '') +
    (c.inspire ? ` · maisons inspirées de ${c.inspire}` : '');
}
async function batir(demande) {
  etat('Construction du plan…');
  const d = typeof demande === 'string'
    ? await api('/api/generer?phrase=' + encodeURIComponent(demande))
    : await api('/api/batir', demande);
  const c = d.compris;
  d.nom = c.nom;
  charger(d);
  if (typeof demande === 'string') remplirDepuis(c);
  resume(decrire(c));
}
const generer = batir;
$('generer').onclick = () => occupe($('generer'), () => batir(programme()));
$('variante').onclick = () => occupe($('variante'), () => { graine = Math.floor(Math.random() * 1e6); return batir(programme()); });
$('bat-phrase').onclick = () => occupe($('bat-phrase'), () => batir($('phrase').value));
$('rejouer').onclick = () => { if (!vox) return; calculerOrdre(); toutReconstruire(); U.uT.value = 0; };
$('duree').addEventListener('input', () => { $('duree-val').textContent = $('duree').value; });
let coupeEnAttente = false;
$('coupe').addEventListener('input', () => {
  const v = +$('coupe').value;
  coupe = v >= Y ? Infinity : v;
  $('coupe-val').textContent = coupe === Infinity ? 'tout' : v;
  if (!coupeEnAttente && vox) { coupeEnAttente = true; requestAnimationFrame(() => { toutReconstruire(); coupeEnAttente = false; }); }
});
$('enregistrer').onclick = () => occupe($('enregistrer'), async () => {
  const r = await api('/api/enregistrer', exporterVolume());
  resume('enregistré dans ' + r.chemin); await listes();
});
$('ouvrir').onclick = () => occupe($('ouvrir'), async () => {
  const nom = $('ouvrir-liste').value; if (!nom) return;
  etat('Ouverture…');
  const d = await api('/api/ouvrir?nom=' + encodeURIComponent(nom));
  d.nom = d.nom || nom;
  charger(d);
});
for (const [id, publier] of [['exporter', false], ['publier', true]])
  $(id).onclick = () => occupe($(id), async () => {
    etat(publier ? 'Publication (avec aperçus)…' : 'Export…');
    const r = await api('/api/exporter', { ...exporterVolume(), publier });
    resume(`Prêt dans ${r.dossier}\nDans Minecraft : copier le datapack dans saves/<monde>/datapacks/, /reload puis ${r.commande}`);
  });
async function listes() {
  const l = await api('/api/liste');
  const sel = $('ouvrir-liste'); sel.innerHTML = '';
  for (const [titre, noms] of [['Mes projets', l.projets], ['Modèles', l.modeles]]) {
    if (!noms.length) continue;
    const g = document.createElement('optgroup'); g.label = titre;
    for (const n of noms) g.appendChild(new Option(n, n));
    sel.appendChild(g);
  }
  return l;
}
async function demarrer() {
  const l = await listes();
  await chargerAtlas(l.textures).catch((e) => console.warn(e));
  afficherTextures(l.textures);
  $('type').replaceChildren(...Object.entries(NOMS_TYPES).map(([v, n]) => new Option(n, v)));
  for (const [id, vals] of [['style', l.styles], ['taille', l.tailles]])
    $(id).replaceChildren(...vals.map((v) => new Option(NOMS_STYLES[v] || NOMS_TAILLES[v] || v, v)));
  $('type').value = 'chateau'; $('style').value = 'medieval'; $('taille').value = 'grand';
  REFS = l.references || {};
  for (const m of GENRES) {
    if (m === 'pyramide') { $('g-pyramide').replaceChildren(...REFS.pyramide.map((r) => new Option(`${r.nom} (${r.lieu})`, r.id))); continue; }
    const groupe = (nom, opts) => { const o = document.createElement('optgroup'); o.label = nom; o.append(...opts); return o; };
    $('g-' + m).replaceChildren(new Option('comme le reste', ''), groupe('Style', l.styles.map((v) => new Option(NOMS_STYLES[v] || v, v))),
      ...(REFS[m] && m !== 'guilde' ? [groupe('Bâtisse validée', REFS[m].map((r) => new Option(`${r.dediee ? '★ ' : ''}${r.nom}`, r.id)))] : []));
  }
  choisirEchelle('ville');
  const b = await api('/api/blocs');
  courants = b.courants; tousBlocs = b.tous;
  $('n-maisons').value = 25; $('c-cathedrale').checked = true; $('c-cathedrale').dispatchEvent(new Event('change'));
  await batir(programme());
}
function afficherTextures(t) {
  $('textures-etat').textContent = t.actif ? 'Vrais blocs : ' + t.source : 'Couleurs approchées. ' + (t.erreur || '');
}
$('textures-ok').onclick = () => occupe($('textures-ok'), async () => {
  const t = await api('/api/textures', { chemin: $('textures-chemin').value });
  afficherTextures(t);
  if (t.actif) location.reload();
});
async function verifierMaj() {
  const m = await api('/api/maj');
  $('version').textContent = m.actuelle === 'dev' ? '' : 'v' + m.actuelle;
  if (!m.nouvelle) return;
  $('maj').hidden = false;
  $('maj-texte').textContent = `Nouvelle version ${m.nouvelle} (tu as la ${m.actuelle})` + (m.notes ? ` : ${m.notes}` : '.');
  const installer = async () => {
    if (!m.auto) { window.open(m.lien); return; }
    $('maj-go').hidden = true;
    $('maj-texte').textContent = `Mise à jour vers la ${m.nouvelle}… l'atelier se ferme et se relance tout seul dans quelques secondes.`;
    await api('/api/maj', { url: m.url });
  };
  $('maj-go').onclick = () => occupe($('maj-go'), installer);
  if (m.auto) installer().catch((e) => { $('maj-go').hidden = false; etat(e.message, true); }); // automatique
}
verifierMaj().catch(() => {});
redimensionner();
requestAnimationFrame(boucle);
demarrer().catch((e) => etat(e.message, true));

// accès pour les tests automatisés
window.atelier = { get X() { return X; }, get Y() { return Y; }, get Z() { return Z; }, U, orbite, joueur, touches, changerMode, generer,
  annuler, viser, casser, placer, exporterVolume, get triangles() { return renderer.info.render.triangles; } };
