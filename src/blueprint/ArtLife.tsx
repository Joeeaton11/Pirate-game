/**
 * Art mode's moving life, drawn over the painted base: shore foam that washes in and out, sea
 * sparkles, chimney smoke, boats bobbing, flags flapping, fires flickering, and animals that
 * wander, peck and scuttle — and scatter (gulls, crows, crabs, chickens) when the player comes close.
 * Positions come from artLife.generated.ts; only what is near the camera is mounted.
 */
import React, { useEffect, useRef, useState } from 'react';
import { Image, View } from 'react-native';
import { LIFE_CRITTERS, LIFE_SHORE, LIFE_SPARKLES, LIFE_SPRITES } from './artLife.generated';
import { ART_CHIMNEYS } from './tortugaArtSlots.generated';
import { useArtShowsCode } from './artLook';
import { ANIMALS, ANIMAL_EXTRA, PARROT_PERCH, ANIMAL_SPOT } from './artAnimals.generated';

const CRITTERS: [string, number, number][] = [...LIFE_CRITTERS, ...ANIMAL_EXTRA];
/** How far each painted animal strolls back and forth (world units). */
const RANGE: Record<string, number> = { chicken: 3, goat: 4.5, pig: 4, crab: 3, monkey: 7, gull: 3, crow: 3, turtle: 2.4, cat: 6, dog: 10 };
/** Walking speed (units a second) and the ground covered per walk frame (units), matched to each animal's stride. */
const GAIT: Record<string, [number, number]> = {
  chicken: [1.2, 0.35], goat: [1.0, 0.6], pig: [1.0, 0.55], crab: [1.5, 0.3], monkey: [2.0, 0.7],
  gull: [1.0, 0.35], crow: [1.0, 0.35], turtle: [0.35, 0.3], cat: [1.6, 0.55], dog: [2.2, 0.75],
};

const FOAM = require('../../assets/sprites/plan_art/fx/foam.png');
const SPARKLE = require('../../assets/sprites/plan_art/fx/sparkle.png');
const MX = 300;
const MY = 420;
const TICK_MS = 120;
const FLEE = new Set(['gull', 'crow', 'crab', 'chicken', 'parrot', 'monkey', 'cat']);

function hash(i: number) {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}

export const ArtLife = React.memo(function ArtLife({
  origin,
  cam,
  player,
}: {
  origin: { x: number; y: number };
  cam: { x: number; y: number };
  player?: { x: number; y: number };
}) {
  const [t, setT] = useState(0);
  const showCode = useArtShowsCode();
  useEffect(() => {
    const start = Date.now();
    const id = setInterval(() => setT((Date.now() - start) / 1000), TICK_MS);
    return () => clearInterval(id);
  }, []);
  // when each critter was startled (seconds), so it runs/flies off and comes back later
  const scared = useRef<Record<number, { at: number; dx: number; dy: number }>>({});
  const near = (wx: number, wy: number, mx = MX, my = MY) => Math.abs(wx - cam.x) < mx && Math.abs(wy - cam.y) < my;
  const ox = origin.x;
  const oy = origin.y;
  const out: React.ReactNode[] = [];

  // shore foam: a curl of white that washes up the beach and slides back, and sea sparkles that
  // glint a few at a time. Drawn as little images (a whole-unit box with the thin line inside it):
  // plain Views thinner than a unit round up to a full unit on web and show as blocky squares.
  for (let i = 0; i < LIFE_SHORE.length; i += 2) {
    const [x, y, nx, ny] = LIFE_SHORE[i];
    const wx = ox + x;
    const wy = oy + y;
    if (!near(wx, wy, 160, 220)) continue;
    const ph = t * 0.9 + hash(i) * 6.28;
    const off = 1.8 + Math.sin(ph) * 1.2;
    const op = 0.35 + 0.4 * (0.5 + 0.5 * Math.cos(ph));
    const ang = (Math.atan2(-nx, ny) * 180) / Math.PI;
    out.push(
      <Image key={`f${i}`} source={FOAM} resizeMode="stretch"
        style={{ position: 'absolute', left: wx + nx * off - 1.5, top: wy + ny * off - 0.5, width: 3, height: 1, opacity: op * 0.85, transform: [{ rotate: `${ang.toFixed(0)}deg` }] }} />,
    );
  }
  for (let i = 0; i < LIFE_SPARKLES.length; i++) {
    const [x, y] = LIFE_SPARKLES[i];
    const wx = ox + x;
    const wy = oy + y;
    if (!near(wx, wy, 160, 220)) continue;
    const k = Math.sin(t * 1.7 + hash(i + 9) * 40);
    if (k < 0.82) continue;
    const a = (k - 0.82) / 0.18;
    const sz = 1.2 + a * 0.8;
    out.push(<Image key={`s${i}`} source={SPARKLE} resizeMode="stretch" style={{ position: 'absolute', left: wx - sz / 2, top: wy - sz / 2, width: sz, height: sz, opacity: a * 0.9 }} />);
  }
  // critters, boats, flags, fires
  for (let i = 0; i < CRITTERS.length; i++) {
    const [kind, x, y] = CRITTERS[i];
    const pa = !showCode ? ANIMALS[kind] : undefined;
    if (pa) {
      // painted animal: stroll one way, stop and peck/graze/sniff/look about, stroll back, stop again
      const pp = kind === 'parrot' ? PARROT_PERCH[i] : undefined;
      const ms = ANIMAL_SPOT[i];
      if (ms === null) continue;
      let wx = ox + (pp ? pp[0] : ms ? ms[0] : x);
      let wy = oy + (pp ? pp[1] : ms ? ms[1] : y);
      if (!near(wx, wy)) continue;
      const h = hash(i);
      let f = pa.idle[0];
      let flip = h > 0.5;
      let opacity = 1;
      if (pa.walk.length) {
        const R = RANGE[kind] ?? 3;
        const [spd, step] = GAIT[kind] ?? [1, 0.4];
        const walkT = R / spd;
        const P = walkT + (kind === 'dog' ? 9 : 5) + h * 7;
        const tt = t + h * P * 3;
        const leg = Math.floor(tt / P);
        const u = tt - leg * P;
        const dir = leg % 2 === 0 ? 1 : -1;
        const prog = Math.min(1, u / walkT);
        wx += dir * (prog - 0.5) * R;
        const yl = (k: number) => Math.sin(k * 1.7 + h * 9) * 0.6;
        wy += yl(leg - 1) + (yl(leg) - yl(leg - 1)) * prog;
        flip = dir < 0;
        // the walk frame follows the distance covered, so each step moves the animal one stride: no gliding
        if (u < walkT) f = pa.walk[Math.floor((prog * R) / step + h * 4) % pa.walk.length];
        else if (kind === 'dog') {
          // each stop the dog settles into one rest pose (sit, pant, sniff, lie down); now and then a scratch while sitting
          const pose = pa.idle[(leg * 7 + Math.floor(h * 6)) % (pa.idle.length - 1)];
          f = pose === pa.idle[0] && Math.floor((u - walkT) / 1.5) % 3 === 1 ? pa.idle[4] : pose;
        } else f = pa.idle[Math.floor((u - walkT) / (kind === 'chicken' ? 0.7 : 1.3)) % pa.idle.length];
      } else {
        f = pa.idle[Math.floor((t + h * 11) / 1.6) % pa.idle.length];
      }
      if (FLEE.has(kind) && player) {
        const ddx = wx - player.x;
        const ddy = wy - player.y;
        const d = Math.hypot(ddx, ddy);
        if (!scared.current[i] && d < (pp ? 8 : 9)) scared.current[i] = { at: t, dx: ddx / (d || 1), dy: ddy / (d || 1) };
        const sc = scared.current[i];
        if (sc) {
          const age = t - sc.at;
          if (age > 9 && d > 20) delete scared.current[i];
          else {
            const flies = kind === 'parrot' || kind === 'gull' || kind === 'crow';
            const run = Math.min(age, 2.5) * (flies ? 18 : 7);
            wx += sc.dx * run;
            wy += sc.dy * run - (flies ? run * 0.8 : 0);
            opacity = Math.max(0, 1 - age / (flies ? 3 : 1.4));
            flip = sc.dx < 0;
            f = flies ? (pa.fly.length > 1 && kind !== 'parrot' ? (age < 0.25 ? pa.fly[0] : pa.fly[1 + (Math.floor(t * 8) % (pa.fly.length - 1))]) : pa.fly[Math.floor(t * 10) % pa.fly.length]) : pa.walk.length ? pa.walk[Math.floor(t * 12) % pa.walk.length] : f;
            if (opacity <= 0) continue;
          }
        }
      }
      out.push(
        <Image key={`a${i}`} source={f.src} resizeMode="stretch"
          style={{ position: 'absolute', left: wx - f.w / 2, top: wy - f.h, width: f.w, height: f.h, opacity, transform: flip ? [{ scaleX: -1 }] : [] }} />,
      );
      continue;
    }
    const sp = LIFE_SPRITES[kind];
    if (!sp) continue;
    let wx = ox + x;
    let wy = oy + y;
    if (!near(wx, wy)) continue;
    const h = hash(i);
    let frame = 0;
    let flip = false;
    let opacity = 1;
    let rot = 0;
    if (kind === 'gull') {
      const r = 8 + h * 10;
      const a = t * (0.35 + h * 0.3) * (h > 0.5 ? 1 : -1) + h * 6.28;
      wx += Math.cos(a) * r;
      wy += Math.sin(a) * r * 0.55 - 10;
      frame = Math.floor(t * 4 + h * 10) % 2;
      flip = Math.sin(a) * (h > 0.5 ? 1 : -1) < 0;
    } else if (kind === 'rowboat_moored' || kind === 'fishing_boat') {
      wy += Math.sin(t * 1.3 + h * 6) * 0.4;
      rot = Math.sin(t * 1.1 + h * 6) * 2.5;
      if (kind === 'fishing_boat') wx += Math.sin(t * 0.05 + h * 6) * 12;
    } else if (kind === 'jolly_roger' || kind === 'flag' || kind === 'campfire') {
      frame = Math.floor(t * (kind === 'campfire' ? 6 : 3) + h * 10) % 2;
    } else if (kind === 'goat' || kind === 'pig' || kind === 'turtle') {
      const sp_ = kind === 'turtle' ? 0.05 : 0.12;
      const dx = Math.sin(t * sp_ + h * 20) * (kind === 'turtle' ? 3 : 4);
      wx += dx;
      wy += Math.sin(t * sp_ * 0.7 + h * 11) * 1.5;
      flip = Math.cos(t * sp_ + h * 20) < 0;
    } else if (kind === 'chicken' || kind === 'crow' || kind === 'parrot') {
      frame = Math.sin(t * 2.3 + h * 30) > 0.55 ? 1 : 0;
      wx += Math.round(Math.sin(t * 0.3 + h * 9) * 2);
      flip = Math.cos(t * 0.3 + h * 9) < 0;
    } else if (kind === 'crab') {
      wx += Math.sin(t * 0.8 + h * 14) * 2.5;
      frame = Math.floor(t * 5 + h * 10) % 2;
    }
    // startle: run or fly away from the player, return after a while
    if (FLEE.has(kind) && player) {
      const s = scared.current[i];
      const ddx = wx - player.x;
      const ddy = wy - player.y;
      const d = Math.hypot(ddx, ddy);
      if (!s && d < (kind === 'gull' ? 16 : 9)) scared.current[i] = { at: t, dx: ddx / (d || 1), dy: ddy / (d || 1) };
      const sc = scared.current[i];
      if (sc) {
        const age = t - sc.at;
        if (age > 9 && d > 20) delete scared.current[i];
        else {
          const flies = kind === 'gull' || kind === 'crow' || kind === 'parrot';
          const run = Math.min(age, 2.5) * (flies ? 18 : 7);
          wx += sc.dx * run;
          wy += sc.dy * run - (flies ? run * 0.8 : 0);
          opacity = Math.max(0, 1 - age / (flies ? 3 : 1.4));
          if (flies) frame = Math.floor(t * 8) % 2;
          flip = sc.dx < 0;
          if (opacity <= 0) continue;
        }
      }
    }
    const frames = showCode && sp.code && sp.code.length === sp.frames.length ? sp.code : sp.frames;
    const src = frames[Math.min(frame, frames.length - 1)];
    const transform: any[] = [];
    if (flip) transform.push({ scaleX: -1 });
    if (rot) transform.push({ rotate: `${rot}deg` });
    out.push(
      <Image
        key={`c${i}`}
        source={src}
        resizeMode="stretch"
        style={{ position: 'absolute', left: wx - sp.w * sp.ax, top: wy - sp.h * sp.ay, width: sp.w, height: sp.h, opacity, transform }}
      />,
    );
  }
  // chimney smoke: soft grey puffs drifting up and right, fading out
  for (let i = 0; i < ART_CHIMNEYS.length; i++) {
    const [x, y] = ART_CHIMNEYS[i];
    const wx = ox + x;
    const wy = oy + y;
    if (!near(wx, wy)) continue;
    for (let k = 0; k < 3; k++) {
      const age = (t * 0.35 + k / 3 + hash(i) * 3) % 1;
      const r = Math.round((0.7 + age * 1.8) * 2) / 2;
      out.push(
        <View
          key={`m${i}-${k}`}
          style={{
            position: 'absolute',
            left: wx + age * 4 + Math.sin(age * 6 + i) * 0.8 - r,
            top: wy - age * 12 - r,
            width: r * 2,
            height: r * 2,
            borderRadius: r,
            backgroundColor: '#eceeee',
            opacity: 0.28 * (1 - age),
          }}
        />,
      );
    }
  }
  return <>{out}</>;
});

const SKY_FRAMES: Record<string, { src: any; w: number; h: number }[]> = {
  gull: [
    { src: require('../../assets/painted_animals/frames/sky_gull_0.png'), w: 7, h: 20 / 6 },
    { src: require('../../assets/painted_animals/frames/sky_gull_1.png'), w: 7, h: 20 / 6 },
    { src: require('../../assets/painted_animals/frames/sky_gull_2.png'), w: 7, h: 20 / 6 },
    { src: require('../../assets/painted_animals/frames/sky_gull_3.png'), w: 7, h: 20 / 6 },
  ],
  pelican: [
    { src: require('../../assets/painted_animals/frames/sky_pelican_0.png'), w: 11, h: 6 },
    { src: require('../../assets/painted_animals/frames/sky_pelican_1.png'), w: 11, h: 6 },
    { src: require('../../assets/painted_animals/frames/sky_pelican_2.png'), w: 11, h: 6 },
    { src: require('../../assets/painted_animals/frames/sky_pelican_3.png'), w: 11, h: 6 },
  ],
  frigate: [
    { src: require('../../assets/painted_animals/frames/sky_frigate_0.png'), w: 10, h: 32 / 6 },
    { src: require('../../assets/painted_animals/frames/sky_frigate_1.png'), w: 10, h: 32 / 6 },
    { src: require('../../assets/painted_animals/frames/sky_frigate_2.png'), w: 10, h: 32 / 6 },
    { src: require('../../assets/painted_animals/frames/sky_frigate_3.png'), w: 10, h: 32 / 6 },
  ],
};
/** Sky birds: [kind, circle centre x, y (plan units), radius, seconds per lap (negative = anticlockwise)]. */
const SKY_BIRDS: [string, number, number, number, number][] = (() => {
  const out: [string, number, number, number, number][] = [];
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let gx = -560; gx <= 560; gx += 140) {
    for (let gy = -520; gy <= 480; gy += 140) {
      const r = rnd();
      const kind = r < 0.62 ? 'gull' : r < 0.82 ? 'frigate' : 'pelican';
      out.push([kind, gx + (rnd() - 0.5) * 100, gy + (rnd() - 0.5) * 100, 30 + rnd() * 70, (rnd() < 0.5 ? -1 : 1) * (28 + rnd() * 30)]);
      if (kind === 'gull' && rnd() < 0.5) out.push(['gull', gx + (rnd() - 0.5) * 100, gy + (rnd() - 0.5) * 100, 25 + rnd() * 50, (rnd() < 0.5 ? -1 : 1) * (24 + rnd() * 20)]);
    }
  }
  return out;
})();

/** Birds flying high over the island in slow loops, flapping then gliding, with a faint shadow on the ground. Drawn above everything. */
export const SkyBirds = React.memo(function SkyBirds({ origin, cam }: { origin: { x: number; y: number }; cam: { x: number; y: number } }) {
  const [t, setT] = useState(0);
  const showCode = useArtShowsCode();
  useEffect(() => {
    const start = Date.now();
    const id = setInterval(() => setT((Date.now() - start) / 1000), TICK_MS);
    return () => clearInterval(id);
  }, []);
  if (showCode) return null;
  const out: React.ReactNode[] = [];
  for (let i = 0; i < SKY_BIRDS.length; i++) {
    const [kind, cx, cy, r, lap] = SKY_BIRDS[i];
    const a = (t / lap) * Math.PI * 2 + i * 1.7;
    const x = origin.x + cx + Math.cos(a) * r;
    const y = origin.y + cy + Math.sin(a) * r * 0.8;
    if (Math.abs(x - cam.x) > 140 || Math.abs(y - cam.y) > 190) continue;
    const vx = -Math.sin(a) * Math.sign(lap);
    const vy = Math.cos(a) * 0.8 * Math.sign(lap);
    const deg = (Math.atan2(vy, vx) * 180) / Math.PI + 90;
    const fr = SKY_FRAMES[kind];
    const cyc = (t + i * 0.9) % 5;
    const f = cyc < 1.8 ? fr[Math.floor(t * (kind === 'pelican' ? 5 : 8) + i) % 4] : fr[1];
    out.push(
      <View key={`ss${i}`} style={{ position: 'absolute', left: x + 9 - f.w * 0.3, top: y + 14 - f.h * 0.2, width: f.w * 0.6, height: f.h * 0.4, borderRadius: f.w, backgroundColor: 'rgba(0,0,0,0.13)', transform: [{ rotate: `${deg}deg` }] }} />,
      <Image key={`sb${i}`} source={f.src} resizeMode="stretch"
        style={{ position: 'absolute', left: x - f.w / 2, top: y - f.h / 2, width: f.w, height: f.h, transform: [{ rotate: `${deg}deg` }] }} />,
    );
  }
  return <>{out}</>;
});
