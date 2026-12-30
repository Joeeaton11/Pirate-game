/**
 * Art mode's sprites: one image per art slot on Tortuga's plan (buildings, homes, trees, props),
 * back to front. Which image an asset uses lives in tortugaArtSlots.generated.ts — today stand-ins
 * from the sprite library, later the new consistent art — so swapping art never moves anything.
 */
import React from 'react';
import { Image } from 'react-native';
import { ART_ASSETS, ART_SLOTS } from './tortugaArtSlots.generated';
import { OBJ_ASSETS, OBJ_SLOTS } from './artObjects.generated';
import { useArtShowsCode } from './artLook';
import { OBJ_FEET } from './artFeet.generated';
import { PLANT_ASSETS, PLANT_SLOTS } from './artPlants.generated';
import { FENCE_ASSETS, FENCE_SLOTS, FENCE_SOLIDS } from './artFences.generated';

/** Trees stand on their trunk: the point where the trunk meets the ground (the painted sprites have empty
 *  space under it), and a small footprint there. Only the trunk is solid; the crown can be walked under. */
export type Trunk = { x: number; y: number; hw: number };
export function treeTrunks(origin: { x: number; y: number }): Trunk[] {
  const out: Trunk[] = [];
  for (const [aid, x, y, w] of OBJ_SLOTS) {
    const f = OBJ_FEET[aid];
    const a = OBJ_ASSETS[aid];
    if (!f || !a) continue;
    const h = w * a.aspect;
    out.push({ x: origin.x + x - w / 2 + f[1] * w, y: origin.y + y - f[0] * h, hw: Math.max(0.7, f[2] * w * 0.32) });
  }
  return out;
}

/** The painted fences, hedges and walls the player bumps into, as feet-line boxes (gates are left open). */
export function fenceRects(origin: { x: number; y: number }): { l: number; t: number; r: number; b: number }[] {
  return FENCE_SOLIDS.map(([l, t, r, b]) => ({ l: origin.x + l, t: origin.y + t, r: origin.x + r, b: origin.y + b }));
}

const MARGIN_X = 420;
const MARGIN_Y = 520;
// trees, rocks and props are many and small: mount only those within reach of the (coarse) camera
const OBJ_MARGIN_X = 160;
const OBJ_MARGIN_Y = 200;

const ASSETS: Record<string, { src: any; aspect: number; code?: any; codeAspect?: number }> = { ...ART_ASSETS, ...OBJ_ASSETS, ...PLANT_ASSETS, ...FENCE_ASSETS };
/** Buildings and objects in one back-to-front list: [asset, x, ground y, width, isObject]. */
const SLOTS: [string, number, number, number, boolean][] = [
  ...ART_SLOTS.map(([a, x, y, w]) => [a, x, y, w, false] as [string, number, number, number, boolean]),
  ...OBJ_SLOTS.map(([a, x, y, w]) => [a, x, y, w, true] as [string, number, number, number, boolean]),
  ...PLANT_SLOTS.map(([a, x, y, w]) => [a, x, y, w, true] as [string, number, number, number, boolean]),
  ...FENCE_SLOTS.map(([a, x, y, w]) => [a, x, y, w, true] as [string, number, number, number, boolean]),
].sort((p, q) => p[2] - q[2]);

export const ArtSprites = React.memo(function ArtSprites({
  origin,
  cam,
  all,
  occludeFor,
  feetY,
}: {
  origin: { x: number; y: number };
  /** Coarse camera centre (world); only nearby slots are mounted unless `all`. */
  cam: { x: number; y: number };
  all?: boolean;
  /** Occluder pass: only the sprites standing in front of this world point and covering it,
   *  drawn again above the player so walking behind a building or tower hides them. */
  occludeFor?: { x: number; y: number };
  /** Where the player's feet are (world y). Trees are in front of him when their trunk base is lower down
   *  the screen than his feet, and then their crown covers him fully. */
  feetY?: number;
}) {
  const code = useArtShowsCode();
  return (
    <>
      {SLOTS.map(([aid, x, y, w, isObj], i) => {
        const a = ASSETS[aid];
        if (!a) return null;
        const wx = origin.x + x;
        const wy = origin.y + y;
        if (isObj && all && !/^(jungle|tree|palm|mangrove|rock|dead_tree)_/.test(aid)) return null; // the overview shows trees, not every barrel
        if (!all && (Math.abs(wx - cam.x) > (isObj ? OBJ_MARGIN_X : MARGIN_X) || Math.abs(wy - cam.y) > (isObj ? OBJ_MARGIN_Y : MARGIN_Y))) return null;
        const useCode = code && !!a.code;
        const h = w * (useCode ? a.codeAspect ?? a.aspect : a.aspect);
        const foot = isObj ? OBJ_FEET[aid] : undefined;
        let opacity = occludeFor && !foot ? 0.72 : 1;
        if (occludeFor) {
          const p = occludeFor;
          if (foot) {
            // a tree: in front only if its trunk base is below his feet, and its picture reaches him
            const fy = feetY ?? p.y;
            const trunkY = wy - foot[0] * h;
            if (!(trunkY > fy && wy - h < fy && Math.abs(p.x - wx) < w / 2 + 2)) return null;
            // he is well inside the crown: fade it a little so he never vanishes completely
            if (Math.abs(p.x - wx) < w * 0.32 && p.y > wy - h + h * 0.12 && p.y < trunkY) opacity = 0.62;
          } else if (!(wy > p.y + 0.5 && wy - h < p.y + 4 && Math.abs(p.x - wx) < w / 2 + 2)) return null;
        }
        return (
          <Image
            key={i}
            source={useCode ? a.code : a.src}
            resizeMode="stretch"
            style={{ position: 'absolute', left: wx - w / 2, top: wy - h, width: w, height: h, opacity }}
          />
        );
      })}
    </>
  );
});
