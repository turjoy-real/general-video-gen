#!/usr/bin/env node
// Play the other users while you record: they sign in, reply, accept, and move along a route through
// your app's own API, on a timeline that starts when you press Enter (or at once with --now).
//
//   node actors/actors.mjs actors/example.json [--now] [--dry]
//
// No dependencies (Node 18+ fetch). Point it only at your own test backend, never at production or
// real users' accounts.
//
// Scenario file:
// {
//   "base": "http://localhost:8080",            // API root; ${ENV_VAR} works anywhere in strings
//   "headers": { "Content-Type": "application/json" },
//   "vars": { "trip": "${TRIP_ID}" },            // shared values, usable as ${trip}
//   "actors": {
//     "maya": {
//       "login": { "method": "POST", "path": "/auth/login", "body": { "user": "maya", "code": "${CODE}" },
//                  "token": "accessToken" },     // JSON path to the token in the reply
//       "auth": "Bearer ${token}"                // Authorization header for this actor's calls
//     }
//   },
//   "steps": [
//     { "at": 2, "actor": "maya", "method": "POST", "path": "/trips/${trip}/messages", "body": { "text": "On my way!" } },
//     { "at": 5, "actor": "maya", "move": {
//         "method": "POST", "path": "/trips/${trip}/location", "body": { "lat": "${lat}", "lng": "${lng}" },
//         "route": [[27.04, 88.26], [27.05, 88.27]],   // lat,lng points to follow
//         "kmh": 40, "every": 2, "speedup": 4 } }     // send every 2 s; move 4x faster than kmh
//   ]
// }
// A step may "save": { "name": "json.path" } from its reply, for later steps to use as ${name}.
import { readFileSync } from 'node:fs';
import readline from 'node:readline/promises';

const [file, ...flags] = process.argv.slice(2);
if (!file) { console.error('usage: node actors/actors.mjs <scenario.json> [--now] [--dry]'); process.exit(2); }
const S = JSON.parse(readFileSync(file, 'utf8'));
const dry = flags.includes('--dry');
const vars = { ...process.env };
const sub = (v, extra = {}) => {
  if (typeof v === 'string') {
    const whole = v.match(/^\$\{(\w+)\}$/);
    if (whole && typeof extra[whole[1]] === 'number') return extra[whole[1]];  // keep numbers numeric
    return v.replace(/\$\{(\w+)\}/g, (_, k) => String(extra[k] ?? vars[k] ?? ''));
  }
  if (Array.isArray(v)) return v.map((x) => sub(x, extra));
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, sub(x, extra)]));
  return v;
};
const pick = (o, path) => path.split('.').reduce((a, k) => (a == null ? a : a[k]), o);
for (const [k, v] of Object.entries(S.vars || {})) vars[k] = sub(v);
const base = sub(S.base);
const t0 = () => ((Date.now() - start) / 1000).toFixed(1).padStart(5);
let start = Date.now();

async function call(actor, req, extra = {}) {
  const a = S.actors?.[actor] || {};
  const headers = { ...sub(S.headers || {}), ...(a.token ? { Authorization: sub(a.auth || 'Bearer ${token}', { token: a.token }) } : {}) };
  const url = base + sub(req.path, extra);
  const body = req.body ? JSON.stringify(sub(req.body, extra)) : undefined;
  if (dry) { console.log(`${t0()}s ${actor} ${req.method || 'GET'} ${url} ${body || ''}`); return {}; }
  const r = await fetch(url, { method: req.method || 'GET', headers, body });
  const text = await r.text();
  let json = {};
  try { json = text ? JSON.parse(text) : {}; } catch { json = { text }; }
  console.log(`${t0()}s ${actor} ${req.method || 'GET'} ${req.path} -> ${r.status}`);
  if (!r.ok) console.log(`        ${text.slice(0, 200)}`);
  for (const [name, path] of Object.entries(req.save || {})) vars[name] = pick(json, path);
  return json;
}

function km(a, b) {
  const R = 6371, d = Math.PI / 180;
  const x = Math.sin(((b[0] - a[0]) * d) / 2) ** 2 + Math.cos(a[0] * d) * Math.cos(b[0] * d) * Math.sin(((b[1] - a[1]) * d) / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(x));
}

async function move(actor, m) {
  const pts = m.route, every = m.every || 2, kmh = (m.kmh || 30) * (m.speedup || 1);
  const legs = pts.slice(1).map((p, i) => km(pts[i], p));
  const total = legs.reduce((a, b) => a + b, 0);
  for (let done = 0; ; done += (kmh * every) / 3600) {
    let d = Math.min(done, total), i = 0;
    while (i < legs.length - 1 && d > legs[i]) { d -= legs[i]; i++; }
    const f = legs[i] ? d / legs[i] : 1;
    const lat = +(pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f).toFixed(6);
    const lng = +(pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f).toFixed(6);
    await call(actor, m, { lat, lng });
    if (done >= total) break;
    await new Promise((r) => setTimeout(r, every * 1000));
  }
}

for (const [name, a] of Object.entries(S.actors || {})) {
  if (!a.login) continue;
  const j = await call(name, a.login);
  a.token = dry ? 'dry-token' : pick(j, a.login.token || 'token');
  if (!a.token) { console.error(`${name}: no token at "${a.login.token}"`); process.exit(1); }
}
if (!flags.includes('--now') && !dry) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  await rl.question('Actors signed in. Start recording, then press Enter to start the timeline. ');
  rl.close();
}
start = Date.now();
await Promise.all((S.steps || []).map(async (s) => {
  await new Promise((r) => setTimeout(r, (s.at || 0) * 1000));
  try { s.move ? await move(s.actor, s.move) : await call(s.actor, s); }
  catch (e) { console.log(`${t0()}s ${s.actor} failed: ${e.message}`); }
}));
console.log('timeline done');
