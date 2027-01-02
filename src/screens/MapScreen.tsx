import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useIsFocused } from '@react-navigation/native';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Animated,
  Easing,
  Image as RNImage,
  ImageSourcePropType,
  LayoutChangeEvent,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
  ScrollView,
} from 'react-native';
import { Gesture, GestureDetector } from 'react-native-gesture-handler';
import { SafeAreaView } from 'react-native-safe-area-context';
import Svg, {
  Circle,
  Defs,
  Image as SvgImage,
  Line,
  Pattern,
  Polygon,
  Rect,
  Text as SvgText,
} from 'react-native-svg';
import OnboardingOverlay from '../components/OnboardingOverlay';
import {
  BLACK_PEARL_CAPTAIN_LEVEL,
  BLACK_PEARL_CAPTAIN_TEMPLATE,
  BLACK_PEARL_EMOJI,
  BLACK_PEARL_FLAG_EMOJI,
} from '../data/blackPearl';
import { Building, BUILDINGS, ENTER_RADIUS, buildingWorldPosition, buildingsForIsland } from '../data/buildings';
import { buildTownScene } from '../town/townScene';
import { MOORED_SHIPS, SeaTraffic } from '../town/SeaTraffic';
import { isTortugaGround } from '../blueprint/footGround';
import { TownLife } from '../town/TownLife';
import { BlueprintLayer, DEFAULT_PLAN_LAYERS, DiscoveryFog, EditOverlay, PLAN_LAYERS, PLAN_PAPER, PlanIslands, PlanWorld } from '../blueprint/BlueprintLayer';
import {
  ADDABLE,
  addItem,
  deleteItem,
  dragStart,
  dragTo,
  EMPTY_EDITS,
  EditItem,
  editCount,
  exportEdits,
  findItem,
  hitTest,
  loadEdits,
  PlanEdits,
  resizeItem,
  saveEdits,
} from '../blueprint/planEditing';
import { BP_DOORS, BP_LAMPS, BP_SOLIDS, BP_MOLES, BP_TREES } from '../blueprint/tortugaBlueprint.generated';
import { atCliff, districtAt, isShallow, PLAN_DOORS, PLAN_SOLIDS, surfaceAt } from '../blueprint/planGameplay';
import { ArtSprites, treeTrunks, fenceRects } from '../blueprint/ArtSprites';
import { ArtLife, SkyBirds } from '../blueprint/ArtLife';
import { ArtInspector } from '../blueprint/ArtInspector';
import { C3_HOP, C3_RUN, C3_IDLE, C3_CELEBRATE, C3_PERCH, C3_ALL, C3_CANVAS, C3_FEET } from '../data/cheeky3d.generated';
import { footingAt, FullMap, NameBoards, SquareLife, Interact, lockedShortcutRects, nearestInteract, benchSeat, ShortcutSprites, Townsfolk, WeatherMood, rainAmount } from '../blueprint/ArtWorld';
import { WORLD_SHORTCUTS } from '../blueprint/artWorld.generated';
import { LIFE_SHORE } from '../blueprint/artLife.generated';
import { addTimeOffset, CYCLE_SECONDS } from '../town/DayNight';
import { ART_WINDOWS } from '../blueprint/tortugaArtSlots.generated';
import { ArtTiles } from '../blueprint/ArtTiles';
import { autoTarget, JournalPanel, TrackerArrow, TrackTarget, targetDone } from '../town/Journal';
import {
  BP_BOTTLES,
  BP_DIGS,
  BP_DISTRICT_CENTRES,
  BP_ERRANDS,
  BP_FERRY,
  BP_HAZARDS,
  BP_MUD,
  BP_NOTICES,
  BP_SIGNPOSTS,
  BP_SKULLS,
  BP_VIEWPOINTS,
} from '../blueprint/tortugaGameplay.generated';
import { SFX, useAmbientLoop, useFootsteps, useOneShot, useRandomCalls } from '../audio/ambience';
import { DayNight } from '../town/DayNight';
import { renderDecal, renderGroundTile, renderSceneSprite } from '../town/townRender';
import { TORTUGA_TOWN_ASSETS } from '../town/tortugaTownAssets';
import { TORTUGA_TOWN_LAYOUT } from '../town/tortugaTownLayout';
import { CREW_TEMPLATES } from '../data/crew';
import {
  ISLAND_LIST,
  ISLANDS,
  SEA_ENCOUNTER_CHANCE,
  SEA_ENCOUNTER_TABLE,
  START_POSITION,
  WORLD_HEIGHT,
  WORLD_WIDTH,
  islandAtPoint as islandAtPointRaw,
} from '../data/islands';
import { HOUSES, houseWorldPosition, housesForIsland } from '../data/houses';
import {
  TORTUGA_V2_ASPECT,
  TORTUGA_V2_BACKDROP,
  TORTUGA_V2_BUILDING_SPRITES,
  TORTUGA_V2_HOUSES,
  TORTUGA_V2_HOUSE_SPRITES,
  TORTUGA_V2_PROPS,
  TORTUGA_V2_PROP_SPRITES,
  TORTUGA_V2_STRUCTURES,
} from '../data/tortugaV2';
import { LANDMARKS, landmarkWorldPosition } from '../data/landmarks';
import { PROPS, propWorldPosition } from '../data/props';
import { SCENERY, sceneryWorldPosition } from '../data/scenery';
import {
  CAPTAIN_NAME,
  PLAYER_EMOJI_LAND_FRONT,
  PLAYER_EMOJI_LAND_SIDE,
} from '../data/protagonist';
import {
  ALL_SCALLY_MAP_FRAMES,
  ATTACK_FLASH_MS,
  EMOTE_VICTORY,
  EMOTE_WAVE,
  FACE_DETERMINED,
  FACE_HAPPY,
  FACE_HURT,
  FACE_LAUGH,
  FACE_NEUTRAL,
  FACE_WINK,
  captainPortrait,
  FacingDirection,
  ICON_EXCLAIM,
  ICON_MAP,
  IDLE_FLOURISH_DELAY_MS,
  IDLE_FLOURISH_FRAME_MS,
  IDLE_FLOURISH_HOLD_MS,
  IDLE_FLOURISHES,
  IDLE_FRAME_COUNT,
  IdleFlourish,
  POSE_ATTACK,
  POSE_SWORD_READY,
  RUN_FRAME_COUNT,
  RUN_HEAT_THRESHOLD,
  RUN_SOURCES_BY_DIR,
  RUN_S_MIRRORED,
  ANIM_FRAME_MS,
  WAVE_FRAMES,
  waveFramesFor,
  attackFramesFor,
  V3_ATTACK,
  V3_SIT,
  CELEBRATE_FRAMES,
  ATTACK_FRAMES,
  SCALLY_PORTRAIT,
  VICTORY_ANIMATION_MS,
  WALK_FRAME_COUNT,
  WAVE_ANIMATION_MS,
  scallySpriteFrames,
} from '../data/scallySprites';
import {
  CHEEKY_WALK_FRAMES,
  CHEEKY_HOP,
  CHEEKY_IDLE,
  CHEEKY_CELEBRATE,
  SCALLY_CHEEKY_CLIMB,
  CHEEKY_V2_ALL,
  MONKEY_IDLE,
  MONKEY_WINK,
  MONKEY_WINK_HOLD_MS,
  MONKEY_WINK_INTERVAL_MS,
} from '../data/monkeySprites';
import {
  ACCELERATE_ANIMATION_MS,
  DEPART_ANIMATION_MS,
  SHIP_ACCELERATE_SPRITE,
  SHIP_APPROACH_FRAMES,
  SHIP_APPROACH_RADIUS,
  SHIP_DEPART_SPRITE,
  SHIP_FURL_RADIUS,
  SHIP_HEADING_VECTOR,
  SHIP_STOP_SKID_SPRITE,
  SHIP_TURN_ANIMATION_MS,
  STOP_SKID_ANIMATION_MS,
  ShipHeading,
  WAKE_SPRITES,
  headingFromVector,
  merchantShipSpriteSource,
  oppositeHeading,
  shipSpriteSource,
  SHIP_3D_FRAMES,
  SHIP_3D_SHADOWS,
  SHIP_3D_FULL_FRAMES,
  SHIP_3D_FULL_SHADOWS,
  MERCHANT_3D_FRAMES,
  SHIP_3D_STEPS,
  ship3dIndex,
  turnBankSource,
  turnDirectionFor,
} from '../data/shipSprites';
import {
  BUILDING_SPRITES,
  COBBLE_TILES,
  GROUND_TILES,
  HOUSE_SPRITES,
  LANDMARK_SPRITES,
  NATURE_SPRITES,
  PATH_DIRT_TILES,
  PROP_SPRITES,
  WORLD_SPRITES,
} from '../data/worldSprites';
import {
  PIRATE_LORDS,
  isLordUnlocked,
  pirateLordForIsland,
  pirateLordWorldPosition,
} from '../data/pirateLords';
import { MERCHANT_ENCOUNTER_TABLE, MERCHANT_SEA_CHANCE, MERCHANT_TEMPLATES } from '../data/merchants';
import { RESCUE_POINT, rescuePointWorldPosition } from '../data/rescue';
import { PIERS, QUAYS, BREAKWATER, DOCKED_BOATS, OFFSHORE_SHIPS, harborBoatWorldPosition } from '../data/harbor';
import {
  STREETS,
  STREET_JUNCTIONS,
  connectedSegments,
  nearestStreetSegment,
  randomPointOnSegment,
  streetsForIsland,
  StreetSegment,
} from '../data/streets';
import { STREET_NPCS, StreetNpc } from '../data/streetNpcs';
import { RESOURCE_NODES, RESOURCES, resourceNodeWorldPosition } from '../data/resources';
import { SALVAGE_SITES, salvageSiteWorldPosition } from '../data/shipUpgrades';
import { SIDE_QUESTS, SideQuest, sideQuestWorldPosition } from '../data/sideQuests';
import { rarityColor, TREASURE_SITES, TREASURES, treasureSiteWorldPosition } from '../data/treasures';
import { BLACKFIN_EMOJI, BLACKFIN_STAGES, blackfinStageWorldPosition } from '../data/blackfin';
import { GRACE_EMOJI, GRACE_STAGES, graceStageWorldPosition } from '../data/grace';
import {
  THREAT_TEMPLATES,
  ThreatFaction,
  ambushChance,
  navyTableForHeat,
  rivalTableForHeat,
} from '../data/threats';
import { RootStackParamList } from '../navigation/types';
import { EncounterFaction, useGameStore } from '../store/gameStore';
import { CrewTemplate } from '../types';
import { maxHpFor, pickWildEncounter } from '../utils/battle';
import { BattleBackdrop, classifyBackdrop } from '../utils/battleBackdrop';

type Props = NativeStackScreenProps<RootStackParamList, 'Map'>;

// Pokémon-style close camera: the world renders at ZOOM x its native scale (buildings, houses,
// streets, everything inside the `world` container), while the player token — rendered as a
// separate fixed element always centered on screen — is sized to match by hand below.
const ZOOM = 7;
// In real Pokémon a character is ~1 tile and a building is ~5-7 tiles — the character is small
// next to structures. PLAYER_SIZE previously scaled at the same native size as a building (40 vs
// 44), which is why zooming alone never got there: zoom scales everything in lockstep, so a
// player already sized like a building stayed sized like a building at any zoom level. Fixed by
// giving the player a genuinely small native footprint before the same ZOOM is applied to it.
// 2026-11-14: player shrunk 12 -> 8.5 native while ZOOM went 5 -> 7, so Scally stays ~60px on
// screen but buildings/props render 1.4x larger around him (doors now taller than he is).
const PLAYER_SIZE = 8.5 * ZOOM;
/** World distance from the player's position (the centre of his sprite box) down to his boots: the v2
 *  frame is 1.725x the box and his feet sit 4px above the bottom of its 128px canvas. Trees use it. */
const PLAYER_FEET = 8.5 * 1.725 * (124 / 128 - 0.5);
const BUILDING_SIZE = 44;
// Cheeky follows Captain Scally on foot. Story-wise he's aboard the guarded Black Pearl until it's
// captured (see showMonkeyOnDeck); CHEEKY_ALWAYS_FOLLOW skips that gate so he can be play-tested
// from the start. Set it back to false once the follow behaviour is signed off.
const CHEEKY_ALWAYS_FOLLOW = true;
/** How long Scally stands still before Cheeky climbs onto his shoulder. */
const SHOULDER_CLIMB_DELAY_MS = 6000;
const CHEEKY_SIZE = 9.5; // world units (Scally is ~12 tall in his v2 frames)
const CHEEKY_TRAIL = 8;
/** One frame of Cheeky's 8-frame gallop per this many world units he travels (one bound ≈ 10 units). */
const CHEEKY_GALLOP_UNITS_PER_FRAME = 1.0; // world units travelled per gallop frame (lower = faster legs, less glide)
const CHEEKY_MAX_CRUMBS = 120;
// The Black Pearl under sail reads as a ship, not a person, so she gets a footprint closer to the
// docked marker's (BUILDING_SIZE * 1.8) than to Captain Scally's own on-foot sprite.
// The pixel-art Black Pearl (2026-11-24): about 40 world units long and 36 tall at the locked 6 px/unit
// scale, roughly three and a half times Scally's height, so she reads as a real ship beside the town.
const SHIP_SPRITE_SIZE = 44 * ZOOM; // square 44-unit canvas, hull 40 long side-on (2026-11-24 repaint)
const SHIP_SPRITE_H = 44 * ZOOM;
const SHIP_WAKE_SIZE = 46 * 3.2;
const HOUSE_EMOJIS = ['🏠', '🏚️', '🛖'];
// Real house art (2026-08-13 art pass) reads better with more room than the 26px emoji box —
// same reasoning as buildings getting BUILDING_SIZE*1.7 when they have real sprite art.
const HOUSE_SPRITE_SIZE = 34;
// Some building types already have a ready-made emoji that IS a structure (fort's castle, shop's
// storefront, chapel's church, etc.) — those render large and alone, same as before. The rest
// (tavern's mugs, fishmonger's fish, smithy's hammer, ...) aren't shaped like a building at all, so
// those get a house emoji as a base with the type emoji sitting on top of it as a small roof badge.
const BUILDING_SHAPED_EMOJI = new Set(['🏪', '🏚️', '⛩️', '🏰', '⛪', '🛖', '🏛️', '🏕️']);
const EDGE_ICON_SIZE = 34;
const EDGE_ICON_MARGIN = EDGE_ICON_SIZE / 2 + 8;
// GTA-style radar: a circular minimap fixed in the corner, always centered on the player (the
// world scrolls under a marker that never moves), zoomed to a local radius rather than the whole
// island or world. Solves both the "which of 7 islands is this" problem and the "I can't see
// anything while sailing between islands" gap the previous island-bounding-box version had — the
// radar just keeps following the player regardless of what's underneath them.
const MINIMAP_SIZE = 130; // on-screen diameter, px
const MINIMAP_RADIUS = 450; // world units shown in every direction from the player
const MINIMAP_WORLD_PER_PX = (MINIMAP_RADIUS * 2) / MINIMAP_SIZE;
/** Tortuga's own map for the radar (generated by tools/blueprint/art_spec.py, 1 px per world unit). */
const TORTUGA_MINIMAP = require('../../assets/sprites/tortuga_town/minimap.png');
// Scenery emoji that read as "forest" for the minimap's dark-green tree-mass fill — 🌿 (scrub) and
// 🪨/🪦 (rocks/graves) are dressing for the ruins/abandoned zones, not woodland.
const FOREST_EMOJI = new Set(['🌴', '🌲', '🌳']);
// Real art pass (2026-08-13) — maps a SCENERY prop's emoji to a cut nature sprite where a genuine
// match exists (worldSprites.ts NATURE_SPRITES). 🌿 alternates between the two bush designs for
// variety instead of always picking one; everything else keeps rendering its emoji as before.
const TREE_ROCK_SPRITE: Partial<Record<string, keyof typeof NATURE_SPRITES>> = {
  '🌴': 'tree_palm',
  '🌲': 'tree_tall',
  '🌳': 'tree_round',
  '🪨': 'rock_spire',
};
function natureSpriteFor(emoji: string, index: number): keyof typeof NATURE_SPRITES | null {
  if (emoji === '🌿') return index % 2 === 0 ? 'bush_plain' : 'bush_flower';
  return TREE_ROCK_SPRITE[emoji] ?? null;
}
// Real tile art for streets/paths (2026-09-11 rework) — individually placed square sprites from
// COBBLE_TILES/PATH_DIRT_TILES (see worldSprites.ts) instead of the old single-tile SVG <Pattern>
// stroke. 24 matches Tortuga's own layout grid exactly (every real STREETS endpoint/length is a
// multiple of 24 — checked programmatically), so a tile is placed at every grid cell a street
// actually occupies with no partial tiles at segment ends. Deliberately uniform for 'main' AND
// 'path' alike: the two are told apart by texture (cobble vs dirt art) only, not by width — direct
// feedback ("no junction bigger sprites") ruled out the old approach of a wider stroke for 'main'
// plus an even-bigger separate junction patch to cover the gap that mismatch left. Since every
// tile here is the same size everywhere (a straight run, a corner, a crossing — all just cells on
// the same grid), there's no separate "junction shape" to be bigger or rounder than the rest; a
// junction is simply wherever two segments' own tiles happen to meet.
const STREET_TILE_SIZE = 24;
// Deterministic pseudo-random pick (classic GLSL-style hash) so the same grid cell always renders
// the same tile variant across re-renders — real Math.random() would flicker between frames.
function tileVariantIndex(x: number, y: number, poolSize: number): number {
  const h = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453;
  const frac = h - Math.floor(h);
  return Math.floor(frac * poolSize) % poolSize;
}
// Places one tile center at every ~STREET_TILE_SIZE step from `from` to `to`, inclusive of both
// endpoints — works for axis-aligned segments (all of Tortuga's) and diagonal ones alike (a few of
// New Providence's older, pre-rebuild streets), since it walks the segment's own direction vector
// rather than assuming a horizontal/vertical run.
function streetTilePositions(
  from: { x: number; y: number },
  to: { x: number; y: number },
  tileSize: number
): { x: number; y: number }[] {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const length = Math.hypot(dx, dy);
  if (length === 0) return [{ x: from.x, y: from.y }];
  const steps = Math.max(1, Math.round(length / tileSize));
  const points: { x: number; y: number }[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    points.push({ x: from.x + dx * t, y: from.y + dy * t });
  }
  return points;
}
// Slowed from 260 — full sea speed made sailing feel uncontrollable, especially threading the
// harbor mouth/piers right after boarding the Black Pearl.
/** islandAtPoint, but on Tortuga only where ground is actually drawn: the harbour water is sea,
 * for your feet and for the ship alike (2026-11-24). */
function islandAtPoint(p: { x: number; y: number }) {
  const isl = islandAtPointRaw(p);
  if (isl && isl.id === 'tortuga_cove' && !isTortugaGround(p.x - isl.position.x, p.y - isl.position.y)) return null;
  return isl;
}
const SEA_SPEED = 150; // world units per second
/** The Black Pearl slows to this share of her speed in the blueprint's shallows. */
const SHALLOWS_SPEED_FACTOR = 0.45;
// Sailing feel (2026-11-24, user: "too fast and jolty"): the Black Pearl has weight. She gathers way
// over about a second, glides to a stop when you let go, and swings round to the drag direction at
// a limited rate — always moving the way her bow points — instead of snapping to it.
const SHIP_MAX_SPEED = 46; // world units per second (~1.5 hull lengths); was SEA_SPEED 150 flat out
const SHIP_ACCEL = 30; // units/s² while the drag asks for more speed
const SHIP_DECEL = 18; // units/s² when easing off / gliding after release
const SHIP_TURN_RATE = 2.4; // radians/s at full speed; slower when nearly stopped
const SHIP_BANK_MAX = 5; // degrees of lean in a hard turn
const WAKE_LIFE_MS = 2000;
const SEA_ZOOM_FACTOR = 0.62; // camera pulled back while aboard
/** Is any part of her hull (bow, middle, stern at the waterline) on a breakwater arm? (2026-11-24) */
function shipOnMole(x: number, y: number, angle: number): boolean {
  const o = ISLANDS.tortuga_cove.position;
  const c = Math.cos(angle), sn = Math.sin(angle);
  const pts = [-15, 0, 15].map((d) => ({ x: x - o.x + c * d, y: y - o.y + 4 + sn * d * 0.5 }));
  // the merchantmen tied up in the harbour are solid too
  for (const m of MOORED_SHIPS) {
    const mc = Math.cos((m.frame * Math.PI) / 16), ms = Math.sin((m.frame * Math.PI) / 16);
    for (const p of pts) {
      const dx = p.x - m.x, dy = p.y - (m.y + 4);
      if (Math.abs(dx * mc + dy * ms) < 17 && Math.abs(-dx * ms + dy * mc) < 6) return true;
    }
  }
  for (const arm of BP_MOLES) {
    for (let i = 0; i + 1 < arm.length; i++) {
      const [ax, ay] = arm[i], [bx, by] = arm[i + 1];
      const vx = bx - ax, vy = by - ay, L2 = vx * vx + vy * vy || 1;
      for (const p of pts) {
        const t = Math.max(0, Math.min(1, ((p.x - ax) * vx + (p.y - ay) * vy) / L2));
        if (Math.hypot(p.x - (ax + vx * t), p.y - (ay + vy * t)) < 6) return true;
      }
    }
  }
  return false;
}
function inPoly(x: number, y: number, pts: [number, number][]) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i];
    const [xj, yj] = pts[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
/** Tortuga's mud (the swamp) and wasp nests slow you down on foot. */
function hazardSpeedFactor(p: { x: number; y: number }) {
  const o = ISLANDS.tortuga_cove.position;
  const x = p.x - o.x;
  const y = p.y - o.y;
  if (BP_MUD.some((poly) => inPoly(x, y, poly))) return 0.55;
  if (BP_HAZARDS.some((h) => h.kind === 'wasps' && Math.hypot(x - h.x, y - h.y) <= h.r)) return 0.7;
  return 1;
}
/** Stride length per animation frame (world units) — 8 frames make one full two-step cycle. */
// Measured from the frames: in walk_e a planted boot travels ~10 sprite px per frame, and one sprite
// px is ~0.115 world units (128px canvas drawn 14.7 units tall) — so ~1.2 units/frame keeps the
// planted foot still on the ground. Slightly longer here so he doesn't look like he's pedalling.
// v3 (3D Scally, 2027-01-01): measured from the rig — one 10-frame walk cycle carries him 0.7236 model units
// and one run cycle 1.0315; his 1.2343-unit figure is drawn 12.1 world units tall (same as v2), so
// 9.8 world units per model unit. Stepping exactly this far per frame keeps the planted foot still.
const WALK_UNITS_PER_FRAME = 0.71;
const RUN_UNITS_PER_FRAME = 1.01;
/** Never step faster than this (ms per frame), so a fast drag can't blur his legs. */
const MIN_STRIDE_FRAME_MS = 33;
/** Drag this far, as a multiple of MAX_DRAG (full walking speed), and Scally runs instead of walks.
 *  1.6 = about 112px: a normal drag walks, a deliberate long push runs (user: "he seems to run a lot"). */
const RUN_DRAG_THRESHOLD = 1.6;
// Slower walk + a run (user's choice for the 3D Scally): a walk fast enough to keep the planted foot still
// at ~25 frames a second, and a run for big joystick drags (RUN_SPEED_FACTOR) or when heat is high.
const ON_PATH_SPEED = 18; // world units per second — walking an actual street/path
const RUN_SPEED_FACTOR = 1.65;
// Cutting across open grass/scenery instead of following a street reads as harder going, and
// nudges players toward the authored street network instead of beelining through decor.
const OFF_PATH_SPEED = 11; // world units per second
// How close to a street segment counts as "on it" — half the widest street's drawn stroke (16
// world units on the minimap) plus a little slack, so walking isn't punished for being a few
// pixels off dead-center of the line.
const PATH_WALK_RADIUS = 20;
const PLAYER_COLLISION_RADIUS = 3;
// A "garden" buffer beyond the house's own 13-unit visual footprint, so players can't cut
// straight through what reads as someone's yard — tightest real house-house gap is 40 units,
// house-building is 35.8 (checked programmatically), both comfortably clear of 12+12 or 12+24.
const HOUSE_COLLISION_RADIUS = 12;
// Buildings previously had no collision at all — the player could walk straight through a
// tavern or fort's sprite without ever entering it. Kept below `ENTER_RADIUS` (26) minus
// `PLAYER_COLLISION_RADIUS` — a radius as large as the visual footprint (BUILDING_SIZE/2 = 22)
// would physically block the player before they ever got close enough to trigger the "Enter?"
// prompt at all, since that prompt only fires within ENTER_RADIUS of the building's center.
const BUILDING_COLLISION_RADIUS = 15;
// Placeholder-box label size for SHOW_BUILDINGS (see that flag's comment) — deliberately NOT the
// old BUILDING_SIZE*1.7 "make room for real art" bump, since there's no art to make room for right
// now, just a name. Set to BUILDING_COLLISION_RADIUS*2 — the building's own real, already-tuned
// walkable footprint — rather than the bigger BUILDING_SIZE (44): checked programmatically against
// every real Tortuga building position, the tightest building-to-building gap in the actual data
// is 33.9 units (4 pairs of close neighbors, e.g. The Ropewalk/Shipwright's Slip), so a uniform
// 44-wide box (let alone the old 74.8 art-sized one) visually overlapped those pairs even though
// nothing about the real layout is broken — this is the largest uniform box that can render every
// building's true position without any two boxes overlapping.
const BUILDING_LABEL_SIZE = BUILDING_COLLISION_RADIUS * 2;
// Visual "fenced yard" patches, drawn behind the house/building sprite — sized a little past
// their respective collision radii so the tinted grass reads as the reason you can't cut through,
// not just an invisible wall.
// Disabled 2026-08-04 per direct feedback: with the Old Town packed into tight, adjacent row
// houses, the garden rings just made everything look crowded/messy again. Purely a render-time
// toggle — the offset math, collision radii, and precomputed *_GARDEN_OFFSETS below are all still
// intact and cost nothing when off, so flipping this back to `true` is the entire un-revert.
const SHOW_GARDENS = false;
// Was disabled 2026-08-14 per direct feedback: the building sprites were cut/placed badly enough
// (wrong scale, wrong offsets relative to the street grid) to need a real re-pass, and they were
// making it hard to judge the street/road layout on its own. Briefly flipped back on 2026-09-10 as
// labeled placeholder boxes (item 210), then off again below — "I want the island the correct
// size and dimensions first... Remove all buildings and roads for now" — so buildings, real art or
// placeholder boxes alike, are off again while the island shape/dock get checked in isolation.
const SHOW_BUILDINGS = false;
// Tortuga Cove art pass v2 (2026-11-14): painted terrain backdrop + front-facing, street-facing
// building/house/prop sprites from src/data/tortugaV2.ts. Independent of the SHOW_* scaffolding
// layers above, so it can be flipped off on its own to compare against the old layer rebuild.
const SHOW_TORTUGA_V2 = true;
const SHOW_OLD_IDLE_FLOURISHES = false;
const SHOW_2D_SHOULDER_CLIMB = true; // now the 3D Cheeky climb (drawn over Scally), not the old 2D sprite

/** Every Tortuga v2 sprite (buildings, houses, street props) as one list sorted by its ground line
 * (bottom edge), so nearer things overlap farther ones correctly. Static — built once. Sprites are
 * bottom-anchored on their footprint's bottom edge and drawn slightly wider than the footprint
 * (eaves/props overhang), matching how the art pass render was composed. */
/** Town centre (2026-11-14): data-driven scene from src/town/ (layout + asset registry). Inside the
 * layout's clear rects the old v2 buildings, houses and props are hidden; every building the new
 * town places is hidden from its old v2 spot too. */
const TOWN_SCENE = buildTownScene(TORTUGA_TOWN_LAYOUT, TORTUGA_TOWN_ASSETS, ISLANDS.tortuga_cove.position);
const inTownDistrict = (x: number, y: number) =>
  TOWN_SCENE.clear.some((r) => x > r.l && x < r.r && y > r.t && y < r.b);
const keepOldStructure = (s: { buildingId: string | null; x: number; y: number }) =>
  !(s.buildingId && TOWN_SCENE.buildingIds.has(s.buildingId)) && !inTownDistrict(s.x, s.y);
const keepOldProp = (p: { id: string; x: number; y: number }) => !inTownDistrict(p.x, p.y);
/** Door points (absolute world coords). */
const TOWN_DOORS = TOWN_SCENE.doors;
const TOWN_DOOR_RADIUS = 9;
const TORTUGA_TOWN_SCENE_SPRITES = [...TOWN_SCENE.sprites].sort((a, b) => a.z - b.z).map(renderSceneSprite);
const TORTUGA_TOWN_GROUND = [...TOWN_SCENE.ground.map(renderGroundTile), ...TOWN_SCENE.decals.map(renderDecal)];
// The painted town's outer band (EDGE units) is drawn from alpha-feathered strips instead of the
// hard-edged JPG chunks, so the painting melts into the island art around it rather than ending
// on a straight seam. Chunks are clipped to the inner rect; strips cover the band.
const TORTUGA_TOWN_FEATHERED = (() => {
  const EDGE = 67 / 4.8;
  const ds = TOWN_SCENE.decals;
  if (!ds.length) return TORTUGA_TOWN_GROUND;
  const L = Math.min(...ds.map((d) => d.left));
  const T = Math.min(...ds.map((d) => d.top));
  const R = L + 450;
  const B = T + 2336 / 4.8;
  const strip = (key: string, src: ImageSourcePropType, left: number, top: number, w: number, h: number) => (
    <RNImage key={key} source={src} resizeMode="stretch" style={{ position: 'absolute', left, top, width: w, height: h }} />
  );
  return [
    ...TOWN_SCENE.ground.map(renderGroundTile),
    <View key="town-clip" style={{ position: 'absolute', left: L + EDGE, top: T + EDGE, width: R - L - 2 * EDGE, height: B - T - 2 * EDGE, overflow: 'hidden' }}>
      {ds.map((d) => renderDecal({ ...d, left: d.left - L - EDGE, top: d.top - T - EDGE }))}
    </View>,
    strip('edge-t', require('../../assets/sprites/tortuga_town/life/edge_top.png'), L, T, R - L, EDGE),
    strip('edge-b', require('../../assets/sprites/tortuga_town/life/edge_bottom.png'), L, B - EDGE, R - L, EDGE),
    strip('edge-l', require('../../assets/sprites/tortuga_town/life/edge_left.png'), L, T + EDGE, EDGE, B - T - 2 * EDGE),
    strip('edge-r', require('../../assets/sprites/tortuga_town/life/edge_right.png'), R - EDGE, T + EDGE, EDGE, B - T - 2 * EDGE),
  ];
})();

/** Solid rectangles (world coords) for every Tortuga v2 building and house, covering the whole
 * drawn sprite (footprint plus roof). The player token always renders on top of the sprite layer,
 * so letting him walk "behind" a roof would draw him standing on it — the full sprite is solid
 * instead. Doors sit on each sprite's bottom edge, well inside ENTER_RADIUS of the building centre. */
const TORTUGA_V2_SOLID_RECTS = (() => {
  const o = ISLANDS.tortuga_cove.position;
  const rects: { l: number; r: number; t: number; b: number }[] = [];
  const add = (x: number, bottom: number, w: number, h: number) =>
    rects.push({ l: o.x + x - w / 2 + 1, r: o.x + x + w / 2 - 1, t: o.y + bottom - h + 2, b: o.y + bottom });
  // These four have doors boxed in by a neighbouring sprite or set too far from their entry point,
  // so they stay walk-through until the layout is adjusted.
  const notSolid = new Set(['tortuga_fort', 'tortuga_vendue_house', 'tortuga_coopers_yard', 'tortuga_smithy']);
  TORTUGA_V2_STRUCTURES.forEach((s) => {
    if (notSolid.has(s.key) || !keepOldStructure(s)) return;
    const w = s.w * 1.12;
    add(s.x, s.y + s.h / 2, w, w * (TORTUGA_V2_ASPECT[s.key] ?? 1));
  });
  TORTUGA_V2_HOUSES.forEach((h) => {
    if (inTownDistrict(h.x, h.y)) return;
    const w = h.w * 1.02;
    add(h.x, h.y + h.h / 2, w, w * (TORTUGA_V2_ASPECT[`house:house_${h.variant + 1}`] ?? 1));
  });
  return rects.concat(TOWN_SCENE.solids);
})();

/** Blueprint (plan) mode: walk the island's layout plan instead of its art. Solids are the plan's
 * own buildings, trees and inland water outside the painted town, plus the town's walk map. */
const BLUEPRINT_SOLID_RECTS = (() => {
  const o = ISLANDS.tortuga_cove.position;
  const rects: { l: number; r: number; t: number; b: number }[] = [];
  for (let i = 0; i < BP_SOLIDS.length; i += 4) {
    rects.push({ l: o.x + BP_SOLIDS[i], r: o.x + BP_SOLIDS[i + 1], t: o.y + BP_SOLIDS[i + 2], b: o.y + BP_SOLIDS[i + 3] });
  }
  // the town's houses, harbour water and walls are in BP_SOLIDS too, matched to what the Art town
  // draws; the old painted town's blocks no longer line up with it, so they are not used here
  return rects;
})();
/** Art mode walks the painted island: the same solids, except that the plan's own tree discs (where the plan
 *  put trees, not where the art draws them) are swapped for the drawn trees' trunks. */
const ART_SOLID_RECTS = (() => {
  const o = ISLANDS.tortuga_cove.position;
  const rects = BLUEPRINT_SOLID_RECTS;
  // The plan's own tree discs sit where the plan put trees, not where the art draws them: drop those
  // and make the drawn trees solid at their trunks instead (crowns are walkable, he passes behind them).
  const planTrees: [number, number][] = [];
  for (let i = 0; i < BP_TREES.length; i += 3) if (BP_TREES[i + 2] !== 3) planTrees.push([o.x + BP_TREES[i], o.y + BP_TREES[i + 1]]);
  const inPlanTree = (r: { l: number; r: number; t: number; b: number }) =>
    r.r - r.l <= 4 && r.b - r.t <= 4 && planTrees.some(([x, y]) => r.l >= x - 2 && r.r <= x + 2 && r.t >= y - 2 && r.b <= y + 2);
  const kept = rects.filter((r) => !inPlanTree(r));
  // trunk footprints, moved up by the boots offset because collision tests his position, not his feet;
  // slideAroundRects pads every box by 1.5, so the box itself is that much smaller than the trunk
  const PAD = 1.5;
  for (const t of treeTrunks(o)) {
    const hw = Math.max(0.15, t.hw - PAD);
    kept.push({ l: t.x - hw, r: t.x + hw, t: t.y - PLAYER_FEET - 0.15, b: t.y - PLAYER_FEET + 0.15 });
  }
  // fences, hedges and walls: thin lines along their feet, shortened by the pad at each end so gates stay open
  for (const f of fenceRects(o)) {
    const ew = f.r - f.l > f.b - f.t;
    const cx = (f.l + f.r) / 2, cy = (f.t + f.b) / 2 - PLAYER_FEET;
    if (ew) kept.push({ l: f.l + PAD, r: Math.max(f.l + PAD, f.r - PAD), t: cy - 0.1, b: cy + 0.1 });
    else kept.push({ l: cx - 0.1, r: cx + 0.1, t: f.t - PLAYER_FEET + PAD, b: Math.max(f.t + PAD, f.b - PAD) - PLAYER_FEET });
  }
  return kept;
})();
/** Debug: add ?solids=1 to the web URL to see every collision box. */
const SHOW_SOLIDS_DEBUG = typeof window !== 'undefined' && typeof window.location !== 'undefined' && /[?&]solids=1/.test(window.location.search ?? '');
// the town's doors now come with the plan (BP_DOORS); the old painted town's are kept only for ids the plan lacks
const BLUEPRINT_DOORS = TOWN_DOORS.filter((d) => !BP_DOORS.some((b) => b.id === d.id)).concat(
  BP_DOORS.map((d) => ({ id: d.id, x: ISLANDS.tortuga_cove.position.x + d.x, y: ISLANDS.tortuga_cove.position.y + d.y }))
);
/** The map shows the architect's plan by default (art is parked for now); `?art=1` on web shows art. */
/** `?nofog=1` (web review only): hide the discovery fog. */
const NO_FOG = (() => {
  try {
    return typeof window !== 'undefined' && !!window.location && /[?&]nofog=1/.test(window.location.search);
  } catch {
    return false;
  }
})();
function startInPlanMode() {
  try {
    return !(typeof window !== 'undefined' && !!window.location && /[?&]art=1/.test(window.location.search));
  } catch {
    return true;
  }
}

/** Playtest helper (web only): `?at=x,y` starts Scally at that spot, in Tortuga-relative world
 * units (the same coordinates as src/town/tortugaTownLayout.ts) — handy for checking one corner of
 * the town without walking there. Ignored anywhere else. */
function devStartPosition(): { x: number; y: number } {
  try {
    const q = typeof window !== 'undefined' && window.location ? new URLSearchParams(window.location.search).get('at') : null;
    const m = q?.match(/^(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)$/);
    if (m) {
      const o = ISLANDS.tortuga_cove.position;
      return { x: o.x + Number(m[1]), y: o.y + Number(m[2]) };
    }
  } catch {
    // not a browser
  }
  return START_POSITION;
}

function slideAroundRects(
  current: { x: number; y: number },
  raw: { x: number; y: number },
  rects: { l: number; r: number; t: number; b: number }[],
  pad: number
): { x: number; y: number } {
  const blocked = (p: { x: number; y: number }) =>
    rects.some((q) => p.x > q.l - pad && p.x < q.r + pad && p.y > q.t - pad && p.y < q.b + pad);
  if (!blocked(raw)) return raw;
  // Already inside one (e.g. an old save spawned there): let the player walk out freely.
  if (blocked(current)) return raw;
  const slideX = { x: raw.x, y: current.y };
  if (!blocked(slideX)) return slideX;
  const slideY = { x: current.x, y: raw.y };
  if (!blocked(slideY)) return slideY;
  return current;
}

const TORTUGA_V2_SPRITE_LAYER = (() => {
  const origin = ISLANDS.tortuga_cove.position;
  // Everything in absolute world coords, depth-sorted by ground line.
  const items: { z: number; el: React.ReactElement }[] = [];
  const img = (key: string, source: ImageSourcePropType, x: number, bottom: number, w: number, h: number, flip?: boolean) =>
    items.push({
      z: origin.y + bottom,
      el: (
        <RNImage
          key={key}
          source={source}
          resizeMode="stretch"
          style={{ position: 'absolute', left: origin.x + x - w / 2, top: origin.y + bottom - h, width: w, height: h, transform: flip ? [{ scaleX: -1 }] : undefined }}
        />
      ),
    });
  TORTUGA_V2_STRUCTURES.forEach((s) => {
    if (!keepOldStructure(s)) return;
    const w = s.w * 1.12;
    img(`t2b-${s.key}`, TORTUGA_V2_BUILDING_SPRITES[s.key], s.x, s.y + s.h / 2, w, w * (TORTUGA_V2_ASPECT[s.key] ?? 1));
  });
  TORTUGA_V2_HOUSES.forEach((h, i) => {
    if (inTownDistrict(h.x, h.y)) return;
    const w = h.w * 1.02;
    img(`t2h-${i}`, TORTUGA_V2_HOUSE_SPRITES[h.variant], h.x, h.y + h.h / 2, w, w * (TORTUGA_V2_ASPECT[`house:house_${h.variant + 1}`] ?? 1), h.flip);
  });
  TORTUGA_V2_PROPS.forEach((p, i) => {
    if (!keepOldProp(p)) return;
    img(`t2p-${i}`, TORTUGA_V2_PROP_SPRITES[p.id], p.x, p.y, p.w, p.w * (TORTUGA_V2_ASPECT[`prop:${p.id}`] ?? 1));
  });
  TOWN_SCENE.sprites.forEach((sp) => items.push({ z: sp.z, el: renderSceneSprite(sp) }));
  items.sort((a, b) => a.z - b.z);
  return items.map((it) => it.el);
})();
// Disabled 2026-08-14, same request as SHOW_BUILDINGS above but taken further: "remove everything
// that isn't the ground" — so the street/road network itself, houses, decorative scenery/props,
// landmarks, ambient street NPCs, and every interactive map marker (quests, resource/salvage/
// treasure sites, the rescue point, Blackfin/Grace stages, Pirate Lord forts, the Black Pearl
// marker) are all gated off too, leaving only each island's ground polygon and the player token.
// Same render-time-only pattern throughout — no data deleted, nothing in gameStore touched. The
// intent is to rebuild this up in layers (ground now, then streets/roads per the standing request,
// then everything else) by flipping these back on one at a time rather than all at once.
//
// SHOW_STREETS flipped back on 2026-08-14 as one flag covering STREETS/PIERS/QUAYS/BREAKWATER
// together (roads AND the dock), then off again 2026-09-11 alongside SHOW_BUILDINGS above — but
// per that same request, the DOCK specifically should stay visible while roads and buildings come
// off ("build out the island and the dock to the correct dimensions and scale"), so PIERS/QUAYS/
// BREAKWATER were split out into their own `SHOW_DOCK` flag below rather than staying bundled in
// here. SHOW_STREETS itself now covers only the plain road/path network + its junction patches.
const SHOW_STREETS = false;
// Split out of SHOW_STREETS above 2026-09-11 so the harbor/dock structure — piers, the stone quay,
// the breakwater — can stay visible on its own while roads and buildings are off, per direct
// request to nail down "the island and the dock" first, in isolation. Same real tile-pattern
// texture as before (cobble for the quay/breakwater, the pier module for piers), nothing about the
// harbor's own data or rendering changed, just which flag gates it.
const SHOW_DOCK = true; // PIERS, QUAYS, BREAKWATER
const SHOW_HOUSES = false;
const SHOW_SCENERY = false; // SCENERY (trees/rocks), PROPS, decorative DOCKED_BOATS/OFFSHORE_SHIPS
const SHOW_LANDMARKS = false;
const SHOW_STREET_NPCS = false;
// Every interactive world marker that isn't a building: side quests, resource/salvage/treasure
// sites, the rescue point, Blackfin/Grace story-stage markers, Pirate Lord forts, the Black Pearl
// marker, and the matching edge-of-screen indicators/minimap blips for all of the above.
const SHOW_MAP_MARKERS = false;
const HOUSE_GARDEN_RADIUS = 18;
const BUILDING_GARDEN_RADIUS = 30;
// Street NPCs are much smaller than the player on screen, so they get a tighter collision
// footprint — otherwise they'd feel like they're bumping into houses far from their own sprite.
const NPC_COLLISION_RADIUS = 2;
const NPC_WANDER_SPEED_SCALE = 0.6; // wandering reads better slower than a purposeful walk
const NPC_ARRIVE_RADIUS = 4; // world units — close enough to a target to pick a new one
// The residential grid's own streets can be very long (a single avenue can span the whole town),
// so picking a random point anywhere on a "connected" segment let NPCs wander much further from
// their authored flavor spot than intended — reads as running around the whole map instead of
// keeping to a local patrol route. Bounding every retarget to within this distance of the NPC's
// original anchor keeps them exactly on real street points while staying local.
const NPC_PATROL_RADIUS = 45;
const DEADZONE = 12; // px of drag before movement starts
// Below this, `isMoving` (the animation-facing flag) is allowed to drop back to false. Deliberately
// lower than DEADZONE itself: a drag distance oscillating in the gap between the two (hand tremor,
// a slow drag hovering right at the edge) no longer toggles isMoving at all, only a genuine
// start/stop does. Real movement (directionRef) still stops exactly at DEADZONE, unchanged — only
// the animation flag got the hysteresis. See scallySprites.ts's IDLE_SOURCES doc comment for why
// this needed fixing before a real idle stance was safe to wire in.
const STOP_DEADZONE = 4;
const MAX_DRAG = 70; // px of drag for full speed
const ENCOUNTER_TICK_MS = 1400;
const BOARD_REACH = 42; // how close you must stand to the anchored ship to board her
const HOME_WATERS_RADIUS = 720; // world units round Tortuga's centre with no sea fights
/** Dev/test: `?calm=1` turns off random encounters so sailing and walking can be tried uninterrupted. */
const CALM_SEAS = typeof window !== 'undefined' && !!window.location && new URLSearchParams(window.location.search).get('calm') === '1';

/** Shared circle-vs-circle obstacle collision with axis-separated sliding: if the full move is
 * blocked, retry the X-only and Y-only projections before giving up, so both the player and
 * street NPCs can slide along an obstacle's edge instead of hard-stopping or clipping through. */
function slideAroundObstacles(
  current: { x: number; y: number },
  raw: { x: number; y: number },
  obstacles: { x: number; y: number }[],
  keepOutRadius: number
): { x: number; y: number } {
  const blocked = (pos: { x: number; y: number }) =>
    obstacles.some((o) => Math.hypot(pos.x - o.x, pos.y - o.y) < keepOutRadius);
  if (!blocked(raw)) return raw;
  const slideX = { x: raw.x, y: current.y };
  if (!blocked(slideX)) return slideX;
  const slideY = { x: current.x, y: raw.y };
  if (!blocked(slideY)) return slideY;
  return current;
}

/** Whether a world point is close enough to a real street/path segment to count as "on it" for
 * movement-speed purposes. Islands with no authored street data (most of them — only Tortuga and
 * New Providence have a street network so far) always read as on-path here, so the off-path speed
 * penalty only ever applies somewhere it's actually possible to find and follow a path; it would
 * otherwise nerf every step taken on every other island. */
function isOnPath(
  worldPoint: { x: number; y: number },
  island: { id: string; position: { x: number; y: number } }
): boolean {
  const segments = streetsForIsland(island.id);
  if (segments.length === 0) return true;
  // STREETS stores each segment relative to its island's center, so the world point has to be
  // converted the same way before comparing against it (nearestStreetSegment/closestPointOnSegment
  // both operate in that same island-relative space, same convention street NPCs already use).
  const relativePoint = { x: worldPoint.x - island.position.x, y: worldPoint.y - island.position.y };
  const nearest = nearestStreetSegment(relativePoint, island.id);
  return (
    !!nearest &&
    Math.hypot(relativePoint.x - nearest.point.x, relativePoint.y - nearest.point.y) <= PATH_WALK_RADIUS
  );
}

function closestPointOnSegment(
  p: { x: number; y: number },
  a: { x: number; y: number },
  b: { x: number; y: number }
): { x: number; y: number } {
  const abx = b.x - a.x;
  const aby = b.y - a.y;
  const lenSq = abx * abx + aby * aby;
  if (lenSq === 0) return { ...a };
  const t = Math.max(0, Math.min(1, ((p.x - a.x) * abx + (p.y - a.y) * aby) / lenSq));
  return { x: a.x + abx * t, y: a.y + aby * t };
}

/** Shortest distance from a point to any real pier's line — used to gate the Black Pearl's
 * furled-sail art (which bakes in a pier's dock posts) so it only ever shows up genuinely near a
 * jetty, never floating phantom timbers over a plain beach landing. */
function distanceToNearestPier(point: { x: number; y: number }): number {
  let best = Infinity;
  for (const p of PIERS) {
    const islandPos = ISLANDS[p.islandId].position;
    const from = { x: islandPos.x + p.from.x, y: islandPos.y + p.from.y };
    const to = { x: islandPos.x + p.to.x, y: islandPos.y + p.to.y };
    const closest = closestPointOnSegment(point, from, to);
    const d = Math.hypot(point.x - closest.x, point.y - closest.y);
    if (d < best) best = d;
  }
  return best;
}

interface PathObstacle {
  from: { x: number; y: number };
  to: { x: number; y: number };
  halfWidth: number; // half the drawn stroke width, i.e. how far the paint reaches off the centerline
}

/** Every real, drawn path on an island — streets (width depends on 'main'/'path' style), piers,
 * and quays — as a flat list of segments a garden needs to stay clear of. Not BREAKWATER: that's
 * a rubble arm out at sea, never near a house/building garden. */
function pathObstaclesForIsland(islandId: string): PathObstacle[] {
  return [
    ...streetsForIsland(islandId).map((s) => ({
      from: s.from,
      to: s.to,
      halfWidth: s.style === 'main' ? 14 : 4,
    })),
    ...PIERS.filter((p) => p.islandId === islandId).map((p) => ({ from: p.from, to: p.to, halfWidth: 10 })),
    ...QUAYS.filter((q) => q.islandId === islandId).map((q) => ({ from: q.from, to: q.to, halfWidth: 8 })),
  ];
}

/** Nudges a garden circle's center away from whichever real path it would otherwise overlap, so
 * the tinted yard never geometrically overlaps a path — the house/building icon itself stays
 * exactly where it always was (fronting the street is fine and expected; it's the yard that
 * shouldn't spill onto the road). A few relaxation passes: each nudge can occasionally bring the
 * center nearer to a *different* nearby path than the one just cleared, so repeating a handful of
 * times converges on a spot clear of everything nearby without an expensive full solve. Computed
 * once at module load — house/building/street positions are static data, not per-render state —
 * so this never runs on the movement tick. */
function computeGardenOffset(
  entityOffset: { x: number; y: number },
  islandId: string,
  gardenRadius: number
): { x: number; y: number } {
  const obstacles = pathObstaclesForIsland(islandId);
  if (obstacles.length === 0) return entityOffset;
  let center = { ...entityOffset };
  for (let pass = 0; pass < 4; pass++) {
    let nearestPoint: { x: number; y: number } | null = null;
    let nearestHalfWidth = 0;
    let nearestDist = Infinity;
    for (const o of obstacles) {
      const point = closestPointOnSegment(center, o.from, o.to);
      const dist = Math.hypot(center.x - point.x, center.y - point.y);
      if (dist < nearestDist) {
        nearestDist = dist;
        nearestPoint = point;
        nearestHalfWidth = o.halfWidth;
      }
    }
    if (!nearestPoint) break;
    const needed = gardenRadius + nearestHalfWidth;
    if (nearestDist >= needed) break;
    let dx = center.x - nearestPoint.x;
    let dy = center.y - nearestPoint.y;
    let d = Math.hypot(dx, dy);
    if (d < 0.01) {
      dx = 0;
      dy = 1;
      d = 1;
    }
    center = { x: nearestPoint.x + (dx / d) * needed, y: nearestPoint.y + (dy / d) * needed };
  }
  return center;
}

// Precomputed once at module load, in the same island-relative units as `house.offset`/
// `building.offset` — parallel to HOUSES/BUILDINGS by index/id respectively.
const HOUSE_GARDEN_OFFSETS: { x: number; y: number }[] = HOUSES.map((house) =>
  computeGardenOffset(house.offset, house.islandId, HOUSE_GARDEN_RADIUS)
);
const BUILDING_GARDEN_OFFSETS: Record<string, { x: number; y: number }> = Object.fromEntries(
  BUILDINGS.map((building) => [
    building.id,
    computeGardenOffset(building.offset, building.islandId, BUILDING_GARDEN_RADIUS),
  ])
);

/** Clamps a world-space target to the edge of the visible viewport along the ray from the player
 * (screen center) to the target, so an off-screen point of interest gets a small icon pinned to
 * whichever edge it lies behind — the icon "orbits" the screen border as the player moves, same
 * idea as an off-screen objective marker in most open-world games. Returns null if the target is
 * already inside the visible area (its own on-map marker is enough, no edge icon needed).
 */
function edgeIndicatorPosition(
  player: { x: number; y: number },
  target: { x: number; y: number },
  viewport: { width: number; height: number },
  margin: number
): { x: number; y: number } | null {
  const dx = (target.x - player.x) * ZOOM;
  const dy = (target.y - player.y) * ZOOM;
  const halfW = viewport.width / 2 - margin;
  const halfH = viewport.height / 2 - margin;
  if (Math.abs(dx) <= halfW && Math.abs(dy) <= halfH) return null;
  const tX = dx !== 0 ? halfW / Math.abs(dx) : Infinity;
  const tY = dy !== 0 ? halfH / Math.abs(dy) : Infinity;
  const t = Math.min(tX, tY);
  return { x: viewport.width / 2 + dx * t, y: viewport.height / 2 + dy * t };
}

/** Finds a house-free spot near a building's door to place the player when they exit, radiating
 * outward from the entry point's own direction/distance first before fanning out to other angles.
 * The naive fixed-distance push used before this existed could land the player inside a nearby
 * house's collision zone (several Tortuga buildings have a house closer than the push distance),
 * leaving them wedged in the doorway with no clear direction to move. */
function findClearExitSpot(
  buildingPos: { x: number; y: number },
  awayDx: number,
  awayDy: number,
  awayDist: number,
  baseDist: number,
  houseObstacles: { x: number; y: number }[],
  keepOutRadius: number
): { x: number; y: number } {
  const blocked = (pos: { x: number; y: number }) =>
    houseObstacles.some((h) => Math.hypot(pos.x - h.x, pos.y - h.y) < keepOutRadius);

  const baseAngle = Math.atan2(awayDy, awayDx);
  const extraDistances = [0, 10, 20, 30, 40, 60, 80, 100];
  const angleOffsetsDeg = [0, 30, -30, 60, -60, 90, -90, 135, -135, 180];

  for (const offsetDeg of angleOffsetsDeg) {
    const angle = baseAngle + (offsetDeg * Math.PI) / 180;
    for (const extra of extraDistances) {
      const d = baseDist + extra;
      const candidate = { x: buildingPos.x + Math.cos(angle) * d, y: buildingPos.y + Math.sin(angle) * d };
      if (!blocked(candidate)) return candidate;
    }
  }
  // Should be unreachable given the search above, but never leave the player with no fallback.
  return { x: buildingPos.x + (awayDx / awayDist) * baseDist, y: buildingPos.y + (awayDy / awayDist) * baseDist };
}

interface NpcSimState {
  x: number;
  y: number;
  targetX: number;
  targetY: number;
  candidateSegments: StreetSegment[];
  anchorPoint: { x: number; y: number };
}

/** Picks a random point from the candidate segments, retrying until it lands within
 * `NPC_PATROL_RADIUS` of the NPC's home anchor — falls back to the anchor itself if nothing
 * turns up nearby (e.g. every connected segment happens to be a long one), so an NPC always has
 * a valid, on-street target without ever needing to roam far to find one. */
function pickPatrolTarget(
  anchorPoint: { x: number; y: number },
  candidateSegments: StreetSegment[]
): { x: number; y: number } {
  for (let attempt = 0; attempt < 12; attempt++) {
    const point = randomPointOnSegment(
      candidateSegments[Math.floor(Math.random() * candidateSegments.length)]
    );
    if (Math.hypot(point.x - anchorPoint.x, point.y - anchorPoint.y) <= NPC_PATROL_RADIUS) {
      return point;
    }
  }
  return anchorPoint;
}

/** Every street NPC now shares the exact same walking-person glyph as the player, so without some
 * per-NPC variation the whole street would be identical figures. A `hue-rotate` filter on the whole
 * glyph was tried first and rejected: it shifts every colored pixel together, which recolors the
 * skin tone right along with the clothes (reported as "skin isn't human-coloured any more" — a real
 * bug, not a style nitpick). Emoji glyphs have no separate, addressable "clothing" layer to filter
 * in isolation, so instead of touching the glyph at all, a small solid-color patch is drawn over
 * just the torso — the glyph itself (skin included) renders completely untouched underneath/around
 * it. Hash of the id keeps each NPC's color fixed across renders instead of flickering randomly. */
function npcClothingColor(npcId: string): string {
  let hash = 0;
  for (let i = 0; i < npcId.length; i++) hash += npcId.charCodeAt(i);
  return `hsl(${hash % 360}, 65%, 42%)`;
}

function initNpcSim(npc: StreetNpc): NpcSimState {
  const nearest = nearestStreetSegment(npc.anchor, npc.islandId);
  if (!nearest) {
    // No streets registered for this island — stay put rather than crash; shouldn't happen for
    // any island that actually has street NPCs.
    return {
      x: npc.anchor.x,
      y: npc.anchor.y,
      targetX: npc.anchor.x,
      targetY: npc.anchor.y,
      candidateSegments: [],
      anchorPoint: npc.anchor,
    };
  }
  const candidateSegments = connectedSegments(nearest.segment, npc.islandId);
  const anchorPoint = nearest.point;
  const target = pickPatrolTarget(anchorPoint, candidateSegments);
  return {
    x: anchorPoint.x,
    y: anchorPoint.y,
    targetX: target.x,
    targetY: target.y,
    candidateSegments,
    anchorPoint,
  };
}
const TICK_MS = 33;
/** Share of the player-camera gap closed each tick (~0.3 s to settle). */
const CAMERA_EASE = 0.16;

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

export default function MapScreen({ navigation }: Props) {
  const isFocused = useIsFocused();
  const [viewport, setViewport] = useState({ width: 0, height: 0 });
  const [player, setPlayer] = useState(devStartPosition);
  const [planMode, setPlanMode] = useState(startInPlanMode);
  const planModeRef = useRef(planMode);
  const [planLayers, setPlanLayers] = useState<Record<string, boolean>>(DEFAULT_PLAN_LAYERS);
  const discoveredDistricts = useGameStore((s) => s.discoveredDistricts);
  const discoverDistrict = useGameStore((s) => s.discoverDistrict);
  const discoveredRef = useRef(discoveredDistricts);
  discoveredRef.current = discoveredDistricts;
  const cliffToastRef = useRef(false);
  // District errands: a local in each district wants something gathered.
  const completedErrands = useGameStore((s) => s.completedErrands);
  const completeErrand = useGameStore((s) => s.completeErrand);
  const resourcesHeld = useGameStore((s) => s.resources);
  const [nearbyErrandId, setNearbyErrandId] = useState<string | null>(null);
  const nearbyErrandRef = useRef<string | null>(null);
  const completedErrandsRef = useRef(completedErrands);
  completedErrandsRef.current = completedErrands;
  const addResource = useGameStore((s) => s.addResource);
  const addCrewMember = useGameStore((s) => s.addCrewMember);
  const unlockFerry = useGameStore((s) => s.unlockFerry);
  const spendGold = useGameStore((s) => s.spendGold);
  const ferryUnlocked = useGameStore((s) => s.ferryUnlocked);
  const ferryUnlockedRef = useRef(ferryUnlocked);
  ferryUnlockedRef.current = ferryUnlocked;
  // Rowboat taxi stop the player is standing at, and the last signpost read (so it fires once).
  const [nearbyFerry, setNearbyFerry] = useState<number | null>(null);
  const nearbyFerryRef = useRef<number | null>(null);
  const lastSignpostRef = useRef<number | null>(null);
  // Trigger spots the player is standing in (so each fires once per visit).
  const insideSpotsRef = useRef<Set<string>>(new Set());
  // Whole-island view: zoomed right out over the island Scally is on; movement pauses.
  const [overview, setOverview] = useState(false);
  // Ship's journal and the guidance arrow (null = follow the nearest errand automatically).
  const [showJournal, setShowJournal] = useState(false);
  const [showInspector, setShowInspector] = useState(
    () => typeof window !== 'undefined' && typeof window.location !== 'undefined' && /[?&]inspect=1/.test(window.location.search ?? '')
  );
  const [tracked, setTracked] = useState<TrackTarget | null>(null);
  const dugSpots = useGameStore((s) => s.dugSpots);
  const seenClues = useGameStore((s) => s.seenClues);
  const foundSkulls = useGameStore((s) => s.foundSkulls);
  const unlockedShortcuts = useGameStore((s) => s.unlockedShortcuts ?? []);
  const [showFullMap, setShowFullMap] = useState(false);
  const searchedRef = useRef<Map<string, number>>(new Map());
  const readBottles = useGameStore((s) => s.readBottles);
  const overviewRef = useRef(false);
  overviewRef.current = overview;
  // Plan editor: drag buildings, props and trees; edits saved on the device and exportable.
  const [editMode, setEditMode] = useState(false);
  const editModeRef = useRef(false);
  editModeRef.current = editMode;
  const [edits, setEdits] = useState<PlanEdits>(EMPTY_EDITS);
  const editsRef = useRef(edits);
  editsRef.current = edits;
  const [editSelected, setEditSelected] = useState<string | null>(null);
  const editDragRef = useRef<{ item: EditItem; start: [number, number] } | null>(null);
  // On web a tap inside the map's gesture area can deliver onPress twice; editor buttons ignore the echo.
  const lastEditPressRef = useRef(0);
  const editPressOnce = () => {
    const now = Date.now();
    if (now - lastEditPressRef.current < 300) return false;
    lastEditPressRef.current = now;
    return true;
  };
  useEffect(() => {
    loadEdits().then(setEdits);
  }, []);
  const inShallowsRef = useRef(false);
  const [showLayerPanel, setShowLayerPanel] = useState(false);
  planModeRef.current = planMode;
  // Camera eases after the player instead of being nailed to them; Scally's screen position is
  // offset by the gap, so he leads slightly into a walk and the view catches up when he stops.
  const [cam, setCam] = useState(player);
  const camRef = useRef(player);
  const viewIsland = islandAtPoint(player) ?? null;
  // Rounded camera for things that only need to know roughly where we are (which islands to mount).
  const camCoarse = useMemo(() => ({ x: Math.round(cam.x / 200) * 200, y: Math.round(cam.y / 200) * 200 }), [Math.round(cam.x / 200), Math.round(cam.y / 200)]);
  const [dragKnob, setDragKnob] = useState<{ x: number; y: number } | null>(null);
  const [dragOrigin, setDragOrigin] = useState<{ x: number; y: number } | null>(null);
  const [zoneLabel, setZoneLabel] = useState('Tortuga Cove');
  const [zoneDescription, setZoneDescription] = useState(
    'Your home port. Calm waters, no trouble here.'
  );

  const crew = useGameStore((s) => s.crew);
  const gold = useGameStore((s) => s.gold);
  const heat = useGameStore((s) => s.heat);
  const healAllCrew = useGameStore((s) => s.healAllCrew);
  const setWildEncounter = useGameStore((s) => s.setWildEncounter);
  const addHeat = useGameStore((s) => s.addHeat);
  const setCurrentBuilding = useGameStore((s) => s.setCurrentBuilding);
  const defeatedLordIds = useGameStore((s) => s.defeatedLordIds);
  const setCurrentPirateLord = useGameStore((s) => s.setCurrentPirateLord);
  const acceptedQuestIds = useGameStore((s) => s.acceptedQuestIds);
  const completedQuestIds = useGameStore((s) => s.completedQuestIds);
  const setCurrentSideQuest = useGameStore((s) => s.setCurrentSideQuest);
  const gatherResource = useGameStore((s) => s.gatherResource);
  const resourceNodeCooldowns = useGameStore((s) => s.resourceNodeCooldowns);
  const shipUpgrades = useGameStore((s) => s.shipUpgrades);
  const salvageCooldowns = useGameStore((s) => s.salvageCooldowns);
  const salvageSite = useGameStore((s) => s.salvageSite);
  const foundTreasureIds = useGameStore((s) => s.foundTreasureIds);
  const findTreasureSite = useGameStore((s) => s.findTreasureSite);
  const inventory = useGameStore((s) => s.inventory);
  const completedBlackfinStageIds = useGameStore((s) => s.completedBlackfinStageIds);
  const setCurrentBlackfinStage = useGameStore((s) => s.setCurrentBlackfinStage);
  const completedGraceStageIds = useGameStore((s) => s.completedGraceStageIds);
  const setCurrentGraceStage = useGameStore((s) => s.setCurrentGraceStage);
  const capturedCrew = useGameStore((s) => s.capturedCrew);
  const blackPearlCaptured = useGameStore((s) => s.blackPearlCaptured);
  const blackPearlBoarded = useGameStore((s) => s.blackPearlBoarded);
  const blackPearlFrame = useGameStore((s) => s.blackPearlFrame);
  const blackPearlPosition = useGameStore((s) => s.blackPearlPosition);
  const boardBlackPearl = useGameStore((s) => s.boardBlackPearl);
  const disembarkBlackPearl = useGameStore((s) => s.disembarkBlackPearl);
  const [resourceToast, setResourceToast] = useState<string | null>(null);
  const resourceToastTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  // Walking near a building now just offers to let you in — it doesn't yank you inside — so you
  // can pass right by without stopping if you didn't actually want to go in.
  const [nearbyBuildingPrompt, setNearbyBuildingPrompt] = useState<Building | null>(null);
  const nearbyBuildingPromptIdRef = useRef<string | null>(null);
  // The Black Pearl is a single fixed entity (not a list of ids), so a plain boolean pair does
  // the same "don't re-set state every tick while still standing next to it" job the building
  // prompt's id-ref does.
  const [showBoardPrompt, setShowBoardPrompt] = useState(false);
  const boardPromptShownRef = useRef(false);
  const lastLandmarkIdRef = useRef<string | null>(null);
  const lastStreetNpcIdRef = useRef<string | null>(null);
  const [, setWanderTick] = useState(0);
  const npcSimRef = useRef<Map<string, NpcSimState>>(new Map());

  const directionRef = useRef<{ x: number; y: number } | null>(null);
  const [isMoving, setIsMoving] = useState(false);
  // The walking-man glyph's native art faces left, so "facing right" is the one that needs a flip.
  const [facingRight, setFacingRight] = useState(false);
  // Side-profile emoji only reads left/right; swap to a front-facing glyph when the drag is mostly
  // vertical so walking toward/away from the camera actually looks different from walking sideways.
  const [facingMode, setFacingMode] = useState<'side' | 'front'>('side');
  // True 8-directional facing for Captain Scally's sprite art (on land only — the sea token is
  // still the ship emoji, no ship sprite was cut). Bucketed the same way as the Black Pearl's own
  // `shipHeading` below (headingFromVector on the same drag vector) now that real diagonal walk art
  // exists — the old 4-cardinal-only hysteresis bucketing and its mid-turn pivot-flash workaround
  // are gone (see scallySprites.ts). Drives which of the 8 sliced walk-cycle frame sets to show;
  // walkSpriteFrame cycles through that set's own frame count (a flat 12 for every direction as of
  // the 3rd-generation walk sheet) while isMoving.
  const [facingDir, setFacingDir] = useState<FacingDirection>('s');
  const facingDirRef = useRef<FacingDirection>('s');
  facingDirRef.current = facingDir;
  const [walkSpriteFrame, setWalkSpriteFrame] = useState(0);
  // The idle breathing loop's own frame counter, cycled by a separate, slower interval than the
  // walk cycle's — see IDLE_SOURCES' doc comment in scallySprites.ts for why this is safe now.
  const [idleSpriteFrame, setIdleSpriteFrame] = useState(0);
  // Overrides the normal walk/idle render with one of Scally's single-frame emote poses for a fixed
  // hold time — see the effects below for the two triggers (door greeting, quest/lord win). Cleared
  // immediately if isMoving flips true while one is showing, so an emote can never freeze a stride
  // (the actual bug in item 79's first attempt was elsewhere — see scallySprites.ts — but this guard
  // costs nothing and removes any risk of repeating it).
  const [emoteOverlay, setEmoteOverlay] = useState<{ frames: any[] } | null>(null);
  const [emoteFrame, setEmoteFrame] = useState(0);
  const emoteTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  // The "prolonged idle" flourish — a full multi-frame animated vignette (juggling coins, reading
  // a map, dozing off, ...), distinct from the single-frame emotes above. Holds which flourish is
  // showing and its own frame counter, cycled by a dedicated interval at IDLE_FLOURISH_FRAME_MS
  // while set — see IDLE_FLOURISHES' doc comment in scallySprites.ts for why this replaced the old
  // single-static-pose pool.
  const [idleFlourish, setIdleFlourish] = useState<IdleFlourish | null>(null);
  const [idleFlourishFrame, setIdleFlourishFrame] = useState(0);
  const idleFlourishTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const idleFlourishHoldTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const idleFlourishFrameIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const prevDefeatedLordCountRef = useRef(defeatedLordIds.length);
  const prevCompletedQuestCountRef = useRef(completedQuestIds.length);
  // On-foot equivalent of shipStopSkid — flashes right as a forced (not-boarded) fight triggers.
  const [scallyAttackFlash, setScallyAttackFlash] = useState<'attack' | 'sword_ready' | null>(null);
  // Transient override for the header portrait's mood badge — a happy/laugh flash on a real win, or
  // an occasional idle wink while heat is totally clear. Takes priority over the plain heat-tier
  // face computed at render time below.
  const [captainFaceOverride, setCaptainFaceOverride] = useState<any>(null);
  const captainFaceOverrideTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  // Cheeky blinks every so often while perched on the docked, unboarded Black Pearl (see the ship
  // marker render below) — see monkeySprites.ts for why he lives there instead of trailing on foot.
  const [monkeyWinking, setMonkeyWinking] = useState(false);
  const showMonkeyOnDeck = !blackPearlBoarded && !blackPearlCaptured && !CHEEKY_ALWAYS_FOLLOW;
  const cheekyFollowing = !blackPearlBoarded && (blackPearlCaptured || CHEEKY_ALWAYS_FOLLOW);
  // Breadcrumb trail of Scally's recent positions; Cheeky sits CHEEKY_TRAIL units back along it,
  // so he follows the actual route walked (round corners, along streets) instead of cutting across.
  const cheekyCrumbsRef = useRef<{ x: number; y: number }[]>([]);
  const cheekyPrevRef = useRef<{ x: number; y: number } | null>(null);
  const cheekyDirRef = useRef<FacingDirection>('e');
  // How far Cheeky has travelled (world units): his gallop frames step by his own distance, so his bounds
  // cover the ground he actually moves over (no gliding).
  const cheekyDistRef = useRef(0);
  // Cheeky's own slow clock for his sitting idle loop.
  const [cheekyTick, setCheekyTick] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setCheekyTick((t) => (t + 1) % 1200), 300);
    return () => clearInterval(id);
  }, []);
  // After Scally has stood still a while, Cheeky scampers up onto his shoulder and rides there
  // until Scally moves again ('climbing' plays SCALLY_CHEEKY_CLIMB, 'riding' holds its last frame).
  const [shoulder, setShoulder] = useState<null | 'climbing' | 'riding'>(null);
  const [climbFrame, setClimbFrame] = useState(0);
  const cheeky = (() => {
    const crumbs = cheekyCrumbsRef.current;
    const last = crumbs[crumbs.length - 1];
    const jump = last ? Math.hypot(player.x - last.x, player.y - last.y) : Infinity;
    if (jump > 40) {
      // Fresh start or a teleport (building exit, fast travel): drop him just behind Scally.
      cheekyCrumbsRef.current = [{ x: player.x - 8, y: player.y + 1 }, { x: player.x, y: player.y }];
    } else if (jump > 0.5) {
      crumbs.push({ x: player.x, y: player.y });
      if (crumbs.length > CHEEKY_MAX_CRUMBS) crumbs.shift();
    }
    const trail = cheekyCrumbsRef.current;
    let remaining = CHEEKY_TRAIL;
    let pos = trail[trail.length - 1];
    for (let i = trail.length - 1; i > 0; i--) {
      const a = trail[i];
      const b = trail[i - 1];
      const seg = Math.hypot(a.x - b.x, a.y - b.y);
      if (seg >= remaining) {
        const t = remaining / seg;
        pos = { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t };
        remaining = 0;
        break;
      }
      remaining -= seg;
      pos = b;
    }
    const prev = cheekyPrevRef.current;
    if (prev) cheekyDistRef.current += Math.hypot(pos.x - prev.x, pos.y - prev.y);
    const facingLeft = prev && Math.abs(pos.x - prev.x) > 0.05 ? pos.x < prev.x : player.x < pos.x;
    if (prev) {
      const dx = pos.x - prev.x;
      const dy = pos.y - prev.y;
      if (Math.hypot(dx, dy) > 0.05) {
        cheekyDirRef.current = headingFromVector(dx, dy);
      }
    }
    cheekyPrevRef.current = pos;
    return { ...pos, facingLeft, dir: cheekyDirRef.current };
  })();
  useEffect(() => {
    if (!showMonkeyOnDeck) return;
    const id = setInterval(() => {
      setMonkeyWinking(true);
      setTimeout(() => setMonkeyWinking(false), MONKEY_WINK_HOLD_MS);
    }, MONKEY_WINK_INTERVAL_MS);
    return () => clearInterval(id);
  }, [showMonkeyOnDeck]);
  // The Black Pearl's own 8-way facing, driven by the same drag vector as facingDir above but
  // bucketed finer (the ship sheet was cut with real diagonal poses, unlike Scally's 4-direction
  // walk cycle). Only rendered while boarded, but harmless to keep updating unconditionally.
  const [shipHeading, setShipHeading] = useState<ShipHeading>('s');
  // Swaps the normal directional sprite for the sheet's 3-frame "APPROACH DOCK" loop once the
  // ship closes in on a pier, per the user's ask to use those frames on the way in.
  const [shipApproaching, setShipApproaching] = useState(false);
  const [shipApproachFrame, setShipApproachFrame] = useState(0);
  const shipApproachingRef = useRef(false);
  // Sails actually come down (furled DEPART_SPRITE pose) once she's within SHIP_FURL_RADIUS of a
  // real pier, still under way — pier-only, see SHIP_FURL_RADIUS's doc comment for why.
  const [shipFurling, setShipFurling] = useState(false);
  const shipFurlingRef = useRef(false);
  // Held for a beat right as the player re-boards, so pulling off the pier reads as a depart
  // instead of an instant cut from the docked marker to a mid-sail pose.
  const [shipDeparting, setShipDeparting] = useState(false);
  // Second beat of the depart sequence — the "Accelerate" pose, held briefly right after the
  // depart flash, once she's clear of the pier and picking up speed.
  const [shipAccelerating, setShipAccelerating] = useState(false);
  // A brief banked pose (left or right) shown right after shipHeading changes — see
  // turnDirectionFor's doc comment. Scally's own on-foot equivalent (turningFrame) was removed once
  // real 8-directional walk art made a pivot-flash workaround unnecessary (see scallySprites.ts).
  const [shipTurnBank, setShipTurnBank] = useState<'left' | 'right' | null>(null);
  const prevShipHeadingRef = useRef<ShipHeading>('s');
  // A wide "Stop/Skid" flash the instant a fight interrupts a sail (see startEncounter) — reads
  // as the ship being intercepted rather than an instant cut to the battle screen.
  const [shipStopSkid, setShipStopSkid] = useState(false);
  // The merchant vessel glimpsed crossing the Black Pearl's path right as triggerMerchant fires —
  // real 8-directional boat art (see shipSprites.ts's BOAT_DIRECTION_SOURCES) instead of the old
  // invisible instant-cut-to-battle behavior. Cleared alongside shipStopSkid once the flash ends.
  const [merchantShipFlash, setMerchantShipFlash] = useState<{ templateId: string; heading: ShipHeading } | null>(
    null
  );
  // How far the joystick is pushed (0-1 past the deadzone), used to scale the wake's size —
  // a light nudge trails a small wake, a full push trails the big one.
  const [dragIntensity, setDragIntensity] = useState(0);
  const isRunningRef = useRef(false);
  // Sitting on a bench (3D sit loop) until he moves again; value = the way he faces on the seat.
  const [sittingDir, setSittingDir] = useState<'n' | 'e' | 's' | 'w' | null>(null);
  // Continuous gentle sway while boarded and drifting (not actively sailing, not docked) —
  // stacks with walkBounce below so she never looks frozen sitting on open water.
  const shipIdleSway = useRef(new Animated.Value(0)).current;
  const shipIdleLoopRef = useRef<Animated.CompositeAnimation | null>(null);
  const walkBounce = useRef(new Animated.Value(0)).current;
  const onStepsRef = useRef(false); // climbing a flight of steps: a little extra lift on each stride
  // Raw, ever-incrementing (wrapped at 60) walk-cycle tick — see the doc comment on the
  // walk/bounce-sync effect below for why this needs to be a ref rather than a plain local counter.
  const walkTickRef = useRef(0);
  const playerRef = useRef(player);
  const lastZoneIdRef = useRef<string | null>('tortuga_cove');
  // GTA-style minimap heading arrow: remembers the last real movement direction so the arrow
  // doesn't snap back to "north" the instant the player lets go of the drag.
  const lastFacingAngleRef = useRef(0);
  const lastEncounterCheckRef = useRef(0);
  const crewRef = useRef(crew);
  crewRef.current = crew;
  const heatRef = useRef(heat);
  heatRef.current = heat;
  const shipUpgradesRef = useRef(shipUpgrades);
  shipUpgradesRef.current = shipUpgrades;
  const blackPearlCapturedRef = useRef(blackPearlCaptured);
  blackPearlCapturedRef.current = blackPearlCaptured;
  const blackPearlBoardedRef = useRef(blackPearlBoarded);
  blackPearlBoardedRef.current = blackPearlBoarded;
  const shipHeadingRef = useRef(shipHeading);
  shipHeadingRef.current = shipHeading;
  const shipMotionRef = useRef({ angle: 0, speed: 0, bank: 0, tick: 0 });
  const [shipFrame, setShipFrame] = useState(0); // which of the 3D views is drawn
  // Docking: near a pier, quay or shore and slow enough, offer to tie up alongside (2026-11-24)
  const [tieUpSpot, setTieUpSpot] = useState<{ x: number; y: number } | null>(null);
  const tieUpRef = useRef<{ x: number; y: number } | null>(null);
  const tieTickRef = useRef(0);
  const callTickRef = useRef(0);
  const stuckRef = useRef({ x: 0, y: 0, ms: 0 });
  const callSpotRef = useRef<{ x: number; y: number } | null>(null);
  const showCallShipRef = useRef(false);
  const [showCallShip, setShowCallShip] = useState(false);
  // full sail: she shakes out her canvas once she's moving well, and shortens sail when slowing
  const [fullSail, setFullSail] = useState(false);
  const fullSailRef = useRef(false);
  const flapRef = useRef<((v?: number) => void) | null>(null);
  const lastFlapRef = useRef(0);
  const shipFrameRef = useRef(0);
  const shipBankAnim = useRef(new Animated.Value(0)).current;
  // a slow roll on the swell, added to the lean she takes in a turn
  const shipRollAnim = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(shipRollAnim, { toValue: 1.3, duration: 1700, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
        Animated.timing(shipRollAnim, { toValue: -1.3, duration: 1700, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
      ])
    );
    loop.start();
    return () => loop.stop();
  }, [shipRollAnim]);
  const stormy =
    rainAmount() > 0.05 || (typeof window !== 'undefined' && !!window.location && /[?&]rain=1/.test(window.location.search ?? ''));
  const rollScale = useRef(new Animated.Value(1)).current;
  useEffect(() => {
    Animated.timing(rollScale, { toValue: stormy ? 2.8 : 1, duration: 2500, useNativeDriver: true }).start();
  }, [stormy, rollScale]);
  const shipBankRotate = Animated.add(shipBankAnim, Animated.multiply(shipRollAnim, rollScale)).interpolate({ inputRange: [-12, 12], outputRange: ['-12deg', '12deg'] });
  // Foam left on the water behind her: world points that spread out and fade (drawn as pixel puffs).
  const wakeRef = useRef<{ x: number; y: number; born: number; a: number; v: number; r: number }[]>([]);
  const mooredShip = useMemo(
    () =>
      blackPearlBoarded
        ? null
        : {
            x: blackPearlPosition.x,
            y: blackPearlPosition.y,
            size: SHIP_SPRITE_SIZE / ZOOM,
            source: SHIP_3D_FRAMES[blackPearlFrame % SHIP_3D_FRAMES.length],
            shadow: SHIP_3D_SHADOWS[blackPearlFrame % SHIP_3D_SHADOWS.length],
          },
    [blackPearlBoarded, blackPearlPosition.x, blackPearlPosition.y, blackPearlFrame]
  );
  const blackPearlPositionRef = useRef(blackPearlPosition);
  blackPearlPositionRef.current = blackPearlPosition;
  const dragOriginRef = useRef<{ x: number; y: number } | null>(null);
  const dragResetTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  function clearDrag() {
    // Movement stops the instant this runs, regardless of the visual cleanup below — direction
    // is a ref, not state, so there's no render delay between "released" and "actually stopped."
    directionRef.current = null;
    setIsMoving(false);

    // The native gesture's onFinalize and the window-level safety-net listener below both fire
    // for the same physical release, so this runs twice per release by design. If a snap-back is
    // already scheduled, let it finish rather than letting the second call cut it short.
    if (dragResetTimeoutRef.current) return;

    // Snap the knob back to dead-center of the base immediately (matches a real joystick),
    // then let the whole control fade out a moment later instead of vanishing mid-snap.
    const origin = dragOriginRef.current;
    dragOriginRef.current = null;
    if (origin) {
      setDragKnob({ ...origin });
      dragResetTimeoutRef.current = setTimeout(() => {
        setDragOrigin(null);
        setDragKnob(null);
        dragResetTimeoutRef.current = null;
      }, 150);
    } else {
      setDragOrigin(null);
      setDragKnob(null);
    }
  }

  // Safety net: react-native-gesture-handler's web implementation can occasionally miss firing
  // onFinalize on a real touchscreen (a swallowed touchend/touchcancel), which would otherwise
  // leave the joystick and movement direction stuck. A window-level listener guarantees release
  // is never missed — clearDrag() is a no-op when nothing is being dragged, so this is always safe.
  const clearDragRef = useRef(clearDrag);
  clearDragRef.current = clearDrag;
  useEffect(() => {
    if (Platform.OS !== 'web' || typeof window === 'undefined') return;
    const handleRelease = () => clearDragRef.current();
    window.addEventListener('pointerup', handleRelease);
    window.addEventListener('pointercancel', handleRelease);
    window.addEventListener('touchend', handleRelease);
    window.addEventListener('touchcancel', handleRelease);
    return () => {
      window.removeEventListener('pointerup', handleRelease);
      window.removeEventListener('pointercancel', handleRelease);
      window.removeEventListener('touchend', handleRelease);
      window.removeEventListener('touchcancel', handleRelease);
    };
  }, []);

  useEffect(() => {
    return () => {
      if (dragResetTimeoutRef.current) clearTimeout(dragResetTimeoutRef.current);
    };
  }, []);

  // Losing focus can happen mid-drag (an ambush/wild encounter fires and navigates away while a
  // finger is still down), which the gesture's own onFinalize never sees since it's the screen
  // being hidden, not the touch being released, that ends the interaction. Force a full reset the
  // instant focus is lost so nothing — direction, joystick position, the pending snap-back timer —
  // survives to be read stale when the player comes back.
  useEffect(() => {
    if (isFocused) return;
    directionRef.current = null;
    setIsMoving(false);
    dragOriginRef.current = null;
    setDragOrigin(null);
    setDragKnob(null);
    if (dragResetTimeoutRef.current) {
      clearTimeout(dragResetTimeoutRef.current);
      dragResetTimeoutRef.current = null;
    }
  }, [isFocused]);

  // React Navigation keeps MapScreen mounted (just hidden) underneath Encounter/Building/PirateLord/
  // SideQuest/Rescue while they're on top, so without `.enabled(isFocused)` this gesture keeps
  // listening the whole time you're on one of those screens. A stray touch reaching it there would
  // leave `directionRef` holding a leftover direction that the movement loop — gated on focus, but
  // never itself reset by a focus change — would immediately act on the moment you came back,
  // reading as the character moving on its own or the joystick responding wrong right after leaving
  // a building/fight/menu.
  // Whole-island view zooms right out over the current island; otherwise the usual close camera.
  // At sea the camera pulls back (2026-11-24): the ship reads smaller against open water and her
  // motion looks calmer on screen. Eased in and out over about a second.
  const [seaZoom, setSeaZoom] = useState(ZOOM);
  const seaZoomTarget = blackPearlBoarded ? ZOOM * SEA_ZOOM_FACTOR : ZOOM;
  useEffect(() => {
    const id = setInterval(() => {
      setSeaZoom((z) => {
        const d = seaZoomTarget - z;
        if (Math.abs(d) < 0.01) { clearInterval(id); return seaZoomTarget; }
        return z + d * 0.08;
      });
    }, 33);
    return () => clearInterval(id);
  }, [seaZoomTarget]);
  const overviewZoom = viewport.width ? Math.min(viewport.width / 1250, viewport.height / 1130) : 1;
  const viewZoom = overview ? overviewZoom : seaZoom;
  const viewCenter = overview ? viewIsland?.position ?? cam : cam;
  const screenToIsland = (sx: number, sy: number) => {
    const o = ISLANDS.tortuga_cove.position;
    return {
      x: viewCenter.x + (sx - viewport.width / 2) / viewZoom - o.x,
      y: viewCenter.y + (sy - viewport.height / 2) / viewZoom - o.y,
    };
  };

  const panGesture = Gesture.Pan()
    .enabled(isFocused)
    .minDistance(0)
    .shouldCancelWhenOutside(false)
    .onBegin((e) => {
      if (editModeRef.current) {
        const p = screenToIsland(e.x, e.y);
        const item = hitTest(editsRef.current, p.x, p.y);
        editDragRef.current = item ? { item, start: dragStart(editsRef.current, item) } : null;
        setEditSelected(item ? item.key : null);
        return;
      }
      if (overviewRef.current) return;
      if (dragResetTimeoutRef.current) {
        clearTimeout(dragResetTimeoutRef.current);
        dragResetTimeoutRef.current = null;
      }
      // The player token is always fixed at the exact center of the screen, so anchor the
      // joystick there too — not at the touch point — so it visibly surrounds the character
      // regardless of where on screen the drag starts.
      const center = { x: viewport.width / 2, y: viewport.height / 2 };
      dragOriginRef.current = center;
      setDragOrigin(center);
      setDragKnob(center);
    })
    .onUpdate((e) => {
      if (editModeRef.current) {
        const d = editDragRef.current;
        if (d && Math.hypot(e.translationX, e.translationY) > 2) {
          setEdits(dragTo(editsRef.current, d.item, d.start, e.translationX / viewZoom, e.translationY / viewZoom));
        }
        return;
      }
      if (overviewRef.current) return;
      const dist = Math.hypot(e.translationX, e.translationY);
      if (dist > DEADZONE) {
        const clampedDist = Math.min(dist, MAX_DRAG);
        directionRef.current = {
          x: (e.translationX / dist) * (clampedDist / MAX_DRAG),
          y: (e.translationY / dist) * (clampedDist / MAX_DRAG),
        };
        setIsMoving(true);
        if (e.translationX !== 0) setFacingRight(e.translationX > 0);
        setFacingMode(Math.abs(e.translationY) > Math.abs(e.translationX) ? 'front' : 'side');
        // Now that real 8-directional walk art exists, Scally's facing buckets off the exact same
        // drag vector the same way the Black Pearl's shipHeading already does — no more separate
        // 4-way hysteresis system or its mid-turn pivot-flash workaround (see scallySprites.ts).
        const dir = headingFromVector(e.translationX, e.translationY);
        setFacingDir(dir);
        if (!blackPearlBoardedRef.current) setShipHeading(dir); // aboard, her heading follows her bow (movement tick)
        // Past MAX_DRAG the walk is at full speed; dragging well beyond it (RUN_DRAG_THRESHOLD) is the run.
        setDragIntensity(Math.min(dist, MAX_DRAG * 3) / MAX_DRAG);
      } else {
        // Real movement stops here exactly as before, at DEADZONE — no gameplay change. Only the
        // animation-facing isMoving flag gets the lower STOP_DEADZONE threshold (see its const doc
        // comment): between the two, isMoving is simply left alone rather than forced false.
        directionRef.current = null;
        setDragIntensity(0);
        if (dist < STOP_DEADZONE) setIsMoving(false);
      }
      const origin = dragOriginRef.current;
      if (origin) {
        const knobDist = Math.min(dist, MAX_DRAG);
        const angle = Math.atan2(e.translationY, e.translationX);
        setDragKnob({
          x: origin.x + Math.cos(angle) * knobDist,
          y: origin.y + Math.sin(angle) * knobDist,
        });
      }
    })
    .onFinalize(() => {
      if (editDragRef.current) {
        editDragRef.current = null;
        saveEdits(editsRef.current);
      }
      clearDrag();
    });

  function onLayoutContainer(event: LayoutChangeEvent) {
    const { width, height } = event.nativeEvent.layout;
    setViewport({ width, height });
  }

  function startEncounter(
    templateId: string,
    level: number,
    faction: EncounterFaction,
    template: CrewTemplate,
    atPoint?: { x: number; y: number } | null,
    forcedBackdrop?: BattleBackdrop
  ) {
    const wildMaxHp = maxHpFor(
      {
        instanceId: 'wild',
        templateId,
        nickname: template.name,
        level,
        xp: 0,
        currentHp: 0,
      },
      template
    );
    directionRef.current = null;
    const backdrop = forcedBackdrop ?? classifyBackdrop(atPoint === undefined ? playerRef.current : atPoint);
    const fire = () => {
      setWildEncounter({ templateId, level, currentHp: wildMaxHp, faction, backdrop });
      navigation.navigate('Encounter');
    };
    // A fight breaking out mid-sail reads as the ship being intercepted — flash the "Stop/Skid"
    // pose for a beat before cutting to the battle screen, instead of an instant cut. Gated on
    // being boarded rather than on which particular encounter this is (wild sea encounter,
    // merchant ship, the Odessa Kane duel), since all of them are "something stops the ship."
    if (blackPearlBoardedRef.current) {
      setShipStopSkid(true);
      setTimeout(() => {
        setShipStopSkid(false);
        setMerchantShipFlash(null);
        fire();
      }, STOP_SKID_ANIMATION_MS);
    } else {
      // On-foot equivalent of the ship's Stop/Skid flash above: a forced fight not at sea flashes
      // attack then sword-ready for a beat each before cutting to the battle screen, instead of an
      // instant cut. Also clears any showing emote outright — a duel starting is a harder interrupt
      // than ordinary movement, so it doesn't wait for the emote's own hold timer to finish.
      setScallyAttackFlash(null);
      flashEmote(attackFramesFor(facingDirRef.current), 0);
      setTimeout(() => {
        setEmoteOverlay(null);
        fire();
      }, ATTACK_FRAMES.length * ANIM_FRAME_MS + 150);
    }
  }

  function triggerEncounter(isLand: boolean, islandId: string | null, atPoint: { x: number; y: number }) {
    const island = islandId ? ISLAND_LIST.find((i) => i.id === islandId) : null;
    const table = isLand && island ? island.encounterTable : SEA_ENCOUNTER_TABLE;
    if (table.length === 0) return;

    const isAlive = crewRef.current.some((member) => member.currentHp > 0);
    if (!isAlive) return;

    const { templateId, level } = pickWildEncounter(table);
    startEncounter(templateId, level, 'wild', CREW_TEMPLATES[templateId], atPoint);
  }

  function triggerAmbush(faction: ThreatFaction, atPoint: { x: number; y: number }) {
    const table = faction === 'rival' ? rivalTableForHeat(heatRef.current) : navyTableForHeat(heatRef.current);
    if (!table) return;

    const isAlive = crewRef.current.some((member) => member.currentHp > 0);
    if (!isAlive) return;

    const { templateId, level } = pickWildEncounter(table);
    startEncounter(templateId, level, faction, THREAT_TEMPLATES[templateId], atPoint);
  }

  function triggerMerchant(atPoint: { x: number; y: number }) {
    const isAlive = crewRef.current.some((member) => member.currentHp > 0);
    if (!isAlive) return;

    const { templateId, level } = pickWildEncounter(MERCHANT_ENCOUNTER_TABLE);
    // Show her crossing our path — real boat art instead of the old invisible instant-cut. Only
    // fires the flash while boarded (matches startEncounter's own stop-skid gate below); on foot
    // there's no ship on screen for a merchant vessel to cross paths with.
    if (blackPearlBoardedRef.current) {
      setMerchantShipFlash({ templateId, heading: oppositeHeading(shipHeadingRef.current) });
    }
    startEncounter(templateId, level, 'merchant', MERCHANT_TEMPLATES[templateId], atPoint);
  }

  function nearbyLordPos(pos: { x: number; y: number }, island: { id: string; position: { x: number; y: number } }) {
    const lord = pirateLordForIsland(island.id);
    if (!lord) return null;
    const lp = pirateLordWorldPosition(lord, island.position);
    return Math.hypot(pos.x - lp.x, pos.y - lp.y) <= ENTER_RADIUS ? lp : null;
  }

  function nearbySideQuestPos(pos: { x: number; y: number }, island: { id: string; position: { x: number; y: number } }) {
    const quest = SIDE_QUESTS.find((q) => {
      if (q.islandId !== island.id || !q.offset) return false;
      const qp = sideQuestWorldPosition(q as SideQuest & { offset: { x: number; y: number } }, island.position);
      return Math.hypot(pos.x - qp.x, pos.y - qp.y) <= ENTER_RADIUS;
    });
    return quest && quest.offset
      ? sideQuestWorldPosition(quest as SideQuest & { offset: { x: number; y: number } }, island.position)
      : null;
  }

  function nearbyRescuePointPos(pos: { x: number; y: number }, island: { id: string; position: { x: number; y: number } }) {
    if (RESCUE_POINT.islandId !== island.id) return null;
    const rp = rescuePointWorldPosition(island.position);
    return Math.hypot(pos.x - rp.x, pos.y - rp.y) <= ENTER_RADIUS ? rp : null;
  }

  // Unlike every other "nearby" helper, the Black Pearl isn't tied to a specific island — she
  // parks wherever the player last made landfall, so this checks the player's position against
  // her live, mutable world position directly instead of resolving an island-relative offset.
  function nearbyBlackPearlPos(pos: { x: number; y: number }) {
    const bp = blackPearlPositionRef.current;
    return Math.hypot(pos.x - bp.x, pos.y - bp.y) <= ENTER_RADIUS ? bp : null;
  }

  function nearbyLandmark(pos: { x: number; y: number }, island: { id: string; position: { x: number; y: number } }) {
    return LANDMARKS.find((landmark) => {
      if (landmark.islandId !== island.id) return false;
      const lp = landmarkWorldPosition(landmark, island.position);
      return Math.hypot(pos.x - lp.x, pos.y - lp.y) <= ENTER_RADIUS;
    });
  }

  function nearbyStreetNpc(pos: { x: number; y: number }, island: { id: string; position: { x: number; y: number } }) {
    return STREET_NPCS.find((npc) => {
      if (npc.islandId !== island.id) return false;
      const sim = npcSimRef.current.get(npc.id);
      if (!sim) return false;
      const world = { x: island.position.x + sim.x, y: island.position.y + sim.y };
      return Math.hypot(pos.x - world.x, pos.y - world.y) <= ENTER_RADIUS;
    });
  }

  // Toasts that arrive close together are shown together (e.g. a bottle found as a district is discovered).
  const toastStackRef = useRef<{ at: number; msg: string }>({ at: 0, msg: '' });
  function showResourceToast(message: string, durationMs = 2200) {
    const nowMs = Date.now();
    const prev = toastStackRef.current;
    const combined = nowMs - prev.at < 1500 && prev.msg && prev.msg !== message ? `${message}\n${prev.msg}` : message;
    toastStackRef.current = { at: nowMs, msg: combined };
    if (combined !== message) durationMs = Math.max(durationMs, 4500);
    setResourceToast(combined);
    if (resourceToastTimeoutRef.current) clearTimeout(resourceToastTimeoutRef.current);
    resourceToastTimeoutRef.current = setTimeout(() => setResourceToast(null), durationMs);
  }

  function confirmEnterBuilding() {
    if (!nearbyBuildingPrompt) return;
    directionRef.current = null;
    nearbyBuildingPromptIdRef.current = null;
    setNearbyBuildingPrompt(null);
    setCurrentBuilding(nearbyBuildingPrompt.id);
    navigation.navigate('Building');
  }

  function callShipHere() {
    const spot = callSpotRef.current;
    if (!spot) return;
    const o = { x: spot.x - playerRef.current.x, y: spot.y - playerRef.current.y };
    // she comes in broadside to you, bow pointing along the shore
    const lie = ship3dIndex(Math.atan2(o.y, o.x) + Math.PI / 2);
    blackPearlPositionRef.current = spot;
    disembarkBlackPearl(spot, lie);
    showCallShipRef.current = false;
    setShowCallShip(false);
    // she comes in close and a boat rows you out to her
    showResourceToast('🚢 The Black Pearl comes about, and a boat rows you out', 2200);
    confirmBoardBlackPearl();
  }

  function confirmTieUp() {
    const spot = tieUpRef.current;
    if (!spot || !blackPearlBoardedRef.current) return;
    // she drops anchor where she lies, facing the way she is pointing; the captain steps ashore
    const m = shipMotionRef.current;
    m.speed = 0;
    directionRef.current = null;
    const anchor = { ...playerRef.current };
    blackPearlBoardedRef.current = false;
    blackPearlPositionRef.current = anchor;
    disembarkBlackPearl(anchor, shipFrameRef.current);
    playerRef.current = spot;
    setPlayer(spot);
    tieUpRef.current = null;
    setTieUpSpot(null);
    wakeRef.current = [];
  }

  function confirmBoardBlackPearl() {
    boardPromptShownRef.current = false;
    setShowBoardPrompt(false);
    directionRef.current = null;
    blackPearlBoardedRef.current = true;
    boardBlackPearl();
    // Step aboard: the captain moves onto the ship where she lies in the water, so she is drawn
    // and sails straight off the berth (otherwise he stood on the pier, the ship vanished, and the
    // pier rail kept him from ever reaching open water — 2026-11-24).
    const berth = { ...blackPearlPositionRef.current };
    // she casts off facing the way she lies at anchor
    const lie = useGameStore.getState().blackPearlFrame % SHIP_3D_STEPS;
    shipMotionRef.current = { angle: (lie * Math.PI * 2) / SHIP_3D_STEPS, speed: 0, bank: 0, tick: 0 };
    shipFrameRef.current = lie;
    setShipFrame(lie);
    wakeRef.current = [];
    playerRef.current = berth;
    setPlayer(berth);
    // Two-stage depart: the "DEPART DOCK" pose (furled sail, still shows the pier under her) for a
    // beat, then the "Accelerate" pose (full sail, open water, picking up speed) for a second beat,
    // before falling back to normal directional sailing art — reads as pulling off the pier and
    // getting under way, not one flat cut. Only played when she's actually at a real pier — the
    // depart sprite bakes in dock posts, which would float over open water on a beach reboarding
    // (see SHIP_FURL_RADIUS's doc comment); boarding from a plain coastline skips straight to
    // normal sailing instead.
    if (distanceToNearestPier(blackPearlPositionRef.current) <= SHIP_FURL_RADIUS) {
      setShipDeparting(true);
      setTimeout(() => {
        setShipDeparting(false);
        setShipAccelerating(true);
        setTimeout(() => setShipAccelerating(false), ACCELERATE_ANIMATION_MS);
      }, DEPART_ANIMATION_MS);
    }
  }

  useEffect(() => {
    return () => {
      if (resourceToastTimeoutRef.current) clearTimeout(resourceToastTimeoutRef.current);
    };
  }, []);

  // Same "moving, side-facing, above the heat threshold" test the run-cycle render uses further
  // down — recomputed here directly from `player` rather than shared, since this effect runs
  // earlier in the component than `currentIsland` is otherwise derived. Only used to dampen the
  // bounce below during a run swap — see RUN_HEAT_THRESHOLD's doc comment in scallySprites.ts for
  // why the swap needed this instead of the walk cycle's full -6px bounce. Still gated on due-east/
  // due-west only ('w'/'e', the old 'left'/'right') — RUN_SOURCES is a single side-view pose set
  // with no directional variants, so the other 6 headings (including the 4 new diagonals) keep
  // using the plain walk cycle instead of running sideways at an angle that doesn't match the pose.
  // Ambient sound: footsteps (planks on piers, cobbles elsewhere), the harbour's surf and gulls
  // swelling as Scally nears the water, and the open sea while sailing.
  const tortugaOrigin = ISLANDS.tortuga_cove.position;
  const relX = player.x - tortugaOrigin.x;
  const relY = player.y - tortugaOrigin.y;
  const inTortugaTown = relX > -170 && relX < 320 && relY > -470 && relY < 50;
  const harbourVolume = blackPearlBoarded
    ? 0.45
    : inTortugaTown
    ? 0.08 + 0.5 * Math.max(0, Math.min(1, (-200 - relY) / 140))
    : 0.12;
  // waves and gulls on every shore of Tortuga, not just the harbour
  let shoreD = 999;
  if (Math.abs(relX) < 640 && Math.abs(relY) < 600)
    for (let i = 0; i < LIFE_SHORE.length; i += 3) {
      const d = Math.abs(LIFE_SHORE[i][0] - relX) + Math.abs(LIFE_SHORE[i][1] - relY);
      if (d < shoreD) shoreD = d;
    }
  const shoreVolume = blackPearlBoarded ? 0 : 0.4 * Math.max(0, Math.min(1, 1 - (shoreD - 10) / 50));
  useAmbientLoop(SFX.harbour, Math.max(harbourVolume, shoreVolume));
  // Under sail: the sea against the hull (louder with speed), timbers creaking, canvas on hard turns
  const sailV = blackPearlBoarded ? Math.min(1, shipMotionRef.current.speed / SHIP_MAX_SPEED) : 0;
  useAmbientLoop(SFX.sea, blackPearlBoarded ? 0.22 + 0.33 * sailV : 0);
  useRandomCalls(SFX.creak[0], blackPearlBoarded, 3, 7, 0.22);
  useRandomCalls(SFX.creak[1], blackPearlBoarded, 5, 11, 0.18);
  useRandomCalls(SFX.creak[2], blackPearlBoarded, 8, 15, 0.16);
  const playFlap = useOneShot(SFX.flap);
  // The Black Pearl's stern lanterns light up after dark, sailing or at anchor (island-relative lamps)
  const shipLanternLamps = (() => {
    const o = ISLANDS.tortuga_cove.position;
    const at = blackPearlBoarded ? player : blackPearlPosition;
    const ang = blackPearlBoarded ? shipMotionRef.current.angle : (blackPearlFrame * Math.PI * 2) / SHIP_3D_STEPS;
    const sx = at.x - Math.cos(ang) * 16, sy = at.y - 2 - Math.sin(ang) * 16 * 0.5;
    const lamps: [number, number][] = [...BP_LAMPS];
    lamps.push([sx - o.x, sy - o.y]); // lit whoever holds her
    return lamps;
  })();
  flapRef.current = playFlap;
  useRandomCalls(SFX.gull, Math.max(harbourVolume, shoreVolume) > 0.25, 6, 14, 0.35);
  // Footsteps follow the blueprint's ground-surface layer: planks, cobbles, or soft ground.
  const surface = inTortugaTown || relX < 640 ? surfaceAt(player) : 'none';
  const footing = footingAt({ x: relX, y: relY });
  const stepKind = footing.bridge === 'wood' || distanceToNearestPier(player) < 4 || surface === 'plank' ? 'wood' : footing.bridge === 'stone' || footing.steps || surface === 'cobble' ? 'cobble' : 'soft';
  useFootsteps(isMoving && !blackPearlBoarded, stepKind, footing.steps ? 240 : 290, 0.45);
  onStepsRef.current = footing.steps;

  if (isMoving && sittingDir) setTimeout(() => setSittingDir(null), 0);
  const isRunning =
    isMoving &&
    !!islandAtPoint(player) &&
    (heat > RUN_HEAT_THRESHOLD * 100 || dragIntensity > RUN_DRAG_THRESHOLD); // big drag = run
  isRunningRef.current = isRunning;

  // Cycles Captain Scally's sprite through its 12-frame walk cycle while moving, AND bobs him
  // vertically, off the exact same 110ms tick — merged into one effect/interval 2026-08-23 after
  // the user reported the walk reading as "skipping" once the ghosting bug (see the fix note on
  // MapScreen's player-sprite render) was gone and the underlying motion became visible for the
  // first time. Root cause: the bounce used to run as its OWN free-running Animated.loop (a fixed
  // 160ms-up/160ms-down, 320ms cycle) completely independent of the leg-frame interval (110ms ×
  // 12 frames = 1,320ms per stride loop). Those two periods are close but not locked — four bounce
  // cycles fit *almost* exactly into one stride loop — so the two drifted in and out of phase
  // continuously: sometimes the body dipped right as a foot planted (reads as a normal step),
  // sometimes the dip landed mid-swing while no foot was down (reads as a hop/skip). That slow
  // "beat" between two near-but-not-quite-matched clocks, not a fixed timing error, is why it read
  // as inconsistent skipping rather than a clean repeating gait.
  //
  // Fixed by deriving the bounce directly from the same frame counter that drives the legs — two
  // full up/down cycles per WALK_FRAME_COUNT-frame stride loop (a generic "each leg contacts once
  // per loop" assumption; not tailored per-direction/per-actual-contact-frame, which would need
  // the kind of frame-by-frame pose analysis the walk-cycle art fixes used — a possible future
  // refinement, not needed to fix the drift itself). Animating toward that per-tick target with a
  // duration matched to the tick interval means the two are locked by construction and can never
  // drift apart again, however long the loop runs.
  //
  // 110ms/frame is ~9fps — the user's own explicit call for Scally's size and stride ("a slightly
  // slower, deliberate pirate strut... reads better than a rapid little leg blur") rather than the
  // 10-12fps first suggested; unchanged here, only how the bounce ties to it changed.
  //
  // `walkSpriteFrame` is now a raw, ever-incrementing counter (wrapped at 60 = the lowest common
  // multiple of WALK_FRAME_COUNT (12) and RUN_FRAME_COUNT (5) purely to keep the number small —
  // wrapping there doesn't change either `% 12` or `% 5` result) rather than pre-wrapped to 0-11.
  // That fixes a second, smaller bug along the way: the run cycle reused this same counter but
  // wrapped it `% 12` *before* the player-sprite render re-wrapped it `% 5` for RUN_SOURCES — since
  // 12 isn't a multiple of 5, that double-wrap produced a visible stutter at the loop seam (frames
  // 0,1,0,1 back-to-back right as the outer 12-counter rolled over) instead of a clean advancing
  // 0,1,2,3,4,0,1,2,3,4,... Deriving both the walk and run indices from one un-pre-wrapped counter
  // (each still takes its own `% frames.length` at the render site — see the player-sprite render)
  // removes that seam entirely.
  useEffect(() => {
    if (!isMoving) {
      walkTickRef.current = 0;
      setWalkSpriteFrame(0);
      Animated.timing(walkBounce, { toValue: 0, duration: 120, useNativeDriver: true }).start();
      return;
    }
    // v2 (2026-11-16): the frames carry their own body bob, and the stride is tied to how far
    // Scally actually travels — one frame per STRIDE_UNITS_PER_FRAME world units — so his feet keep
    // pace with the ground at any drag speed, and stop (no moonwalking) when he's blocked by a wall.
    walkBounce.setValue(0);
    const perFrame = isRunning ? RUN_UNITS_PER_FRAME : WALK_UNITS_PER_FRAME;
    let last = { ...playerRef.current };
    let acc = 0;
    let lastStep = 0;
    const id = setInterval(() => {
      const p = playerRef.current;
      acc += Math.hypot(p.x - last.x, p.y - last.y);
      last = { ...p };
      const now = Date.now();
      if (acc < perFrame || now - lastStep < MIN_STRIDE_FRAME_MS) return;
      acc = Math.min(acc - perFrame, perFrame); // don't bank a backlog of steps
      lastStep = now;
      walkTickRef.current = (walkTickRef.current + 1) % 120;
      setWalkSpriteFrame(walkTickRef.current);
      if (onStepsRef.current) walkBounce.setValue(walkTickRef.current % 2 ? -3 : 0);
      else walkBounce.setValue(0);
    }, 33);
    return () => clearInterval(id);
  }, [isMoving, isRunning, walkBounce]);

  // Idle breathing loop — a slow standing/shifting-weight cycle (7 frames for south, 3 for the
  // other cardinals, a static 1-frame hold for diagonals — see IDLE_SOURCES), independent of the
  // walk cycle's own (much faster) interval above. Only runs while genuinely stationary; resets to
  // frame 0 the moment movement resumes, so a real start always begins from the same standing pose
  // rather than mid-breath. Safe now that isMoving itself is debounced (STOP_DEADZONE, above) — see
  // IDLE_SOURCES' doc comment in scallySprites.ts for the history here. `IDLE_FRAME_COUNT` is just
  // this counter's wrap bound (an LCM covering every direction's real frame count, not a frame
  // count itself) — see its doc comment in scallySprites.ts for a real bug this caught 2026-08-23.
  useEffect(() => {
    if (isMoving) {
      setIdleSpriteFrame(0);
      return;
    }
    const id = setInterval(() => {
      setIdleSpriteFrame((f) => (f + 1) % IDLE_FRAME_COUNT);
    }, 450);
    return () => clearInterval(id);
  }, [isMoving]);

  /** Plays a one-shot animation once through (a single image just holds for holdMs). */
  function flashEmote(frames: any[], holdMs: number) {
    if (emoteTimeoutRef.current) clearTimeout(emoteTimeoutRef.current);
    setEmoteOverlay({ frames });
    setEmoteFrame(0);
    emoteTimeoutRef.current = setTimeout(() => setEmoteOverlay(null), Math.max(holdMs, frames.length * ANIM_FRAME_MS + 250));
  }

  useEffect(() => {
    if (!emoteOverlay || emoteOverlay.frames.length < 2) return;
    const id = setInterval(() => setEmoteFrame((f) => Math.min(f + 1, emoteOverlay.frames.length - 1)), ANIM_FRAME_MS);
    return () => clearInterval(id);
  }, [emoteOverlay]);

  useEffect(() => {
    // The climb is drawn as 2D v2 art of Scally + Cheeky together; paused while Scally is the 3D v3
    // sprite so he doesn't switch style mid-idle. Bring back once there is a 3D climb.
    if (!SHOW_2D_SHOULDER_CLIMB || isMoving || !cheekyFollowing || emoteOverlay) {
      setShoulder(null);
      return;
    }
    const start = setTimeout(() => {
      setFacingDir('s');
      setClimbFrame(0);
      setShoulder('climbing');
    }, SHOULDER_CLIMB_DELAY_MS);
    return () => clearTimeout(start);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isMoving, cheekyFollowing, emoteOverlay]);
  useEffect(() => {
    if (shoulder !== 'climbing') return;
    const id = setInterval(() => {
      setClimbFrame((f) => {
        if (f + 1 >= SCALLY_CHEEKY_CLIMB.length - 1) {
          setShoulder('riding');
          return SCALLY_CHEEKY_CLIMB.length - 1;
        }
        return f + 1;
      });
    }, 130);
    return () => clearInterval(id);
  }, [shoulder]);

  function flashCaptainFace(source: any, holdMs: number) {
    if (captainFaceOverrideTimeoutRef.current) clearTimeout(captainFaceOverrideTimeoutRef.current);
    setCaptainFaceOverride(source);
    captainFaceOverrideTimeoutRef.current = setTimeout(() => setCaptainFaceOverride(null), holdMs);
  }

  // Wave greeting: fires the instant a building's enter-prompt appears (the same `nearbyBuildingPrompt`
  // transition the prompt UI itself renders off of), gated on `!isMoving` since walking past a
  // building shouldn't interrupt the stride to wave at it.
  useEffect(() => {
    if (nearbyBuildingPrompt && !isMoving) {
      // 3D wave for the way he's facing, played through twice (flashEmote plays once and holds the last frame)
      flashEmote([...waveFramesFor(facingDir), ...waveFramesFor(facingDir)], WAVE_ANIMATION_MS);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- fires once per prompt appearing, not
    // once per render while it's showing.
  }, [nearbyBuildingPrompt]);

  // Victory flourish + a happy/laugh face flash, the instant defeatedLordIds/completedQuestIds grows
  // (a Pirate Lord fell or a side quest completed, possibly from another screen). Lord defeats get
  // the bigger LAUGH face; ordinary quest completions get HAPPY. Body emote only shows if currently
  // stationary — same guard as the wave above — but the face badge flash isn't tied to movement at
  // all (it's a header UI overlay, not part of the on-map sprite), so it always fires.
  useEffect(() => {
    const grew =
      defeatedLordIds.length > prevDefeatedLordCountRef.current ||
      completedQuestIds.length > prevCompletedQuestCountRef.current;
    const lordGrew = defeatedLordIds.length > prevDefeatedLordCountRef.current;
    prevDefeatedLordCountRef.current = defeatedLordIds.length;
    prevCompletedQuestCountRef.current = completedQuestIds.length;
    if (!grew) return;
    if (!isMoving) flashEmote(CELEBRATE_FRAMES, VICTORY_ANIMATION_MS);
    flashCaptainFace(lordGrew ? FACE_LAUGH : FACE_HAPPY, VICTORY_ANIMATION_MS);
  }, [defeatedLordIds.length, completedQuestIds.length, isMoving]);

  // Idle flourish: after standing still for IDLE_FLOURISH_DELAY_MS, play a random one of the
  // animated flourishes for IDLE_FLOURISH_HOLD_MS before returning to the ordinary breathing loop —
  // the "idle animation after inactivity" trick. Cancels cleanly the moment movement resumes.
  useEffect(() => {
    if (isMoving) {
      if (idleFlourishTimerRef.current) {
        clearTimeout(idleFlourishTimerRef.current);
        idleFlourishTimerRef.current = null;
      }
      return;
    }
    // Old-style flourish art doesn't match the v2 sprites (2026-11-16) — off until redone in v2.
    if (!SHOW_OLD_IDLE_FLOURISHES) return;
    idleFlourishTimerRef.current = setTimeout(() => {
      const pick = IDLE_FLOURISHES[Math.floor(Math.random() * IDLE_FLOURISHES.length)];
      setIdleFlourish(pick);
      setIdleFlourishFrame(0);
      idleFlourishHoldTimeoutRef.current = setTimeout(() => setIdleFlourish(null), IDLE_FLOURISH_HOLD_MS);
    }, IDLE_FLOURISH_DELAY_MS);
    return () => {
      if (idleFlourishTimerRef.current) clearTimeout(idleFlourishTimerRef.current);
    };
  }, [isMoving]);

  // Cycles the showing flourish's own frames while it's up; stops (and the render falls back to the
  // ordinary breathing loop) the instant idleFlourish clears, whether that's the hold timeout above
  // or movement resuming below.
  useEffect(() => {
    if (!idleFlourish) return;
    idleFlourishFrameIntervalRef.current = setInterval(() => {
      setIdleFlourishFrame((f) => (f + 1) % idleFlourish.frames.length);
    }, IDLE_FLOURISH_FRAME_MS);
    return () => {
      if (idleFlourishFrameIntervalRef.current) clearInterval(idleFlourishFrameIntervalRef.current);
    };
  }, [idleFlourish]);

  // Drop any showing emote/flourish immediately if movement resumes — the actual bug item 79's
  // first attempt hit (an emote freezing the stride) would have to slip past both this and each
  // trigger's own `!isMoving` gate above to recur.
  useEffect(() => {
    if (!isMoving) return;
    if (emoteOverlay) setEmoteOverlay(null);
    if (idleFlourish) {
      setIdleFlourish(null);
      if (idleFlourishHoldTimeoutRef.current) {
        clearTimeout(idleFlourishHoldTimeoutRef.current);
        idleFlourishHoldTimeoutRef.current = null;
      }
    }
  }, [isMoving, emoteOverlay, idleFlourish]);

  // Captain's idle wink: while heat is completely clear (no badge would otherwise show), Scally
  // occasionally winks for a beat — the same idle-personality mechanism already shipped for Cheeky
  // the monkey (see MONKEY_WINK_INTERVAL_MS above), just applied to the header portrait instead of
  // the docked ship.
  useEffect(() => {
    if (heat > 25) return;
    const id = setInterval(() => {
      flashCaptainFace(FACE_WINK, MONKEY_WINK_HOLD_MS);
    }, MONKEY_WINK_INTERVAL_MS);
    return () => clearInterval(id);
  }, [heat]);

  // Cycles the Black Pearl's 3-frame "APPROACH DOCK" loop while she's lined up on a pier.
  useEffect(() => {
    if (!shipApproaching) {
      setShipApproachFrame(0);
      return;
    }
    const id = setInterval(() => {
      setShipApproachFrame((f) => (f + 1) % SHIP_APPROACH_FRAMES.length);
    }, 220);
    return () => clearInterval(id);
  }, [shipApproaching]);

  // Same idea, for the ship: whenever shipHeading changes, bank left or right for a beat before
  // settling into the new heading's normal sailing sprite.
  useEffect(() => {
    const prev = prevShipHeadingRef.current;
    prevShipHeadingRef.current = shipHeading;
    if (prev === shipHeading) return;
    const direction = turnDirectionFor(prev, shipHeading);
    if (!direction) return;
    setShipTurnBank(direction);
    const id = setTimeout(() => setShipTurnBank(null), SHIP_TURN_ANIMATION_MS);
    return () => clearTimeout(id);
  }, [shipHeading]);

  // Street NPCs wander the real street network near their home spot: walk toward a random point
  // on their current/connected street segments, collide with houses same as the player, and pick
  // a new random target on arrival — independent of the main movement tick loop.
  useEffect(() => {
    if (!isFocused) return;
    const wanderInterval = setInterval(() => {
      const dt = 0.25;
      for (const npc of STREET_NPCS) {
        let sim = npcSimRef.current.get(npc.id);
        if (!sim) {
          sim = initNpcSim(npc);
          npcSimRef.current.set(npc.id, sim);
        }
        if (sim.candidateSegments.length === 0) continue; // no streets on this island — stays put

        const dx = sim.targetX - sim.x;
        const dy = sim.targetY - sim.y;
        const dist = Math.hypot(dx, dy);
        if (dist < NPC_ARRIVE_RADIUS) {
          const next = pickPatrolTarget(sim.anchorPoint, sim.candidateSegments);
          sim.targetX = next.x;
          sim.targetY = next.y;
          continue;
        }

        const step = npc.speed * NPC_WANDER_SPEED_SCALE * dt;
        const raw = { x: sim.x + (dx / dist) * step, y: sim.y + (dy / dist) * step };
        // sim.x/y are island-relative (same space as street segments), so the obstacles compared
        // against them need to be too — using world positions here compared distances on the
        // order of the island's own world coordinates (thousands of units), silently defeating
        // the "blocked" check every time (never true), so NPCs never actually avoided anything.
        const houseObstacles = housesForIsland(npc.islandId).map((house) => house.offset);
        const buildingObstacles = buildingsForIsland(npc.islandId).map((building) => building.offset);
        let resolved = slideAroundObstacles(
          { x: sim.x, y: sim.y },
          raw,
          houseObstacles,
          HOUSE_COLLISION_RADIUS + NPC_COLLISION_RADIUS
        );
        resolved = slideAroundObstacles(
          { x: sim.x, y: sim.y },
          resolved,
          buildingObstacles,
          BUILDING_COLLISION_RADIUS + NPC_COLLISION_RADIUS
        );
        sim.x = resolved.x;
        sim.y = resolved.y;
      }
      setWanderTick((t) => t + 1);
    }, 250);
    return () => clearInterval(wanderInterval);
  }, [isFocused]);

  useEffect(() => {
    if (!isFocused) return;

    // Returning from the PirateLord/SideQuest/Rescue screen can leave the player still standing
    // inside that trigger's radius, which would instantly re-enter it on the next tick. Nudge them
    // just outside it first. Buildings are excluded here — they no longer auto-enter on proximity
    // (a dismissible prompt now, see nearbyBuildingPrompt), so there's nothing to instantly re-enter.
    const pos = playerRef.current;
    const island = islandAtPoint(pos);
    if (island) {
      const nearbyPos =
        nearbyLordPos(pos, island) ??
        nearbySideQuestPos(pos, island) ??
        nearbyRescuePointPos(pos, island) ??
        // Only pre-capture: the guarding captain's forced duel would otherwise instantly re-fire
        // the moment the player returns from losing it. The post-capture board prompt is a
        // dismissible UI card, not a forced navigation, so it's harmless to leave un-nudged.
        (!blackPearlCapturedRef.current ? nearbyBlackPearlPos(pos) : null);
      if (nearbyPos) {
        const bp = nearbyPos;
        let dx = pos.x - bp.x;
        let dy = pos.y - bp.y;
        let dist = Math.hypot(dx, dy);
        if (dist < 1) {
          dx = 0;
          dy = 1;
          dist = 1;
        }
        const pushDist = ENTER_RADIUS + 15;
        const houseObstacles = SHOW_HOUSES
          ? housesForIsland(island.id).map((house) => houseWorldPosition(house, island.position))
          : [];
        const clearSpot = findClearExitSpot(
          bp,
          dx,
          dy,
          dist,
          pushDist,
          houseObstacles,
          HOUSE_COLLISION_RADIUS + PLAYER_COLLISION_RADIUS
        );
        const pushed = {
          x: clamp(clearSpot.x, 0, WORLD_WIDTH),
          y: clamp(clearSpot.y, 0, WORLD_HEIGHT),
        };
        playerRef.current = pushed;
        setPlayer(pushed);
      }
    }

    const easeCamera = () => {
      const c = camRef.current;
      const p = playerRef.current;
      const gap = Math.hypot(p.x - c.x, p.y - c.y);
      if (gap < 0.02) return;
      // Snap on teleports (doors, landfall, dev jumps) instead of sliding across the map.
      const next = gap > 40 ? p : { x: c.x + (p.x - c.x) * CAMERA_EASE, y: c.y + (p.y - c.y) * CAMERA_EASE };
      camRef.current = next;
      setCam(next);
    };
    const interval = setInterval(() => {
      let direction = directionRef.current;
      if (blackPearlBoardedRef.current && !islandAtPoint(playerRef.current)) {
        // Under sail: steer the bow toward the drag, carry momentum, move along the bow.
        const m = shipMotionRef.current;
        const dt = TICK_MS / 1000;
        const shallowNow = isShallow(playerRef.current);
        const want = direction ? Math.min(1, Math.hypot(direction.x, direction.y)) : 0;
        const top = SHIP_MAX_SPEED * want * (shallowNow ? SHALLOWS_SPEED_FACTOR : 1);
        m.speed += clamp(top - m.speed, -SHIP_DECEL * dt, SHIP_ACCEL * dt);
        const prevAngle = m.angle;
        if (direction && want > 0) {
          let diff = Math.atan2(direction.y, direction.x) - m.angle;
          diff = Math.atan2(Math.sin(diff), Math.cos(diff));
          const rate = SHIP_TURN_RATE * (0.55 + 0.45 * Math.min(1, m.speed / SHIP_MAX_SPEED));
          m.angle += clamp(diff, -rate * dt, rate * dt);
        }
        const turned = Math.atan2(Math.sin(m.angle - prevAngle), Math.cos(m.angle - prevAngle)) / dt;
        if (Math.abs(turned) > 1.4 && m.speed > 15 && Date.now() - lastFlapRef.current > 2500) {
          lastFlapRef.current = Date.now();
          flapRef.current?.(0.35);
        }
        const bankTarget = clamp(turned * 6 * Math.min(1, m.speed / 25), -SHIP_BANK_MAX, SHIP_BANK_MAX);
        m.bank += (bankTarget - m.bank) * 0.08;
        shipBankAnim.setValue(m.bank);
        // Change the drawn view only once her bow is well into the next 45° sector, so a heading
        // sitting near a boundary never flickers between two views.
        const curV = SHIP_HEADING_VECTOR[shipHeadingRef.current];
        const off = Math.abs(Math.atan2(Math.sin(m.angle - Math.atan2(curV.y, curV.x)), Math.cos(m.angle - Math.atan2(curV.y, curV.x))));
        const h = off > (Math.PI / 8) * 1.3 ? headingFromVector(Math.cos(m.angle), Math.sin(m.angle)) : shipHeadingRef.current;
        if (h !== shipHeadingRef.current) {
          shipHeadingRef.current = h;
          setShipHeading(h);
        }
        // 3D view: step to the next of the 16 only once the bow is well past the halfway point
        const stepA = (Math.PI * 2) / SHIP_3D_STEPS;
        const curA = shipFrameRef.current * stepA;
        const offA = Math.abs(Math.atan2(Math.sin(m.angle - curA), Math.cos(m.angle - curA)));
        if (offA > stepA * 0.58) {
          const fi = ship3dIndex(m.angle);
          shipFrameRef.current = fi;
          setShipFrame(fi);
        }
        const wantFull = fullSailRef.current ? m.speed > SHIP_MAX_SPEED * 0.45 : m.speed > SHIP_MAX_SPEED * 0.65;
        if (wantFull !== fullSailRef.current) {
          fullSailRef.current = wantFull;
          setFullSail(wantFull);
          if (wantFull) flapRef.current?.(0.4);
        }
        // docking: look for walkable ground (pier, quay or beach) just off her sides and bow
        tieTickRef.current = (tieTickRef.current + 1) % 5;
        if (tieTickRef.current === 0) {
          let spot: { x: number; y: number } | null = null;
          if (m.speed < 22) {
            let best = 1e9;
            for (let i = 0; i < 16 && !spot; i++) {
              for (const r of [12, 18, 24]) {
                const a = (i / 16) * Math.PI * 2;
                const cand = { x: playerRef.current.x + Math.cos(a) * r, y: playerRef.current.y + 4 + Math.sin(a) * r };
                if (islandAtPoint(cand) && r < best) {
                  best = r;
                  spot = cand;
                  break;
                }
              }
            }
          }
          const had = tieUpRef.current;
          if (!!had !== !!spot) setTieUpSpot(spot);
          tieUpRef.current = spot;
        }
        // foam: a puff at the stern every few ticks while she has way on
        const now = Date.now();
        wakeRef.current = wakeRef.current.filter((w) => now - w.born < WAKE_LIFE_MS);
        m.tick = 0;
        if (m.speed > 5 && m.tick === 0) {
          const c = Math.cos(m.angle), sn = Math.sin(m.angle);
          wakeRef.current.push({
            x: playerRef.current.x - c * 18 + (Math.random() - 0.5) * 1.2,
            y: playerRef.current.y + 4 - sn * 18 * 0.5 + (Math.random() - 0.5) * 1.2,
            born: now,
            a: m.angle,
            v: m.speed / SHIP_MAX_SPEED,
            r: Math.random(),
          });
        }
        if (m.speed < 0.4 && !direction) {
          m.speed = 0;
          easeCamera();
          return;
        }
        // the breakwater is solid stone: she stops against it (and can turn away or back off)
        const nxp = playerRef.current.x + Math.cos(m.angle) * m.speed * dt;
        const nyp = playerRef.current.y + Math.sin(m.angle) * m.speed * dt;
        if (shipOnMole(nxp, nyp, m.angle) && !shipOnMole(playerRef.current.x, playerRef.current.y, m.angle)) {
          // try sliding along the stone on one axis before giving up
          const px0 = playerRef.current.x, py0 = playerRef.current.y;
          const sx = { x: nxp, y: py0 }, sy = { x: px0, y: nyp };
          const slide = !shipOnMole(sx.x, sx.y, m.angle) ? sx : !shipOnMole(sy.x, sy.y, m.angle) ? sy : null;
          // or back her off if you drag away from the bow
          const back =
            direction && Math.cos(m.angle) * direction.x + Math.sin(m.angle) * direction.y < -0.2
              ? { x: px0 - Math.cos(m.angle) * 8 * dt, y: py0 - Math.sin(m.angle) * 8 * dt }
              : null;
          const to = slide ?? (back && !shipOnMole(back.x, back.y, m.angle) ? back : null);
          m.speed = slide ? m.speed * 0.6 : 0;
          if (to && !islandAtPoint(to)) {
            playerRef.current = to;
            setPlayer(to);
          }
          easeCamera();
          return;
        }
        // stuck watch: if she's been asked to sail for two seconds and hasn't got anywhere
        // (wedged in a corner), ease her out toward the most open water nearby
        {
          const st = stuckRef.current;
          const moved = Math.hypot(playerRef.current.x - st.x, playerRef.current.y - st.y);
          if (!direction || moved > 3) {
            st.x = playerRef.current.x; st.y = playerRef.current.y; st.ms = 0;
          } else {
            st.ms += TICK_MS;
            if (st.ms > 2000) {
              let best: { x: number; y: number } | null = null, bestOpen = -1;
              for (let i = 0; i < 12; i++) {
                const a = (i / 12) * Math.PI * 2;
                const c = { x: playerRef.current.x + Math.cos(a) * 6, y: playerRef.current.y + Math.sin(a) * 6 };
                if (islandAtPoint(c) || shipOnMole(c.x, c.y, m.angle)) continue;
                let open = 0;
                for (const r of [12, 20, 28]) if (!islandAtPoint({ x: c.x + Math.cos(a) * r, y: c.y + Math.sin(a) * r })) open++;
                if (open > bestOpen) { bestOpen = open; best = c; }
              }
              if (best) {
                const step = { x: playerRef.current.x + (best.x - playerRef.current.x) * 0.15, y: playerRef.current.y + (best.y - playerRef.current.y) * 0.15 };
                playerRef.current = step;
                setPlayer(step);
              }
            }
          }
        }
        const k = m.speed / (SEA_SPEED * (shallowNow ? SHALLOWS_SPEED_FACTOR : 1));
        direction = { x: Math.cos(m.angle) * k, y: Math.sin(m.angle) * k };
      }
      if (!direction) {
        easeCamera();
        return;
      }

      const currentIsland = islandAtPoint(playerRef.current);
      const speed = currentIsland
        ? (isRunningRef.current ? RUN_SPEED_FACTOR : 1) *
          (isOnPath(playerRef.current, currentIsland)
            ? ON_PATH_SPEED
            : OFF_PATH_SPEED * (currentIsland.id === 'tortuga_cove' ? hazardSpeedFactor(playerRef.current) : 1))
        : SEA_SPEED * (isShallow(playerRef.current) ? SHALLOWS_SPEED_FACTOR : 1);
      const dt = TICK_MS / 1000;
      if (!currentIsland && blackPearlBoardedRef.current) {
        const shallow = isShallow(playerRef.current);
        if (shallow && !inShallowsRef.current) showResourceToast('🌊 Shallows — easing off the sails');
        inShallowsRef.current = shallow;
      }

      const rawX = clamp(playerRef.current.x + direction.x * speed * dt, 0, WORLD_WIDTH);
      const rawY = clamp(playerRef.current.y + direction.y * speed * dt, 0, WORLD_HEIGHT);

      // The open sea is impassable on foot — the Black Pearl is the only way off land. Same
      // three-stage retry as the house collision below (full move, then each axis alone, then
      // stay put), just checked against "is this point open water" instead of a list of obstacle
      // circles, so the player slides along the coastline instead of hard-stopping at the shore.
      const seaBlocked = (pos: { x: number; y: number }) =>
        !blackPearlBoardedRef.current && !islandAtPoint(pos);
      let seaSafePosition = { x: rawX, y: rawY };
      if (seaBlocked(seaSafePosition)) {
        const xOnly = { x: rawX, y: playerRef.current.y };
        const yOnly = { x: playerRef.current.x, y: rawY };
        if (!seaBlocked(xOnly)) seaSafePosition = xOnly;
        else if (!seaBlocked(yOnly)) seaSafePosition = yOnly;
        else seaSafePosition = playerRef.current;
      }

      // Houses and buildings are solid — walking into one blocks that axis but still lets the
      // player slide along it on the other axis, rather than hard-stopping dead at the first
      // touch. Two sequential passes (each with its own radius) since slideAroundObstacles takes
      // one uniform keep-out radius per call and houses/buildings need different ones.
      const houseObstacles = SHOW_HOUSES && currentIsland
        ? housesForIsland(currentIsland.id).map((house) => houseWorldPosition(house, currentIsland.position))
        : [];
      const buildingObstacles = SHOW_BUILDINGS && currentIsland
        ? buildingsForIsland(currentIsland.id).map((building) =>
            buildingWorldPosition(building, currentIsland.position)
          )
        : [];
      let nextPosition = slideAroundObstacles(
        playerRef.current,
        seaSafePosition,
        houseObstacles,
        HOUSE_COLLISION_RADIUS + PLAYER_COLLISION_RADIUS
      );
      nextPosition = slideAroundObstacles(
        playerRef.current,
        nextPosition,
        buildingObstacles,
        BUILDING_COLLISION_RADIUS + PLAYER_COLLISION_RADIUS
      );
      if (SHOW_TORTUGA_V2 && currentIsland?.id === 'tortuga_cove') {
        const locked = lockedShortcutRects(ISLANDS.tortuga_cove.position, useGameStore.getState().unlockedShortcuts ?? []);
        nextPosition = slideAroundRects(
          playerRef.current,
          nextPosition,
          (planModeRef.current ? BLUEPRINT_SOLID_RECTS : ART_SOLID_RECTS).concat(locked),
          1.5
        );
      } else if (planModeRef.current && currentIsland && PLAN_SOLIDS[currentIsland.id]) {
        nextPosition = slideAroundRects(playerRef.current, nextPosition, PLAN_SOLIDS[currentIsland.id], 1.5);
      }

      const nextIsland = islandAtPoint(nextPosition);

      // Cliffs (from the blueprint's height layer): the Black Pearl can't put in under them.
      if (nextIsland && !currentIsland && blackPearlBoardedRef.current && atCliff(nextPosition) && distanceToNearestPier(nextPosition) > 12) {
        if (!cliffToastRef.current) {
          cliffToastRef.current = true;
          showResourceToast('🪨 Cliffs here — find a beach or a jetty to land');
          setTimeout(() => (cliffToastRef.current = false), 2500);
        }
        return;
      }

      if (nextIsland?.id === 'ile_sainte_marie' && !shipUpgradesRef.current.includes('reinforced_hull')) {
        showResourceToast('⛔ Too rough without a Reinforced Hull!');
        return;
      }

      playerRef.current = nextPosition;
      setPlayer(nextPosition);
      easeCamera();
      {
        const o = ISLANDS.tortuga_cove.position;
        const e = nextIsland?.id === 'tortuga_cove'
          ? BP_ERRANDS.find(
              (er) => !completedErrandsRef.current.includes(er.id) && Math.hypot(nextPosition.x - o.x - er.x, nextPosition.y - o.y - er.y) <= 16
            )
          : undefined;
        const id = e ? e.id : null;
        if (id !== nearbyErrandRef.current) {
          nearbyErrandRef.current = id;
          setNearbyErrandId(id);
        }
      }
      if (nextIsland?.id === 'tortuga_cove') {
        const o = ISLANDS.tortuga_cove.position;
        const rx = nextPosition.x - o.x;
        const ry = nextPosition.y - o.y;
        // Signposts point at districts you haven't found yet: arrow, name and rough distance.
        const sp = BP_SIGNPOSTS.findIndex(([x, y]) => Math.hypot(rx - x, ry - y) <= 10);
        if (sp >= 0 && sp !== lastSignpostRef.current) {
          const [sx, sy] = BP_SIGNPOSTS[sp];
          const arrows = ['➡️', '↘️', '⬇️', '↙️', '⬅️', '↖️', '⬆️', '↗️'];
          const unseen = BP_DISTRICT_CENTRES.filter((d) => !discoveredRef.current.includes(d.name))
            .map((d) => ({ ...d, dist: Math.hypot(d.x - sx, d.y - sy) }))
            .sort((a, b) => a.dist - b.dist)
            .slice(0, 3);
          if (unseen.length) {
            const lines = unseen.map((d) => {
              const a = Math.round(Math.atan2(d.y - sy, d.x - sx) / (Math.PI / 4));
              return `${arrows[(a + 8) % 8]} ${d.name} · ${Math.max(1, Math.round(d.dist / 10)) * 10} paces`;
            });
            showResourceToast(`🪧 ${lines.join('\n')}`, 4200);
          } else {
            showResourceToast('🪧 Every road on this signpost leads somewhere you know.', 2400);
          }
        }
        if (sp !== lastSignpostRef.current) lastSignpostRef.current = sp >= 0 ? sp : null;
        // Spots that fire once each time you step into them.
        const st = useGameStore.getState();
        const now = new Set<string>();
        const enter = (id: string, near: boolean, fire: () => void) => {
          if (!near) return;
          now.add(id);
          if (!insideSpotsRef.current.has(id)) fire();
        };
        BP_DIGS.forEach((d) => {
          if (st.dugSpots.includes(d.id)) return;
          enter(`clue:${d.id}`, Math.hypot(rx - d.lx, ry - d.ly) <= 12, () => {
            st.seeClue(d.id);
            showResourceToast(`📜 ${d.landmark}: ${d.clue}`, 4500);
          });
          enter(`dig:${d.id}`, Math.hypot(rx - d.x, ry - d.y) <= 4, () => {
            if (st.digSpot(d.id, d.gold)) showResourceToast(`⛏️ You dig where the clue said… ${d.gold} gold!`, 3200);
          });
        });
        BP_SKULLS.forEach((k) => {
          if (st.foundSkulls.includes(k.district)) return;
          enter(`skull:${k.district}`, Math.hypot(rx - k.x, ry - k.y) <= 5, () => {
            if (st.findSkull(k.district)) showResourceToast(`💀 Carved skull found! ${st.foundSkulls.length + 1} of ${BP_SKULLS.length}`, 3000);
          });
        });
        BP_BOTTLES.forEach((bt, i) =>
          enter(`bottle:${i}`, Math.hypot(rx - bt.x, ry - bt.y) <= 5, () => {
            const first = st.readBottle(`bottle_${i}`);
            showResourceToast(`🍾 ${first ? 'A message in a bottle!' : 'The bottle again:'}\n${bt.text}`, 5000);
          })
        );
        WORLD_SHORTCUTS.forEach((sc) =>
          enter(`shortcut:${sc.id}`, Math.hypot(rx - sc.b[0], ry - sc.b[1]) <= 5, () => {
            if (useGameStore.getState().unlockShortcut(sc.id))
              showResourceToast(sc.kind === 'log' ? '🪵 You push the dead tree over the brook — a shortcut home!' : '🪢 You drop the rope ladder down the wall — a shortcut!', 3400);
          })
        );
        BP_VIEWPOINTS.forEach((v) =>
          enter(`view:${v.name}`, Math.hypot(rx - v.x, ry - v.y) <= 8, () => {
            // a scenic moment: the view pulls back to the whole island for a few seconds
            if (!planModeRef.current) {
              setOverview(true);
              setTimeout(() => setOverview(false), 3200);
            }
            const fresh = v.districts.filter((d) => !discoveredRef.current.includes(d));
            fresh.forEach((d) => discoverDistrict(d));
            discoveredRef.current = [...discoveredRef.current, ...fresh];
            showResourceToast(
              fresh.length ? `🔭 From ${v.name} you can see ${fresh.join(', ')}` : `🔭 ${v.name} — a fine view of places you know`,
              3600
            );
          })
        );
        BP_NOTICES.forEach((n) =>
          enter(`notice:${n.district}`, Math.hypot(rx - n.x, ry - n.y) <= 8, () => {
            const open = BP_ERRANDS.filter((e) => e.district === n.district && !completedErrandsRef.current.includes(e.id));
            showResourceToast(
              open.length
                ? `📋 ${n.district} notice board — WANTED: Captain Scally, 50 gold (artist's likeness unflattering)\n${open.map((e) => `• ${e.person} wants ${e.amount} ${e.resource}`).join('\n')}`
                : `📋 ${n.district} notice board — WANTED: Captain Scally, 50 gold. Nothing else wanted today.`,
              3800
            );
          })
        );
        BP_HAZARDS.forEach((h, i) =>
          enter(`hazard:${i}`, Math.hypot(rx - h.x, ry - h.y) <= h.r, () =>
            showResourceToast(h.kind === 'wasps' ? '🐝 Wasps! Slow and steady…' : '🪨 Loose rocks overhead — careful!', 2200)
          )
        );
        insideSpotsRef.current = now;
        const fi = ferryUnlockedRef.current ? BP_FERRY.findIndex((f) => Math.hypot(rx - f.x, ry - f.y) <= 14) : -1;
        const fv = fi >= 0 ? fi : null;
        if (fv !== nearbyFerryRef.current) {
          nearbyFerryRef.current = fv;
          setNearbyFerry(fv);
        }
      }
      const district = nextIsland?.id === 'tortuga_cove' ? districtAt(nextPosition) : null;
      if (district && !discoveredRef.current.includes(district)) {
        discoveredRef.current = [...discoveredRef.current, district];
        discoverDistrict(district);
        showResourceToast(`📍 Discovered: ${district}`, 2600);
      }

      // Swap to the "APPROACH DOCK" loop once she's closing in on land, still under sail — only
      // meaningful while boarded and still at sea (nextIsland null); once ashore the docked marker
      // takes over entirely. Checked against a pier's actual line (not just its tip) so the loop
      // starts the moment she lines up with a jetty, same radius as a building's ENTER_RADIUS logic
      // elsewhere, just wider since a ship closes distance faster than a walking player. Also
      // checked against every island's own coastline, not just Tortuga's piers — every island is a
      // potential landing, not only the one with named jetties, so the docking moment shows up
      // wherever the player actually makes for shore.
      if (blackPearlBoardedRef.current && !nextIsland) {
        const pierDist = distanceToNearestPier(nextPosition);
        const nearPier = pierDist <= SHIP_APPROACH_RADIUS;
        const nearCoast =
          !nearPier &&
          ISLAND_LIST.some((island) => {
            const shape = island.shape;
            for (let i = 0; i < shape.length; i++) {
              const a = shape[i];
              const b = shape[(i + 1) % shape.length];
              const from = { x: island.position.x + a.x, y: island.position.y + a.y };
              const to = { x: island.position.x + b.x, y: island.position.y + b.y };
              const closest = closestPointOnSegment(nextPosition, from, to);
              if (Math.hypot(nextPosition.x - closest.x, nextPosition.y - closest.y) <= SHIP_APPROACH_RADIUS) {
                return true;
              }
            }
            return false;
          });
        const nearLand = nearPier || nearCoast;
        if (nearLand !== shipApproachingRef.current) {
          shipApproachingRef.current = nearLand;
          setShipApproaching(nearLand);
        }
        // The sail only actually comes down this close to a genuine pier — see SHIP_FURL_RADIUS's
        // doc comment for why plain coastline never gets this beat.
        const furling = pierDist <= SHIP_FURL_RADIUS;
        if (furling !== shipFurlingRef.current) {
          shipFurlingRef.current = furling;
          setShipFurling(furling);
        }
      } else if (shipApproachingRef.current || shipFurlingRef.current) {
        shipApproachingRef.current = false;
        setShipApproaching(false);
        shipFurlingRef.current = false;
        setShipFurling(false);
      }

      // Making landfall while under sail auto-disembarks: the Black Pearl parks herself right
      // here, waiting to be boarded again, rather than the player staying "boarded" while walking
      // around on land. Gated on `!currentIsland` (the position *before* this tick's move) so this
      // only fires on a genuine sea-to-land transition — boarding happens while already standing
      // on land/a pier, and without this guard the very next tick (still on that same land) would
      // read as "landfall" and instantly un-board the player before they ever left the dock.
      if (nextIsland && !currentIsland && blackPearlBoardedRef.current) {
        // She anchors in the water just off the spot where you stepped ashore (not up on the
        // beach), so she is easy to see and walk back to (2026-11-24).
        const prev = playerRef.current;
        const back = Math.hypot(nextPosition.x - prev.x, nextPosition.y - prev.y) || 1;
        const anchor = {
          x: prev.x - ((nextPosition.x - prev.x) / back) * 10,
          y: prev.y - ((nextPosition.y - prev.y) / back) * 10,
        };
        const parked = islandAtPoint(anchor) ? prev : anchor;
        blackPearlBoardedRef.current = false;
        blackPearlPositionRef.current = parked;
        disembarkBlackPearl(parked, shipFrameRef.current); // she lies at anchor facing the way she came in
      }

      if (nextIsland) {
        if (!blackPearlCapturedRef.current) {
          const bpDist = Math.hypot(
            nextPosition.x - blackPearlPositionRef.current.x,
            nextPosition.y - blackPearlPositionRef.current.y
          );
          if (bpDist <= ENTER_RADIUS) {
            directionRef.current = null;
            startEncounter(
              BLACK_PEARL_CAPTAIN_TEMPLATE.id,
              BLACK_PEARL_CAPTAIN_LEVEL,
              'blackpearl',
              BLACK_PEARL_CAPTAIN_TEMPLATE,
              null,
              'sea'
            );
            return;
          }
        } else if (!blackPearlBoardedRef.current) {
          // The ship itself is drawn on the map now, so boarding never depends on the hidden marker layer.
          // generous reach: her hull is 40 long and often lies a little off the shore (2026-11-24)
          const bpos = blackPearlPositionRef.current;
          const bpD = Math.hypot(nextPosition.x - bpos.x, nextPosition.y - bpos.y);
          const bp = bpD <= BOARD_REACH;
          if (bp) {
            if (!boardPromptShownRef.current) {
              boardPromptShownRef.current = true;
              setShowBoardPrompt(true);
            }
          } else if (boardPromptShownRef.current) {
            boardPromptShownRef.current = false;
            setShowBoardPrompt(false);
          }
          // whistle for her: standing on a shore with open water close by, and the ship far off
          callTickRef.current = (callTickRef.current + 1) % 6;
          if (callTickRef.current === 0) {
            let water: { x: number; y: number } | null = null;
            if (bpD > BOARD_REACH) {
              for (const r of [24, 32, 42, 55, 70, 90]) {
                if (water) break;
                for (let i = 0; i < 16; i++) {
                  const a = (i / 16) * Math.PI * 2;
                  const c = { x: nextPosition.x + Math.cos(a) * r, y: nextPosition.y + Math.sin(a) * r };
                  // enough open water for her hull, not a sliver between piers
                  if (!islandAtPoint(c) && [0, 2, 4, 6].every((k) => !islandAtPoint({ x: c.x + Math.cos(k * 0.785) * 12, y: c.y + Math.sin(k * 0.785) * 8 }))) {
                    water = c;
                    break;
                  }
                }
              }
            }
            callSpotRef.current = water;
            if (!!water !== showCallShipRef.current) {
              showCallShipRef.current = !!water;
              setShowCallShip(!!water);
            }
          }
        }

        let nearbyBuilding = SHOW_BUILDINGS
          ? buildingsForIsland(nextIsland.id).find((building) => {
              const pos = buildingWorldPosition(building, nextIsland.position);
              return Math.hypot(nextPosition.x - pos.x, nextPosition.y - pos.y) <= ENTER_RADIUS;
            })
          : undefined;
        if (!nearbyBuilding && planModeRef.current && nextIsland.id !== 'tortuga_cove' && PLAN_DOORS[nextIsland.id]) {
          let best: { id: string; d: number } | null = null;
          for (const door of PLAN_DOORS[nextIsland.id]) {
            const d = Math.hypot(nextPosition.x - door.x, nextPosition.y - door.y);
            if (d <= TOWN_DOOR_RADIUS && (!best || d < best.d)) best = { id: door.id, d };
          }
          if (best) nearbyBuilding = BUILDINGS.find((b) => b.id === best!.id);
        }
        if (!nearbyBuilding && SHOW_TORTUGA_V2 && nextIsland.id === 'tortuga_cove') {
          // Town-core terraces: nearest door within reach (doors sit ~28 units apart, so the
          // nearest-door rule picks the facade Scally is actually standing in front of).
          let best: { id: string; d: number } | null = null;
          for (const door of BLUEPRINT_DOORS) {
            const d = Math.hypot(nextPosition.x - door.x, nextPosition.y - door.y);
            if (d <= TOWN_DOOR_RADIUS && (!best || d < best.d)) best = { id: door.id, d };
          }
          if (best) nearbyBuilding = BUILDINGS.find((b) => b.id === best!.id);
        }
        if (nearbyBuilding) {
          if (nearbyBuildingPromptIdRef.current !== nearbyBuilding.id) {
            nearbyBuildingPromptIdRef.current = nearbyBuilding.id;
            setNearbyBuildingPrompt(nearbyBuilding);
          }
        } else if (nearbyBuildingPromptIdRef.current) {
          nearbyBuildingPromptIdRef.current = null;
          setNearbyBuildingPrompt(null);
        }

        const lord = SHOW_MAP_MARKERS ? pirateLordForIsland(nextIsland.id) : undefined;
        if (lord) {
          const lp = pirateLordWorldPosition(lord, nextIsland.position);
          if (Math.hypot(nextPosition.x - lp.x, nextPosition.y - lp.y) <= ENTER_RADIUS) {
            directionRef.current = null;
            setCurrentPirateLord(lord.id);
            navigation.navigate('PirateLord');
            return;
          }
        }

        const nearbyQuest = SHOW_MAP_MARKERS
          ? SIDE_QUESTS.find((q) => {
              if (q.islandId !== nextIsland.id || !q.offset) return false;
              const qp = sideQuestWorldPosition(q as SideQuest & { offset: { x: number; y: number } }, nextIsland.position);
              return Math.hypot(nextPosition.x - qp.x, nextPosition.y - qp.y) <= ENTER_RADIUS;
            })
          : undefined;
        if (nearbyQuest) {
          directionRef.current = null;
          setCurrentSideQuest(nearbyQuest.id);
          navigation.navigate('SideQuest');
          return;
        }

        if (SHOW_MAP_MARKERS && nearbyRescuePointPos(nextPosition, nextIsland)) {
          directionRef.current = null;
          navigation.navigate('Rescue');
          return;
        }

        const nearbyBlackfinStage = SHOW_MAP_MARKERS
          ? BLACKFIN_STAGES.find((stage) => {
              if (stage.islandId !== nextIsland.id || completedBlackfinStageIds.includes(stage.id)) {
                return false;
              }
              const bp = blackfinStageWorldPosition(stage, nextIsland.position);
              return Math.hypot(nextPosition.x - bp.x, nextPosition.y - bp.y) <= ENTER_RADIUS;
            })
          : undefined;
        if (nearbyBlackfinStage) {
          directionRef.current = null;
          setCurrentBlackfinStage(nearbyBlackfinStage.id);
          navigation.navigate('Blackfin');
          return;
        }

        const nearbyGraceStage = SHOW_MAP_MARKERS
          ? GRACE_STAGES.find((stage) => {
              if (stage.islandId !== nextIsland.id || completedGraceStageIds.includes(stage.id)) {
                return false;
              }
              const op = graceStageWorldPosition(stage, nextIsland.position);
              return Math.hypot(nextPosition.x - op.x, nextPosition.y - op.y) <= ENTER_RADIUS;
            })
          : undefined;
        if (nearbyGraceStage) {
          directionRef.current = null;
          setCurrentGraceStage(nearbyGraceStage.id);
          navigation.navigate('Grace');
          return;
        }

        // Resource nodes gather passively while walking through — no navigation, no interrupt.
        const nearbyNode = SHOW_MAP_MARKERS || nextIsland.id === 'tortuga_cove'
          ? RESOURCE_NODES.find((n) => {
              if (n.islandId !== nextIsland.id) return false;
              const np = resourceNodeWorldPosition(n, nextIsland.position);
              return Math.hypot(nextPosition.x - np.x, nextPosition.y - np.y) <= ENTER_RADIUS;
            })
          : undefined;
        if (nearbyNode) {
          const result = gatherResource(nearbyNode.id);
          if (result.success && result.resourceId && result.amount) {
            const resource = RESOURCES[result.resourceId];
            showResourceToast(`${resource.emoji} +${result.amount} ${resource.name}!`);
          }
        }

        // Salvage sites gather passively too, once the Diving Bell is owned.
        const nearbySite = SHOW_MAP_MARKERS
          ? SALVAGE_SITES.find((site) => {
              if (site.islandId !== nextIsland.id) return false;
              const sp = salvageSiteWorldPosition(site, nextIsland.position);
              return Math.hypot(nextPosition.x - sp.x, nextPosition.y - sp.y) <= ENTER_RADIUS;
            })
          : undefined;
        if (nearbySite && shipUpgradesRef.current.includes(nearbySite.requiresUpgradeId)) {
          const result = salvageSite(nearbySite.id);
          if (result.success && result.amount) {
            showResourceToast(`🤿 Salvaged ${result.amount} gold!`);
          }
          if (result.treasureId) {
            const treasure = TREASURES[result.treasureId];
            showResourceToast(`${treasure.emoji} Treasure! ${treasure.name}`, 4500);
          }
        }

        // Treasure sites — same passive walk-through pickup as resource nodes/salvage. Skips ones
        // already found (no marker for those anyway, see the render section below).
        const nearbyTreasureSite = SHOW_MAP_MARKERS
          ? TREASURE_SITES.find((site) => {
              if (site.islandId !== nextIsland.id || foundTreasureIds.includes(site.treasureId)) {
                return false;
              }
              const tp = treasureSiteWorldPosition(site, nextIsland.position);
              return Math.hypot(nextPosition.x - tp.x, nextPosition.y - tp.y) <= ENTER_RADIUS;
            })
          : undefined;
        if (nearbyTreasureSite) {
          const result = findTreasureSite(nearbyTreasureSite.id);
          if (result.success && result.treasureId) {
            const treasure = TREASURES[result.treasureId];
            showResourceToast(`${treasure.emoji} Treasure! ${treasure.name}`, 4500);
            // The hoard auto-assembles inside the store action the instant the 7th fragment lands
            // (see withHoardCheck in gameStore.ts) — this is just a second, delayed toast so both
            // reveals are readable instead of one overwriting the other.
            const hoardJustAssembled =
              result.treasureId !== 'grimtides_hoard' &&
              useGameStore.getState().foundTreasureIds.includes('grimtides_hoard');
            if (hoardJustAssembled) {
              setTimeout(() => {
                showResourceToast("👑 All 7 fragments found — Grimtide's Lost Hoard assembles itself!", 5500);
              }, 1200);
            }
          }
        }

        // Landmarks are scenery, not gameplay — a flavor toast once per approach, no navigation.
        const landmark = SHOW_LANDMARKS ? nearbyLandmark(nextPosition, nextIsland) : undefined;
        if (landmark) {
          if (lastLandmarkIdRef.current !== landmark.id) {
            lastLandmarkIdRef.current = landmark.id;
            showResourceToast(`${landmark.emoji} ${landmark.name}: ${landmark.description}`, 4500);
          }
        } else {
          lastLandmarkIdRef.current = null;
        }

        // Street NPCs are ambient too — same one-shot toast pattern, never a quest.
        const streetNpc = SHOW_STREET_NPCS ? nearbyStreetNpc(nextPosition, nextIsland) : undefined;
        if (streetNpc) {
          if (lastStreetNpcIdRef.current !== streetNpc.id) {
            lastStreetNpcIdRef.current = streetNpc.id;
            showResourceToast(`${streetNpc.emoji} ${streetNpc.name}: ${streetNpc.flavor}`, 3500);
          }
        } else {
          lastStreetNpcIdRef.current = null;
        }
      }

      const nextZoneId = nextIsland?.id ?? null;
      if (nextZoneId !== lastZoneIdRef.current) {
        lastZoneIdRef.current = nextZoneId;
        if (nextIsland) {
          setZoneLabel(nextIsland.name);
          setZoneDescription(nextIsland.description);
          if (nextIsland.isSafeZone) {
            healAllCrew();
            addHeat(-40);
          }
        } else {
          setZoneLabel('The Open Sea');
          setZoneDescription('Nothing but waves in every direction.');
        }
      }

      const now = Date.now();
      if (!CALM_SEAS && now - lastEncounterCheckRef.current > ENCOUNTER_TICK_MS) {
        lastEncounterCheckRef.current = now;
        // Tortuga's own waters are safe too: no fights within the harbour and just outside it (2026-11-24)
        const tort = ISLANDS.tortuga_cove.position;
        const inHomeWaters = Math.hypot(nextPosition.x - tort.x, (nextPosition.y - tort.y) * 1.15) < HOME_WATERS_RADIUS;
        const isSafe = nextIsland?.isSafeZone || inHomeWaters;
        if (!isSafe) {
          const navyRoll = Math.random();
          const rivalRoll = Math.random();
          const merchantRoll = Math.random();
          const wildRoll = Math.random();
          const navyAmbushChance =
            ambushChance('navy', heatRef.current) * (shipUpgradesRef.current.includes('swift_rigging') ? 0.5 : 1);
          if (navyRoll < navyAmbushChance) {
            triggerAmbush('navy', nextPosition);
          } else if (rivalRoll < ambushChance('rival', heatRef.current)) {
            triggerAmbush('rival', nextPosition);
          } else if (!nextIsland && merchantRoll < MERCHANT_SEA_CHANCE) {
            triggerMerchant(nextPosition);
          } else {
            const chance = nextIsland ? nextIsland.encounterChance : SEA_ENCOUNTER_CHANCE;
            if (wildRoll < chance) {
              triggerEncounter(!!nextIsland, nextIsland?.id ?? null, nextPosition);
            }
          }
        }
      }
    }, TICK_MS);

    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isFocused]);

  const currentIsland = islandAtPoint(player);

  // Gentle continuous sway while boarded and drifting at sea (not actively sailing, not docked)
  // so she never looks frozen sitting on open water between drags. Declared here rather than up
  // with the other effects since it needs `currentIsland`, computed fresh each render just above —
  // keyed on its id (a stable primitive) rather than the object itself, which is a new reference
  // every render and would restart the loop on every tick.
  const isDriftingAtSea = blackPearlBoarded && !currentIsland; // a slow swell under her, sailing or still (2026-11-24)
  useEffect(() => {
    if (isDriftingAtSea) {
      shipIdleLoopRef.current = Animated.loop(
        Animated.sequence([
          Animated.timing(shipIdleSway, {
            toValue: -2,
            duration: 1400,
            easing: Easing.inOut(Easing.sin),
            useNativeDriver: true,
          }),
          Animated.timing(shipIdleSway, {
            toValue: 2,
            duration: 1400,
            easing: Easing.inOut(Easing.sin),
            useNativeDriver: true,
          }),
        ])
      );
      shipIdleLoopRef.current.start();
    } else {
      shipIdleLoopRef.current?.stop();
      Animated.timing(shipIdleSway, { toValue: 0, duration: 200, useNativeDriver: true }).start();
    }
    return () => shipIdleLoopRef.current?.stop();
  }, [isDriftingAtSea, shipIdleSway]);

  const sortedLords = [...PIRATE_LORDS].sort((a, b) => a.order - b.order);
  const nextLord = sortedLords.find(
    (lord) => !defeatedLordIds.includes(lord.id) && isLordUnlocked(lord, defeatedLordIds, completedQuestIds)
  );
  const allLordsDefeated = defeatedLordIds.length === PIRATE_LORDS.length;
  const gatedLord =
    !allLordsDefeated && !nextLord ? sortedLords.find((lord) => !defeatedLordIds.includes(lord.id)) : undefined;
  const gateQuest = gatedLord?.requiresQuestId
    ? SIDE_QUESTS.find((q) => q.id === gatedLord.requiresQuestId)
    : undefined;

  // Capturing the Black Pearl always leads — there's no sailing anywhere, so there's nothing
  // else to point at, until she's yours.
  let mainQuestText: string;
  if (!blackPearlCaptured) {
    mainQuestText = 'Capture the Black Pearl from Captain Odessa Kane at Tortuga Cove';
  } else if (allLordsDefeated) {
    mainQuestText = 'Every marque is yours — terror of these waters';
  } else if (nextLord) {
    mainQuestText = `Defeat ${nextLord.name} at ${ISLANDS[nextLord.islandId].name}`;
  } else {
    mainQuestText = gateQuest
      ? `Complete "${gateQuest.title}" at ${ISLANDS[gateQuest.islandId].name}`
      : 'Seek your next target';
  }

  // The compass points at whatever `mainQuestText` is currently naming — same underlying target,
  // just resolved to a world position instead of a sentence. Null means "nothing to point at"
  // (every lord defeated), which hides the compass entirely rather than showing a dead needle.
  let mainQuestTarget: { x: number; y: number } | null = null;
  if (!blackPearlCaptured) {
    mainQuestTarget = blackPearlPosition;
  } else if (nextLord) {
    mainQuestTarget = pirateLordWorldPosition(nextLord, ISLANDS[nextLord.islandId].position);
  } else if (gateQuest) {
    const gateIslandPos = ISLANDS[gateQuest.islandId].position;
    if (gateQuest.offset) {
      mainQuestTarget = sideQuestWorldPosition(
        gateQuest as SideQuest & { offset: { x: number; y: number } },
        gateIslandPos
      );
    } else if (gateQuest.hostedByBuildingId) {
      const hostBuilding = BUILDINGS.find((b) => b.id === gateQuest.hostedByBuildingId);
      mainQuestTarget = hostBuilding ? buildingWorldPosition(hostBuilding, gateIslandPos) : null;
    }
  }
  // Screen/world y increases downward, so "north" (no rotation) needs -dy; atan2(dx, -dy) then
  // gives 0deg when the target is directly above and increases clockwise, matching CSS rotate.
  const compassAngleDeg = mainQuestTarget
    ? (Math.atan2(mainQuestTarget.x - player.x, -(mainQuestTarget.y - player.y)) * 180) / Math.PI
    : null;

  // Same convention as the compass above (0deg = up, clockwise) — the minimap heading arrow uses
  // the live drag direction while moving, and holds its last value once the player lets go.
  if (directionRef.current && (directionRef.current.x !== 0 || directionRef.current.y !== 0)) {
    lastFacingAngleRef.current =
      (Math.atan2(directionRef.current.x, -directionRef.current.y) * 180) / Math.PI;
  }

  // Off-screen resource nodes and side quests on the current island get a small edge-of-screen icon
  // so a player who hasn't explored the island yet can still see roughly where to go — scoped to the
  // current island only (a marker pointing at something on a different island wouldn't be
  // actionable). Resource nodes are skipped while on cooldown (nothing to gather right now); side
  // quests are limited to the standalone ones with their own `.offset` map marker (quests hosted by
  // a building are meant to be found by talking to patrons, not marked), skip completed ones, and
  // skip the current gate quest since that one's already covered by the compass above.
  type EdgeIndicator = { id: string; emoji: string; pos: { x: number; y: number } };
  const resourceEdgeIndicators: EdgeIndicator[] = currentIsland
    ? RESOURCE_NODES.filter(
        (n) => n.islandId === currentIsland.id && (resourceNodeCooldowns[n.id] ?? 0) <= Date.now()
      )
        .map((n) => {
          const targetPos = resourceNodeWorldPosition(n, ISLANDS[n.islandId].position);
          const edgePos = edgeIndicatorPosition(player, targetPos, viewport, EDGE_ICON_MARGIN);
          return edgePos ? { id: n.id, emoji: RESOURCES[n.resourceId].emoji, pos: edgePos } : null;
        })
        .filter((x): x is EdgeIndicator => x !== null)
    : [];
  const sideQuestEdgeIndicators: EdgeIndicator[] = currentIsland
    ? SIDE_QUESTS.filter(
        (q) =>
          q.islandId === currentIsland.id &&
          !completedQuestIds.includes(q.id) &&
          q.id !== gateQuest?.id &&
          // Standalone quests already have their own map marker, so they're always eligible.
          // Building-hosted quests (patrons) are meant to be found by exploring, not signposted —
          // but once accepted, there's an item to deliver back to a specific building, and "explore
          // to find it" no longer applies. Show those only after acceptance.
          (q.offset || (q.hostedByBuildingId && acceptedQuestIds.includes(q.id)))
      )
        .map((q) => {
          const islandPos = ISLANDS[q.islandId].position;
          const targetPos = q.offset
            ? sideQuestWorldPosition(q as SideQuest & { offset: { x: number; y: number } }, islandPos)
            : (() => {
                const hostBuilding = BUILDINGS.find((b) => b.id === q.hostedByBuildingId);
                return hostBuilding ? buildingWorldPosition(hostBuilding, islandPos) : null;
              })();
          if (!targetPos) return null;
          const edgePos = edgeIndicatorPosition(player, targetPos, viewport, EDGE_ICON_MARGIN);
          return edgePos ? { id: q.id, emoji: '📜', pos: edgePos } : null;
        })
        .filter((x): x is EdgeIndicator => x !== null)
    : [];
  // The Black Pearl isn't scoped to the current island (she can be anywhere she was last left),
  // and isn't hidden until she's boarded — she's the whole point of the "add an external screen
  // emoji so it can be found" ask, so unlike the resource/quest icons above she always gets a
  // shot at an edge indicator regardless of which island the player is standing on.
  const blackPearlEdgeIndicator: EdgeIndicator | null = blackPearlBoarded
    ? null
    : (() => {
        const edgePos = edgeIndicatorPosition(player, blackPearlPosition, viewport, EDGE_ICON_MARGIN);
        return edgePos ? { id: 'black_pearl', emoji: BLACK_PEARL_EMOJI, pos: edgePos } : null;
      })();
  const edgeIndicators = SHOW_MAP_MARKERS
    ? [
        ...resourceEdgeIndicators,
        ...sideQuestEdgeIndicators,
        ...(blackPearlEdgeIndicator ? [blackPearlEdgeIndicator] : []),
      ]
    : [];

  // Mood badge over the header portrait, driven by the same wanted-heat gauge shown just below it
  // (see the heat bar render further down) — neutral in the clear, determined once law/rivals start
  // paying attention, visibly rattled once heat is genuinely dangerous. A real, honest use of the
  // face set: it reflects state MapScreen actually has, rather than reaching for an expression with
  // no story behind it. `captainFaceOverride` (occasional idle wink, or a happy/laugh flash on a
  // real win — see the effects above) takes priority over the plain heat tier while it's set.
  const captainFace = captainPortrait(
    captainFaceOverride ?? (heat > 60 ? FACE_HURT : heat > 25 ? FACE_DETERMINED : FACE_NEUTRAL),
    blackPearlCaptured || CHEEKY_ALWAYS_FOLLOW,
  );

  return (
    <SafeAreaView style={styles.safeArea} edges={['top']}>
      <View style={styles.header}>
        <View style={styles.titleRow}>
          <View style={styles.captainTagRow}>
            <View>
              <RNImage source={SCALLY_PORTRAIT} resizeMode="contain" style={styles.captainPortrait} />
              {captainFace && (
                <RNImage source={captainFace} resizeMode="contain" style={styles.captainFaceBadge} />
              )}
            </View>
            <View>
              <Text style={styles.captainTag}>{CAPTAIN_NAME}</Text>
              <Text style={styles.title}>🏴‍☠️ {zoneLabel}</Text>
            </View>
          </View>
          {__DEV__ && (
            <Pressable onPress={() => navigation.navigate('Debug')} style={styles.debugButton}>
              <Text style={styles.debugButtonText}>🛠</Text>
            </Pressable>
          )}
        </View>
        <View style={styles.headerRow}>
          <Text style={styles.headerText}>💰 {gold} gold</Text>
          <Pressable onPress={() => navigation.navigate('Menu')} style={styles.crewButton}>
            <Text style={styles.crewButtonText}>☰ Menu</Text>
          </Pressable>
        </View>
        <View style={styles.heatTrack}>
          <View
            style={[
              styles.heatFill,
              {
                width: `${heat}%`,
                backgroundColor: heat > 60 ? '#e53935' : heat > 25 ? '#ffb300' : '#4caf50',
              },
            ]}
          />
          <Text style={styles.heatLabel}>⚠️ Heat {Math.round(heat)}%</Text>
        </View>
        <Pressable style={styles.questTracker} onPress={() => navigation.navigate('Quests')}>
          <Text style={styles.questTrackerLabel}>🧭 Main Quest</Text>
          <Text style={styles.questTrackerText} numberOfLines={1}>
            {mainQuestText}
          </Text>
        </Pressable>
      </View>

      <GestureDetector gesture={panGesture}>
      <View
        style={styles.mapContainer}
        onLayout={onLayoutContainer}
      >
        {viewport.width > 0 && (
          <View
            style={[
              styles.world,
              planMode && { backgroundColor: PLAN_PAPER },
              {
                width: WORLD_WIDTH,
                height: WORLD_HEIGHT,
                // The `world` view's own default transform-origin is its center, so a plain
                // { scale: ZOOM } would zoom around (WORLD_WIDTH/2, WORLD_HEIGHT/2) — nowhere
                // near the player on a large multi-island map. This translate cancels that
                // center-origin offset out algebraically so the net effect is exactly "zoom in
                // around the player, then re-center them on screen":
                //   finalTranslate = viewportCenter - worldCenter + ZOOM * (worldCenter - player)
                transform: [
                  {
                    translateX:
                      viewport.width / 2 - WORLD_WIDTH / 2 + viewZoom * (WORLD_WIDTH / 2 - viewCenter.x),
                  },
                  {
                    translateY:
                      viewport.height / 2 - WORLD_HEIGHT / 2 + viewZoom * (WORLD_HEIGHT / 2 - viewCenter.y),
                  },
                  { scale: viewZoom },
                ],
              },
            ]}
          >
            {planMode && <PlanWorld />}
            {!planMode && (
            <Svg
              width={WORLD_WIDTH}
              height={WORLD_HEIGHT}
              style={StyleSheet.absoluteFill}
              pointerEvents="none"
            >
              <Defs>
                {/* Real ground texture, tiled behind Tortuga Cove only for now (first slice of the
                    incremental art pass — see GAME_DESIGN.md) — everywhere else keeps the flat
                    fill below. patternUnits="userSpaceOnUse" ties the tile grid to world
                    coordinates rather than the polygon's own bounding box, so it doesn't stretch. */}
                {/* A 2x2 mirrored super-tile instead of one 64x64 tile repeated directly — with
                    only one grass source image (until the incoming terrain sheet adds real
                    variants), a plain repeat reads as an obvious "wallpaper" once several tiles
                    are visible at once (same blob motif recurring on a predictable grid). Flipping
                    alternating quadrants doubles the effective repeat period to 128 units and
                    breaks the direct copy-paste look for free, no new art needed — the standard
                    trick for stretching one tileable source further. Swap back to a plain single
                    tile (or better, several real variants) once the new sheet lands. */}
                <Pattern id="grassPattern" patternUnits="userSpaceOnUse" width={128} height={128}>
                  <SvgImage href={GROUND_TILES.grass} x={0} y={0} width={64} height={64} />
                  <SvgImage
                    href={GROUND_TILES.grass}
                    x={64}
                    y={0}
                    width={64}
                    height={64}
                    transform="translate(192,0) scale(-1,1)"
                  />
                  <SvgImage
                    href={GROUND_TILES.grass}
                    x={0}
                    y={64}
                    width={64}
                    height={64}
                    transform="translate(0,192) scale(1,-1)"
                  />
                  <SvgImage
                    href={GROUND_TILES.grass}
                    x={64}
                    y={64}
                    width={64}
                    height={64}
                    transform="translate(192,192) scale(-1,-1)"
                  />
                </Pattern>
                {/* Same deal for paved 'main' streets and the stone quay/breakwater, used as a
                    stroke pattern below — SVG strokes can reference a <Pattern> exactly like a
                    fill can. One real stone texture (cobble) covers all three; they're kept
                    visually distinct from each other by width/overlay, not by separate art. */}
                <Pattern id="cobblePattern" patternUnits="userSpaceOnUse" width={32} height={32}>
                  <SvgImage href={GROUND_TILES.cobble} x={0} y={0} width={32} height={32} />
                </Pattern>
                {/* Dirt/rough 'path' style tracks — real soil texture (see GROUND_TILES' doc
                    comment for where this was cut from). */}
                <Pattern id="dirtPattern" patternUnits="userSpaceOnUse" width={32} height={32}>
                  <SvgImage href={GROUND_TILES.dirt} x={0} y={0} width={32} height={32} />
                </Pattern>
                {/* Piers/jetties — a real repeatable dock module (4 corner posts + a plank deck,
                    with genuine alpha transparency around it) instead of a flat wood texture,
                    per direct feedback: "What happened to the jetty's we designed? Not just lines
                    sticking out the water?" Tiled at its native pixel size (56x64) so the posts
                    land at regular intervals down the pier's length, same technique as the ground
                    tile patterns above, just with a structural module instead of a flat texture. */}
                <Pattern id="pierModulePattern" patternUnits="userSpaceOnUse" width={56} height={64}>
                  <SvgImage href={WORLD_SPRITES.pierModule} x={0} y={0} width={56} height={64} />
                </Pattern>
              </Defs>

              {ISLAND_LIST.map((island) => (
                <Polygon
                  key={island.id}
                  points={island.shape
                    .map((p) => `${island.position.x + p.x},${island.position.y + p.y}`)
                    .join(' ')}
                  fill={island.id === 'tortuga_cove' ? 'url(#grassPattern)' : '#2c7a4b'}
                  stroke={island.isSafeZone ? '#ffd166' : '#1f5a37'}
                  strokeWidth={3}
                />
              ))}

              {false && (
                <SvgImage
                  href={TORTUGA_V2_BACKDROP.source}
                  x={ISLANDS.tortuga_cove.position.x + TORTUGA_V2_BACKDROP.x}
                  y={ISLANDS.tortuga_cove.position.y + TORTUGA_V2_BACKDROP.y}
                  width={TORTUGA_V2_BACKDROP.width}
                  height={TORTUGA_V2_BACKDROP.height}
                  preserveAspectRatio="none"
                />
              )}

              {/* Garden/yard patches, centered on each entity's precomputed HOUSE/BUILDING_GARDEN_
                  OFFSETS rather than its actual position — nudged away from any real path so the
                  yard never geometrically overlaps a street/pier/quay (the house's own icon can
                  still front the path just fine; only the tinted yard shape is repositioned).
                  Drawn here, before streets/piers/quays in the same SVG, as a second line of
                  defense: belt-and-suspenders in case a garden ever still grazes a path edge, the
                  road paint wins. The house/building icons themselves render in a separate View
                  layer on top of this whole Svg, at their real, unmoved position. */}
              {SHOW_GARDENS &&
                HOUSES.map((house, i) => {
                  const islandPos = ISLANDS[house.islandId].position;
                  const offset = HOUSE_GARDEN_OFFSETS[i];
                  return (
                    <Circle
                      key={`house-garden-${i}`}
                      cx={islandPos.x + offset.x}
                      cy={islandPos.y + offset.y}
                      r={HOUSE_GARDEN_RADIUS}
                      fill="rgba(139, 195, 74, 0.22)"
                      stroke="rgba(85, 139, 47, 0.45)"
                      strokeWidth={1}
                    />
                  );
                })}
              {SHOW_GARDENS &&
                BUILDINGS.map((building) => {
                  const islandPos = ISLANDS[building.islandId].position;
                  const offset = BUILDING_GARDEN_OFFSETS[building.id];
                  return (
                    <Circle
                      key={`building-garden-${building.id}`}
                      cx={islandPos.x + offset.x}
                      cy={islandPos.y + offset.y}
                      r={BUILDING_GARDEN_RADIUS}
                      fill="rgba(139, 195, 74, 0.16)"
                      stroke="rgba(85, 139, 47, 0.35)"
                      strokeWidth={1}
                    />
                  );
                })}

              {/* Roads/paths rework (2026-09-11), per direct feedback: "redo the roads and paths.
                  Using the sprites we have... I don't want any junction bigger sprites or round
                  blobs." Replaces the old single-tile SVG <Pattern>-stroke technique (one repeating
                  cobble/dirt texture stretched down a variable-width `<Line>`, plus a separately-
                  sized `<Rect>` patch to paper over the corner gap that approach left) with real,
                  individually placed tile sprites from the actual pool of cut tile art
                  (COBBLE_TILES/PATH_DIRT_TILES — see worldSprites.ts; TERRAIN_BRIEF.md's own doc
                  comment on that pool says explicitly it's a flat, not-shape-keyed set meant to be
                  scattered, not autotiled, so this picks a deterministic-but-varied tile per grid
                  cell rather than inventing a corner/junction/straight distinction the art was
                  never cut to support). Every tile — straight run, corner, or crossing — is the
                  same STREET_TILE_SIZE square, so there is no separate "junction shape" to look
                  bigger or rounder than the rest; see STREET_TILE_SIZE's own comment for why 24
                  and why uniform across both styles. */}
              {SHOW_STREETS &&
                STREETS.map((street, si) => {
                const islandPos = ISLANDS[street.islandId].position;
                const from = { x: islandPos.x + street.from.x, y: islandPos.y + street.from.y };
                const to = { x: islandPos.x + street.to.x, y: islandPos.y + street.to.y };
                const pool = street.style === 'main' ? COBBLE_TILES : PATH_DIRT_TILES;
                const angleDeg = (Math.atan2(to.y - from.y, to.x - from.x) * 180) / Math.PI;
                return streetTilePositions(from, to, STREET_TILE_SIZE).map((p, ti) => (
                  <SvgImage
                    key={`street-${si}-${ti}`}
                    href={pool[tileVariantIndex(p.x, p.y, pool.length)]}
                    x={p.x - STREET_TILE_SIZE / 2}
                    y={p.y - STREET_TILE_SIZE / 2}
                    width={STREET_TILE_SIZE}
                    height={STREET_TILE_SIZE}
                    preserveAspectRatio="xMidYMid slice"
                    // Rotates the tile to follow the segment's own direction — a no-op for
                    // Tortuga's axis-aligned grid (always a multiple of 90°) and what keeps a
                    // handful of New Providence's older, pre-rebuild diagonal streets from reading
                    // as a "staircase" of unrotated squares.
                    transform={`rotate(${angleDeg} ${p.x} ${p.y})`}
                  />
                ));
              })}

              {/* Belt-and-suspenders corner coverage: since every tile above is a full square
                  centered exactly on its own grid point (not a thin directional stroke), two
                  segments sharing an endpoint already both place a same-size tile there and the
                  corner is covered without any of this — but STREET_JUNCTIONS (every real shared
                  endpoint, precomputed once in streets.ts) still gets one explicit same-size tile
                  on top, in case a future segment ever doesn't land exactly on the shared grid
                  point. Uniform STREET_TILE_SIZE here too — the old version's whole reason to
                  exist (patching a width mismatch between a wider 'main' stroke and a narrower
                  'path' one) no longer applies now that both styles share one tile size. */}
              {SHOW_STREETS &&
                STREET_JUNCTIONS.map((junction, i) => {
                const islandPos = ISLANDS[junction.islandId].position;
                const cx = islandPos.x + junction.point.x;
                const cy = islandPos.y + junction.point.y;
                const pool = junction.style === 'main' ? COBBLE_TILES : PATH_DIRT_TILES;
                return (
                  <SvgImage
                    key={`junction-${i}`}
                    href={pool[tileVariantIndex(cx, cy, pool.length)]}
                    x={cx - STREET_TILE_SIZE / 2}
                    y={cy - STREET_TILE_SIZE / 2}
                    width={STREET_TILE_SIZE}
                    height={STREET_TILE_SIZE}
                    preserveAspectRatio="xMidYMid slice"
                  />
                );
              })}

              {SHOW_DOCK &&
                PIERS.map((pier, i) => {
                // Tortuga's docks are painted on the Art map base from the plan.
                if ((pier.townDrawn && SHOW_TORTUGA_V2) || pier.islandId === 'tortuga_cove') return null;
                const islandPos = ISLANDS[pier.islandId].position;
                const x1 = islandPos.x + pier.from.x;
                const y1 = islandPos.y + pier.from.y;
                const x2 = islandPos.x + pier.to.x;
                const y2 = islandPos.y + pier.to.y;
                // A real repeatable dock module (pierModulePattern — 4 corner posts + a plank
                // deck, cut with genuine alpha transparency) instead of a flat wood-plank
                // texture — a flat tiled texture read as "just lines sticking out the water" per
                // direct feedback asking where "the jetty's we designed" went. This module is the
                // exact piece the reference sheet itself draws stacked in a column (confirming
                // it's meant to tile), so repeating it down each pier's length reads as a real
                // built structure — regularly spaced posts, a woven deck, sea visible through the
                // gaps between modules — rather than a solid colored/textured band.
                //
                // Some piers now bend (T-head/L-head "wraps around" jetties — see harbor.ts) so a
                // single PIERS entry can be a vertical spur OR one of its horizontal head arms.
                // pierModulePattern tiles in fixed world-space coordinates (56 wide x 64 tall), not
                // rotated to follow the stroke, so strokeWidth has to match whichever pattern
                // dimension is actually the segment's cross-section: 56 (the module's own width)
                // for a vertical run, 64 (its height) for a horizontal one — using 56 on a
                // horizontal segment would clip the top/bottom of every post.
                const isHorizontal = y1 === y2;
                return (
                  <Line
                    key={`pier-${i}`}
                    x1={x1}
                    y1={y1}
                    x2={x2}
                    y2={y2}
                    stroke="url(#pierModulePattern)"
                    strokeWidth={isHorizontal ? 64 : 56}
                    strokeLinecap="square"
                  />
                );
              })}

              {SHOW_DOCK &&
                QUAYS.map((quay, i) => {
                if ((quay.townDrawn && SHOW_TORTUGA_V2) || quay.islandId === 'tortuga_cove') return null;
                const islandPos = ISLANDS[quay.islandId].position;
                const x1 = islandPos.x + quay.from.x;
                const y1 = islandPos.y + quay.from.y;
                const x2 = islandPos.x + quay.to.x;
                const y2 = islandPos.y + quay.to.y;
                // Real stone texture (the same cobble tile as paved streets, since it's the only
                // stone art cut so far) plus a lighter flat highlight down the center — a built
                // embankment, not a wooden walkway, so it still reads distinctly from both the
                // piers above and the paved town streets despite sharing the texture.
                return (
                  <React.Fragment key={`quay-${i}`}>
                    <Line x1={x1} y1={y1} x2={x2} y2={y2} stroke="url(#cobblePattern)" strokeWidth={24} strokeLinecap="square" />
                    <Line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#c9c9c0" strokeOpacity={0.35} strokeWidth={14} strokeLinecap="square" />
                  </React.Fragment>
                );
              })}

              {SHOW_DOCK &&
                BREAKWATER.map((arm, i) => {
                const islandPos = ISLANDS[arm.islandId].position;
                const x1 = islandPos.x + arm.from.x;
                const y1 = islandPos.y + arm.from.y;
                const x2 = islandPos.x + arm.to.x;
                const y2 = islandPos.y + arm.to.y;
                // Same cobble texture as the quay, darkened with a translucent overlay stroke —
                // rougher, darker stone than the quay, since it's rubble sheltering the harbor
                // basin, not somewhere a ship ties up.
                return (
                  <React.Fragment key={`breakwater-${i}`}>
                    <Line x1={x1} y1={y1} x2={x2} y2={y2} stroke="url(#cobblePattern)" strokeWidth={18} strokeLinecap="square" />
                    <Line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#1c1c18" strokeOpacity={0.4} strokeWidth={18} strokeLinecap="square" />
                  </React.Fragment>
                );
              })}
            </Svg>
            )}

            {SHOW_HOUSES &&
              HOUSES.map((house, i) => {
              const islandPos = ISLANDS[house.islandId].position;
              const pos = houseWorldPosition(house, islandPos);
              // Tortuga Cove is the only island with real house art cut so far (see
              // worldSprites.ts HOUSE_SPRITES) — everywhere else keeps the emoji rotation.
              if (house.islandId === 'tortuga_cove') {
                const sprite = HOUSE_SPRITES[i % HOUSE_SPRITES.length];
                const size = HOUSE_SPRITE_SIZE;
                return (
                  <View
                    key={i}
                    style={[styles.house, { left: pos.x - size / 2, top: pos.y - size / 2, width: size, height: size }]}
                    pointerEvents="none"
                  >
                    <RNImage source={sprite} resizeMode="contain" style={{ width: size, height: size }} />
                  </View>
                );
              }
              const emoji = HOUSE_EMOJIS[i % HOUSE_EMOJIS.length];
              return (
                <View
                  key={i}
                  style={[styles.house, { left: pos.x - 13, top: pos.y - 13 }]}
                  pointerEvents="none"
                >
                  <Text style={styles.houseEmoji}>{emoji}</Text>
                </View>
              );
            })}

            {SHOW_SCENERY &&
              SCENERY.map((prop, i) => {
              const islandPos = ISLANDS[prop.islandId].position;
              const pos = sceneryWorldPosition(prop, islandPos);
              const natureId = natureSpriteFor(prop.emoji, i);
              if (natureId) {
                const size = (prop.fontSize ?? 22) * 1.9;
                return (
                  <View
                    key={i}
                    style={[styles.scenery, { left: pos.x - size / 2, top: pos.y - size / 2, width: size, height: size }]}
                    pointerEvents="none"
                  >
                    <RNImage
                      source={NATURE_SPRITES[natureId]}
                      resizeMode="contain"
                      style={{ width: size, height: size }}
                    />
                  </View>
                );
              }
              return (
                <View
                  key={i}
                  style={[styles.scenery, { left: pos.x - 13, top: pos.y - 13 }]}
                  pointerEvents="none"
                >
                  <Text style={{ fontSize: prop.fontSize ?? 22 }}>{prop.emoji}</Text>
                </View>
              );
            })}

            {SHOW_SCENERY &&
              PROPS.map((prop, i) => {
              const islandPos = ISLANDS[prop.islandId].position;
              const pos = propWorldPosition(prop, islandPos);
              const size = (prop.fontSize ?? 22) * 1.7;
              return (
                <View
                  key={`prop-${i}`}
                  style={[styles.scenery, { left: pos.x - size / 2, top: pos.y - size / 2, width: size, height: size }]}
                  pointerEvents="none"
                >
                  <RNImage
                    source={PROP_SPRITES[prop.spriteId]}
                    resizeMode="contain"
                    style={{ width: size, height: size }}
                  />
                </View>
              );
            })}

            {SHOW_SCENERY &&
              [...DOCKED_BOATS, ...OFFSHORE_SHIPS].map((boat, i) => {
              const islandPos = ISLANDS[boat.islandId].position;
              const pos = harborBoatWorldPosition(boat, islandPos);
              return (
                <View
                  key={`boat-${i}`}
                  style={[styles.scenery, { left: pos.x - 15, top: pos.y - 15 }]}
                  pointerEvents="none"
                >
                  <Text
                    style={{
                      fontSize: boat.fontSize ?? 24,
                      transform: [{ rotate: `${boat.rotationDeg ?? 0}deg` }],
                    }}
                  >
                    {boat.emoji}
                  </Text>
                </View>
              );
            })}

            {SHOW_BUILDINGS &&
              BUILDINGS.map((building) => {
              const islandPos = ISLANDS[building.islandId].position;
              const pos = buildingWorldPosition(building, islandPos);
              // Uniform BUILDING_LABEL_SIZE for every building regardless of spriteId — see that
              // constant's own comment for why (no art-sized bump; this is the real footprint).
              const size = BUILDING_LABEL_SIZE;
              return (
                <View
                  key={building.id}
                  style={[
                    styles.building,
                    // Layer-rebuild scaffolding (see SHOW_* comments above): no sprite/emoji art
                    // yet — just the real footprint and position as a highlighted, labeled box, so
                    // the town plan is walkable and legible while the art pipeline catches up.
                    styles.buildingBoxPlaceholder,
                    {
                      width: size,
                      height: size,
                      left: pos.x - size / 2,
                      top: pos.y - size / 2,
                    },
                  ]}
                >
                  {/* The label deliberately wraps at a wider width than the box itself
                      (BUILDING_SIZE, not the smaller true-footprint BUILDING_LABEL_SIZE) — the
                      box's own job is marking the real, overlap-free footprint, not containing
                      text; centered flex alignment on the parent lets a wider name overflow the
                      box symmetrically instead of breaking mid-word to force-fit it. */}
                  {/* No numberOfLines here deliberately: RN Web's line-clamp implementation for
                      it forces max-width:100% relative to the PARENT's (small) content box,
                      which stomped the wider `width` below and wrapped names far narrower than
                      intended, mid-word. A name is at most a few words — natural, uncapped
                      wrapping is fine. */}
                  <Text style={[styles.buildingBoxLabel, { width: BUILDING_SIZE }]}>
                    {building.name}
                  </Text>
                </View>
              );
            })}

            {SHOW_TORTUGA_V2 && !planMode && (
              <View pointerEvents="none" style={StyleSheet.absoluteFill}>
                {/* Art mode is painted from the plan: the island base below, the painted town on top. */}
                <ArtTiles origin={ISLANDS.tortuga_cove.position} cam={camCoarse} all={overview} />
                {/* The town core is now drawn from the plan too (ground in the tiles, houses as sprites). */}
                <ArtSprites origin={ISLANDS.tortuga_cove.position} cam={camCoarse} all={overview} />
                {!overview && <ArtLife origin={ISLANDS.tortuga_cove.position} cam={camCoarse} player={player} />}
                <ShortcutSprites origin={ISLANDS.tortuga_cove.position} unlocked={unlockedShortcuts} />
                {!overview && <Townsfolk origin={ISLANDS.tortuga_cove.position} cam={camCoarse} />}
                {!overview && <SquareLife origin={ISLANDS.tortuga_cove.position} cam={camCoarse} player={player} />}
                {!overview && <NameBoards origin={ISLANDS.tortuga_cove.position} player={player} />}
              </View>
            )}
            {planMode && <BlueprintLayer origin={ISLANDS.tortuga_cove.position} visible={planLayers} />}
            {planMode && <PlanIslands cam={camCoarse} visible={planLayers} />}
            {/* Townsfolk, bobbing ships, gulls, sea glints — and the moored Black Pearl, drawn with
                the same sailing sprite and size the player gets once aboard. */}
            <TownLife origin={ISLANDS.tortuga_cove.position} ship={mooredShip} plan={planMode} doneErrands={completedErrands} />
            {!planMode && <SeaTraffic origin={ISLANDS.tortuga_cove.position} cam={camCoarse} />}
            {!editMode && !NO_FOG && <DiscoveryFog origin={ISLANDS.tortuga_cove.position} discovered={discoveredDistricts} />}
            {planMode && editMode && (
              <EditOverlay origin={ISLANDS.tortuga_cove.position} edits={edits} selected={editSelected} />
            )}
            {overview && (
              <View
                pointerEvents="none"
                style={{
                  position: 'absolute',
                  left: player.x - 9 / viewZoom,
                  top: player.y - 9 / viewZoom,
                  width: 18 / viewZoom,
                  height: 18 / viewZoom,
                  borderRadius: 9 / viewZoom,
                  backgroundColor: '#e8432e',
                  borderWidth: 3 / viewZoom,
                  borderColor: '#fff',
                }}
              />
            )}

            {SHOW_LANDMARKS &&
              LANDMARKS.map((landmark) => {
              const islandPos = ISLANDS[landmark.islandId].position;
              const pos = landmarkWorldPosition(landmark, islandPos);
              if (landmark.sprite) {
                const sourceMap =
                  landmark.sprite.category === 'building'
                    ? BUILDING_SPRITES
                    : landmark.sprite.category === 'nature'
                    ? NATURE_SPRITES
                    : landmark.sprite.category === 'landmark'
                    ? LANDMARK_SPRITES
                    : PROP_SPRITES;
                const source = (sourceMap as Record<string, ImageSourcePropType>)[landmark.sprite.id];
                const size = BUILDING_SIZE * 1.6;
                return (
                  <View
                    key={landmark.id}
                    style={[
                      styles.landmark,
                      { left: pos.x - size / 2, top: pos.y - size / 2, width: size, height: size },
                    ]}
                    pointerEvents="none"
                  >
                    <RNImage source={source} resizeMode="contain" style={{ width: size, height: size }} />
                  </View>
                );
              }
              return (
                <View
                  key={landmark.id}
                  style={[
                    styles.landmark,
                    {
                      left: pos.x - BUILDING_SIZE / 2,
                      top: pos.y - BUILDING_SIZE / 2,
                    },
                  ]}
                  pointerEvents="none"
                >
                  <Text style={styles.buildingEmoji}>{landmark.emoji}</Text>
                </View>
              );
            })}

            {/* The Tortuga gate — real sliced art rather than a LANDMARKS entry, since it's a
                single one-off piece rather than a repeatable type. Sat just off the tavern
                district, roughly where the town road opens onto the harbor square. */}
            {SHOW_LANDMARKS && (() => {
              const gatePos = {
                x: ISLANDS.tortuga_cove.position.x - 40,
                y: ISLANDS.tortuga_cove.position.y - 40,
              };
              const gateSize = BUILDING_SIZE * 2;
              return (
                <View
                  style={[
                    styles.landmark,
                    {
                      width: gateSize,
                      height: gateSize,
                      left: gatePos.x - gateSize / 2,
                      top: gatePos.y - gateSize / 2,
                    },
                  ]}
                  pointerEvents="none"
                >
                  <RNImage
                    source={WORLD_SPRITES.tortugaGate}
                    resizeMode="contain"
                    style={{ width: gateSize, height: gateSize }}
                  />
                </View>
              );
            })()}

            {SHOW_STREET_NPCS &&
              STREET_NPCS.map((npc) => {
              const islandPos = ISLANDS[npc.islandId].position;
              const sim = npcSimRef.current.get(npc.id) ?? initNpcSim(npc);
              const pos = { x: islandPos.x + sim.x, y: islandPos.y + sim.y };
              // Individual flavor emoji (a dice, a fiddle, a cat) read as confusing clutter once
              // they're moving around the street — swapped for the same walking-person sprite the
              // player uses, in the same front/side pose based on which axis they're moving along,
              // so every wanderer on screen unambiguously reads as "a person walking."
              const dx = sim.targetX - sim.x;
              const dy = sim.targetY - sim.y;
              const npcEmoji =
                Math.abs(dy) > Math.abs(dx) ? PLAYER_EMOJI_LAND_FRONT : PLAYER_EMOJI_LAND_SIDE;
              const npcFacingRight = dx > 0;
              return (
                <View
                  key={npc.id}
                  style={[styles.streetNpc, { left: pos.x - 5, top: pos.y - 5 }]}
                  pointerEvents="none"
                >
                  <Text
                    style={[
                      styles.streetNpcEmoji,
                      { transform: [{ scaleX: npcFacingRight ? -1 : 1 }] },
                    ]}
                  >
                    {npcEmoji}
                  </Text>
                  {/* Small solid patch over the torso only — the glyph itself (skin included)
                      renders fully untouched above and below it. */}
                  <View
                    style={[
                      styles.streetNpcClothingPatch,
                      { backgroundColor: npcClothingColor(npc.id) },
                    ]}
                    pointerEvents="none"
                  />
                </View>
              );
            })}

            {SHOW_MAP_MARKERS &&
              SIDE_QUESTS.filter((quest) => quest.offset).map((quest) => {
              const islandPos = ISLANDS[quest.islandId].position;
              const pos = sideQuestWorldPosition(quest as SideQuest & { offset: { x: number; y: number } }, islandPos);
              const isCompleted = completedQuestIds.includes(quest.id);
              const isAccepted = acceptedQuestIds.includes(quest.id);
              const questStyle = isCompleted
                ? styles.questMarkerDone
                : isAccepted
                ? styles.questMarkerAccepted
                : styles.questMarkerAvailable;
              return (
                <View
                  key={quest.id}
                  style={[
                    styles.building,
                    questStyle,
                    {
                      left: pos.x - BUILDING_SIZE / 2,
                      top: pos.y - BUILDING_SIZE / 2,
                    },
                  ]}
                >
                  <RNImage source={ICON_MAP} resizeMode="contain" style={styles.questMarkerIcon} />
                </View>
              );
            })}

            {SHOW_MAP_MARKERS &&
              RESOURCE_NODES.map((node) => {
              const islandPos = ISLANDS[node.islandId].position;
              const pos = resourceNodeWorldPosition(node, islandPos);
              const isReady = (resourceNodeCooldowns[node.id] ?? 0) <= Date.now();
              return (
                <View
                  key={node.id}
                  style={[
                    styles.resourceNode,
                    isReady ? styles.resourceNodeReady : styles.resourceNodeCooling,
                    {
                      left: pos.x - BUILDING_SIZE / 2,
                      top: pos.y - BUILDING_SIZE / 2,
                    },
                  ]}
                >
                  <Text style={styles.buildingEmoji}>{RESOURCES[node.resourceId].emoji}</Text>
                </View>
              );
            })}

            {SHOW_MAP_MARKERS &&
              SALVAGE_SITES.map((site) => {
              const islandPos = ISLANDS[site.islandId].position;
              const pos = salvageSiteWorldPosition(site, islandPos);
              const isReady =
                shipUpgrades.includes(site.requiresUpgradeId) &&
                (salvageCooldowns[site.id] ?? 0) <= Date.now();
              const isUnlocked = shipUpgrades.includes(site.requiresUpgradeId);
              return (
                <View
                  key={site.id}
                  style={[
                    styles.resourceNode,
                    isReady
                      ? styles.resourceNodeReady
                      : isUnlocked
                      ? styles.resourceNodeCooling
                      : styles.salvageLocked,
                    {
                      left: pos.x - BUILDING_SIZE / 2,
                      top: pos.y - BUILDING_SIZE / 2,
                    },
                  ]}
                >
                  <Text style={styles.buildingEmoji}>🤿</Text>
                </View>
              );
            })}

            {SHOW_MAP_MARKERS &&
              TREASURE_SITES.filter((site) => !foundTreasureIds.includes(site.treasureId)).map(
              (site) => {
                const islandPos = ISLANDS[site.islandId].position;
                const pos = treasureSiteWorldPosition(site, islandPos);
                const treasure = TREASURES[site.treasureId];
                const locked = !!site.requiresItemId && (inventory[site.requiresItemId] ?? 0) <= 0;
                return (
                  <View
                    key={site.id}
                    style={[
                      styles.resourceNode,
                      { borderColor: rarityColor(treasure.rarity) },
                      locked && styles.salvageLocked,
                      {
                        left: pos.x - BUILDING_SIZE / 2,
                        top: pos.y - BUILDING_SIZE / 2,
                      },
                    ]}
                  >
                    <Text style={styles.buildingEmoji}>{locked ? '🔒' : treasure.emoji}</Text>
                  </View>
                );
              }
            )}

            {SHOW_MAP_MARKERS && (() => {
              const islandPos = ISLANDS[RESCUE_POINT.islandId].position;
              const pos = rescuePointWorldPosition(islandPos);
              const hasPrisoners = capturedCrew.length > 0;
              return (
                <View
                  style={[
                    styles.building,
                    hasPrisoners ? styles.questMarkerAvailable : styles.rescueMarkerEmpty,
                    {
                      left: pos.x - BUILDING_SIZE / 2,
                      top: pos.y - BUILDING_SIZE / 2,
                    },
                  ]}
                >
                  <Text style={styles.buildingEmoji}>🔓</Text>
                </View>
              );
            })()}

            {SHOW_MAP_MARKERS &&
              BLACKFIN_STAGES.filter((stage) => !completedBlackfinStageIds.includes(stage.id)).map(
              (stage) => {
                const islandPos = ISLANDS[stage.islandId].position;
                const pos = blackfinStageWorldPosition(stage, islandPos);
                return (
                  <View
                    key={stage.id}
                    style={[
                      styles.building,
                      styles.questMarkerAvailable,
                      {
                        left: pos.x - BUILDING_SIZE / 2,
                        top: pos.y - BUILDING_SIZE / 2,
                      },
                    ]}
                  >
                    <Text style={styles.buildingEmoji}>{BLACKFIN_EMOJI}</Text>
                  </View>
                );
              }
            )}

            {SHOW_MAP_MARKERS &&
              GRACE_STAGES.filter((stage) => !completedGraceStageIds.includes(stage.id)).map(
              (stage) => {
                const islandPos = ISLANDS[stage.islandId].position;
                const pos = graceStageWorldPosition(stage, islandPos);
                return (
                  <View
                    key={stage.id}
                    style={[
                      styles.building,
                      styles.questMarkerAvailable,
                      {
                        left: pos.x - BUILDING_SIZE / 2,
                        top: pos.y - BUILDING_SIZE / 2,
                      },
                    ]}
                  >
                    <Text style={styles.buildingEmoji}>{GRACE_EMOJI}</Text>
                  </View>
                );
              }
            )}

            {SHOW_MAP_MARKERS &&
              PIRATE_LORDS.map((lord) => {
              const islandPos = ISLANDS[lord.islandId].position;
              const pos = pirateLordWorldPosition(lord, islandPos);
              const isDefeated = defeatedLordIds.includes(lord.id);
              const isUnlocked = isLordUnlocked(lord, defeatedLordIds, completedQuestIds);
              const fortStyle = isDefeated
                ? styles.fortDefeated
                : isUnlocked
                ? styles.fortAvailable
                : styles.fortLocked;
              return (
                <View
                  key={lord.id}
                  style={[
                    styles.fort,
                    fortStyle,
                    {
                      left: pos.x - BUILDING_SIZE / 2,
                      top: pos.y - BUILDING_SIZE / 2,
                    },
                  ]}
                >
                  <Text style={styles.buildingEmoji}>🏰</Text>
                </View>
              );
            })}

            {/* Hidden while boarded — she's under the player's feet at that point, represented by
                the sea player-emoji instead of a separate marker. Otherwise always visible,
                wherever she was last left, guarded or not. */}
            {SHOW_MAP_MARKERS && !blackPearlBoarded && (
              <View
                style={[
                  styles.building,
                  blackPearlCaptured ? styles.blackPearlMarkerCaptured : styles.blackPearlMarkerGuarded,
                  // Keep the status-color ring (red = guarded, green = captured) but drop the
                  // translucent fill behind it — it would tint the ship art muddy.
                  { backgroundColor: 'transparent' },
                  {
                    width: BUILDING_SIZE * 1.8,
                    height: BUILDING_SIZE * 1.8,
                    left: blackPearlPosition.x - (BUILDING_SIZE * 1.8) / 2,
                    top: blackPearlPosition.y - (BUILDING_SIZE * 1.8) / 2,
                  },
                ]}
                pointerEvents="none"
              >
                {!blackPearlCaptured && (
                  <Text style={styles.buildingQuestIndicator}>{BLACK_PEARL_FLAG_EMOJI}</Text>
                )}
                <RNImage
                  source={WORLD_SPRITES.blackShip}
                  resizeMode="contain"
                  style={{ width: BUILDING_SIZE * 1.8, height: BUILDING_SIZE * 1.8 }}
                />
                {showMonkeyOnDeck && (
                  <RNImage
                    source={monkeyWinking ? MONKEY_WINK : MONKEY_IDLE}
                    resizeMode="contain"
                    style={styles.monkeyOnDeck}
                  />
                )}
              </View>
            )}

            {cheekyFollowing && !shoulder && (
              <View
                pointerEvents="none"
                style={{
                  position: 'absolute',
                  left: cheeky.x - C3_CANVAS / 2,
                  // 3D Cheeky: his feet (C3_FEET down his canvas) on the same ground line as Scally's boots.
                  top: cheeky.y + PLAYER_FEET - C3_CANVAS * C3_FEET,
                  width: C3_CANVAS,
                  height: C3_CANVAS,
                }}
              >
                {/* Same opacity-toggle trick as Scally's own frames (see the "ghosting" note on the
                    player sprite): every frame stays mounted and decoded, only one is visible. */}
                {(() => {
                  const celebrating = emoteOverlay?.frames === CELEBRATE_FRAMES;
                  // hops beside Scally when he walks, drops onto all fours when he runs
                  const active = celebrating ? C3_CELEBRATE : isMoving ? (isRunning ? C3_RUN[cheeky.dir] : C3_HOP[cheeky.dir]) : C3_IDLE[cheeky.dir];
                  const idx = celebrating
                    ? Math.min(Math.round((emoteFrame * C3_CELEBRATE.length) / CELEBRATE_FRAMES.length), C3_CELEBRATE.length - 1)
                    : isMoving
                    ? isRunning
                      ? Math.floor(cheekyDistRef.current / CHEEKY_GALLOP_UNITS_PER_FRAME) % active.length
                      : walkSpriteFrame % active.length
                    : cheekyTick % active.length;
                  return active.map((src: any, i: number) => (
                    <RNImage
                      key={`cheeky-${i}`}
                      source={src}
                      resizeMode="contain"
                      style={{ position: 'absolute', width: C3_CANVAS, height: C3_CANVAS, opacity: i === idx ? 1 : 0 }}
                    />
                  ));
                })()}
              </View>
            )}
          </View>
        )}

        {viewport.width > 0 && !overview && (
          <View
            style={[
              styles.player,
              {
                left: viewport.width / 2 - PLAYER_SIZE / 2 + (player.x - cam.x) * viewZoom,
                top: viewport.height / 2 - PLAYER_SIZE / 2 + (player.y - cam.y) * viewZoom,
                transform: [{ scale: viewZoom / ZOOM }],
              },
            ]}
          >
            {/* Every direction's walk/idle/run/flourish frame, mounted once for the life of this
                screen (a sibling of the land/sea branch below, not nested inside it, so boarding
                or disembarking the ship never unmounts it), invisibly, so the browser has already
                decoded all of them before the player ever faces (or stands still, or runs, or
                triggers a flourish in) that direction. 0-size and non-interactive — exists purely
                to force an early decode. See the "ghosting" fix note below. */}
            <View style={styles.preloadFrames} pointerEvents="none">
              {[...ALL_SCALLY_MAP_FRAMES, ...C3_ALL, ...SHIP_3D_FRAMES, ...SHIP_3D_FULL_FRAMES].map((frameSource, i) => (
                <RNImage key={i} source={frameSource} style={styles.preloadFrame} />
              ))}
            </View>
            {currentIsland ? (
              // On land, Captain Scally renders as real sprite art — a true 8-directional walk
              // cycle instead of the old front/side emoji + mirror trick (kept below for the sea
              // token, since no ship sprite was cut).
              //
              // Reverted to a bare walk-cycle-only render on 2026-08-14 at the user's direct
              // request, after three attempted fixes (items 80-82) didn't resolve their "hopping,
              // not walking" report — every overlay this render could show got pulled at once.
              // Re-wired individually on 2026-08-15, each behind the fix for whichever specific
              // thing actually caused the hop (see scallySprites.ts's IDLE_SOURCES/run-cycle doc
              // comments): attack/sword-ready flash takes top priority (a duel interrupt), then any
              // showing single-frame emote (door greeting / victory — a real story moment), then the
              // prolonged-idle flourish (a much longer multi-frame vignette, added 2026-08-22 — see
              // IDLE_FLOURISHES' doc comment in scallySprites.ts — deliberately below the emotes
              // since a greeting or a win should always be able to interrupt idle boredom, not the
              // other way around), then the heat-triggered run cycle, and otherwise the plain
              // walk/idle cycle. The idle and run branches are the two that needed a real fix rather
              // than just an `!isMoving` guard — see those comments for what each one was. The
              // mid-turn pivot flash that used to sit between the attack flash and the emote here
              // was removed 2026-08-22 once real 8-directional walk art made it redundant (see
              // scallySprites.ts).
              //
              // Rendered as a stack of pre-mounted frames with only one opacity:1 at a time, not a
              // single <Image> whose `source` gets swapped every tick — fixed 2026-08-23 after the
              // user reported Scally intermittently vanishing mid-stride ("ghosting... then
              // stutters back into shot"). Reproduced for real in headless Chromium: swapping one
              // <Image>'s source on the web forces a fresh decode of the new bitmap each time, and
              // at a 12-frame ~9fps cycle that decode occasionally missed a paint, showing nothing
              // for a tick — confirmed independent of the art itself (happened on every direction
              // tested) and independent of caching (still happened after minutes of warm-up
              // walking). Toggling `opacity` between already-mounted, already-decoded images is a
              // GPU-composited operation with no decode step, so there's no window where nothing is
              // drawn. See scallySprites.ts's `ALL_SCALLY_MAP_FRAMES` for the other half of this fix
              // (preloading every direction's frames up front so even a fresh direction change never
              // re-triggers a first-time-decode).
              (() => {
                const activePoseFrames = scallyAttackFlash
                  ? [V3_ATTACK[facingDir][scallyAttackFlash === 'attack' ? 5 : 1]]
                  : emoteOverlay
                  ? emoteOverlay.frames
                  : idleFlourish
                  ? idleFlourish.frames
                  : sittingDir && !isMoving
                  ? V3_SIT[sittingDir]
                  : isRunning
                  ? facingDir === 's' && !facingRight
                    ? RUN_S_MIRRORED
                    : RUN_SOURCES_BY_DIR[facingDir]
                  : scallySpriteFrames(facingDir, isMoving);
                const activeFrameIndex = scallyAttackFlash
                  ? 0
                  : emoteOverlay
                  ? emoteFrame
                  : idleFlourish
                  ? idleFlourishFrame
                  : sittingDir && !isMoving
                  ? idleSpriteFrame
                  : isRunning
                  ? walkSpriteFrame
                  : isMoving
                  ? walkSpriteFrame
                  : idleSpriteFrame;
                const activeIndex =
                  ((activeFrameIndex % activePoseFrames.length) + activePoseFrames.length) %
                  activePoseFrames.length;
                return (
                  <Animated.View
                    style={[styles.playerSprite, { transform: [{ translateY: walkBounce }] }]}
                  >
                    <View pointerEvents="none" style={styles.playerShadow} />
                    {shoulder && (() => {
                      // 3D Cheeky scampers from where he sat up onto Scally's left shoulder (screen right, Scally
                      // faces the camera), then sits there. Positions are world units from Scally's centre.
                      const SH = { x: 2.4, y: PLAYER_FEET - 7.8 };          // his seat on the shoulder
                      const PSB = PLAYER_SIZE * 1.5 * 1.15;                   // this view is the sprite box, centred on Scally
                      const from = { x: cheeky.x - player.x, y: cheeky.y - player.y + PLAYER_FEET };
                      const n = SCALLY_CHEEKY_CLIMB.length - 1;
                      const t = shoulder === 'riding' ? 1 : Math.min(1, climbFrame / n);
                      const e = t * t * (3 - 2 * t);
                      const at = { x: from.x + (SH.x - from.x) * e, y: from.y + (SH.y - from.y) * e - 4 * Math.sin(Math.PI * e) };
                      const dir = headingFromVector(SH.x - from.x, SH.y - from.y);
                      const frames = shoulder === 'riding' || t > 0.85 ? C3_PERCH : C3_HOP[dir];
                      const idx = shoulder === 'riding' || t > 0.85 ? cheekyTick % C3_PERCH.length : climbFrame % frames.length;
                      const box = C3_CANVAS * ZOOM;
                      return (
                        <View
                          pointerEvents="none"
                          style={{
                            position: 'absolute',
                            zIndex: 2,
                            left: PSB / 2 + at.x * ZOOM - box / 2,
                            top: PSB / 2 + at.y * ZOOM - box * C3_FEET,
                            width: box,
                            height: box,
                          }}
                        >
                          {frames.map((src: any, i: number) => (
                            <RNImage key={`c3s-${i}`} source={src} resizeMode="contain" style={{ position: 'absolute', width: box, height: box, opacity: i === idx ? 1 : 0 }} />
                          ))}
                        </View>
                      );
                    })()}
                    {activePoseFrames.map((frameSource, i) => (
                      <RNImage
                        key={i}
                        source={frameSource}
                        resizeMode="contain"
                        style={[
                          styles.playerSpriteFrame,
                          { opacity: i === activeIndex ? 1 : 0 },
                        ]}
                      />
                    ))}
                  </Animated.View>
                );
              })()
            ) : (
              // At sea, the Black Pearl herself renders as real sprite art — 8-way directional
              // sailing with a banked pose while turning, a brief "APPROACH DOCK" loop near land,
              // a two-stage "DEPART DOCK" -> "Accelerate" flash right off a fresh boarding, a
              // "Stop/Skid" flash if a fight interrupts the sail, and a layered wake trail that
              // grows with how hard the joystick is pushed. islandAtPoint() blocks sea movement
              // entirely unless boarded (see the movement tick), so this branch is only ever
              // reached while boarded in practice.
              (() => {
                const wakeTier = shipApproaching
                  ? WAKE_SPRITES.small
                  : dragIntensity < 0.45
                  ? WAKE_SPRITES.small
                  : dragIntensity < 0.8
                  ? WAKE_SPRITES.medium
                  : WAKE_SPRITES.large;
                const headingVec = SHIP_HEADING_VECTOR[shipHeading];
                const wakeLayer = (distanceFrac: number, opacity: number) => ({
                  transform: [
                    { translateX: -headingVec.x * SHIP_SPRITE_SIZE * distanceFrac },
                    { translateY: -headingVec.y * SHIP_SPRITE_SIZE * distanceFrac + 6 },
                  ],
                  opacity,
                });
                return (
                  <View style={styles.shipWrap}>
                    <Animated.Image
                      source={(fullSail ? SHIP_3D_FULL_SHADOWS : SHIP_3D_SHADOWS)[shipFrame]}
                      resizeMode="contain"
                      style={[styles.shipSprite, { position: 'absolute', opacity: 0.3, transform: [{ translateY: shipIdleSway }] }]}
                    />
                    {(() => {
                      // Wake (2026-11-24): white churn boiling at the stern that opens into two foam
                      // arms (a Kelvin V) and fades through pale turquoise into the sea; a bow wave
                      // curling off both sides of the bow; foam scales with her speed. Pixel squares
                      // on the 6 px art grid, opacity in hard steps like hand-drawn pixel foam.
                      const now = Date.now();
                      const px = (u: number) => Math.round(u * 6) / 6 * ZOOM;
                      const step = (o: number) => (o > 0.7 ? 0.9 : o > 0.45 ? 0.65 : o > 0.22 ? 0.4 : o > 0.08 ? 0.2 : 0);
                      const out: React.ReactNode[] = [];
                      const dot = (key: string, x: number, y: number, size: number, op: number, col: string) => {
                        const o = step(op);
                        if (!o) return;
                        out.push(
                          <View
                            key={key}
                            pointerEvents="none"
                            style={{
                              position: 'absolute',
                              left: SHIP_SPRITE_SIZE / 2 + px(x - player.x) - px(size) / 2,
                              top: SHIP_SPRITE_H / 2 + px(y - player.y) - px(size) / 2,
                              width: px(size),
                              height: px(size),
                              backgroundColor: col,
                              opacity: o,
                            }}
                          />
                        );
                      };
                      // 1) churned, lighter water: a soft band of pale turquoise that widens behind her
                      for (const w of wakeRef.current) {
                        const age = (now - w.born) / WAKE_LIFE_MS;
                        if (age >= 1 || w.born % 2 !== 0) continue;
                        const width = (2.5 + age * 8) * (0.6 + 0.4 * w.v);
                        const nx = -Math.sin(w.a), ny = Math.cos(w.a) * 0.5;
                        const n = Math.max(1, Math.round(width / 1.5));
                        for (let q = 0; q < n; q++) {
                          if ((q + Math.floor(w.born / 66)) % 2) continue; // dithered, like pixel-art water
                          const off = (q - (n - 1) / 2) * 1.5;
                          dot(`bd${w.born}-${q}`, w.x + nx * off, w.y + ny * off, 1.5, 0.3 * (1 - age) * w.v, '#6fcbd4');
                        }
                      }
                      // 2) foam: a boil at the stern opening into two ragged arms of the V
                      for (const w of wakeRef.current) {
                        const age = (now - w.born) / WAKE_LIFE_MS;
                        if (age >= 1) continue;
                        const nx = -Math.sin(w.a), ny = Math.cos(w.a) * 0.5;
                        const fx = Math.cos(w.a), fy = Math.sin(w.a) * 0.5;
                        if (stormy && w.r > 0.62) continue; // rough water breaks the wake up
                        const k = `wk${w.born}`;
                        const r1 = w.r, r2 = (w.r * 7.13) % 1, r3 = (w.r * 13.7) % 1;
                        if (age < 0.35) {
                          const life = 1 - age / 0.35;
                          dot(k + 'c0', w.x + nx * (r1 - 0.5) * 2, w.y + ny * (r1 - 0.5) * 2, 2 + r2, life * w.v + 0.2, '#ffffff');
                          dot(k + 'c1', w.x - nx * (1.5 + r2) + fx * (r3 - 0.5), w.y - ny * (1.5 + r2) + fy * (r3 - 0.5), 1 + r3, life * 0.8 * w.v, '#f2fdff');
                          dot(k + 'c2', w.x + nx * (1.5 + r3) - fx * (r1 - 0.5), w.y + ny * (1.5 + r3) - fy * (r1 - 0.5), 1 + r1, life * 0.8 * w.v, '#f2fdff');
                        }
                        const spread = (1.4 + age * 11) * (0.6 + 0.4 * w.v);
                        const fade = (1 - age) * (1 - age) * (0.55 + 0.45 * w.v);
                        const col = age < 0.3 ? '#ffffff' : age < 0.6 ? '#e4f8f8' : '#b4e6e8';
                        for (const side of [1, -1]) {
                          const jit = (side > 0 ? r2 : r3) - 0.5;
                          const bx = w.x + nx * (spread + jit) * side, by = w.y + ny * (spread + jit) * side;
                          dot(`${k}a${side}`, bx, by, age < 0.4 ? 1.5 + (side > 0 ? r1 : r2) * 0.5 : 1, fade, col);
                          if (age > 0.12 && (side > 0 ? r1 : r3) > 0.35) {
                            // a second, smaller puff just inside the crest: ragged, not a neat line
                            dot(`${k}b${side}`, bx - nx * side * (0.8 + r3) + fx * jit, by - ny * side * (0.8 + r3) + fy * jit, 1, fade * 0.6, col);
                          }
                        }
                      }
                      // a faint, long-lived track down the middle of her path (the 'scar' a ship leaves)
                      for (const w of wakeRef.current) {
                        const age = (now - w.born) / WAKE_LIFE_MS;
                        if (age < 0.25 || age >= 1 || w.born % 3 !== 0) continue;
                        dot(`tr${w.born}`, w.x, w.y, 1, 0.45 * (1 - age) * w.v, '#bfeef0');
                      }
                      // wash along her sides amidships while she moves
                      {
                        const m = shipMotionRef.current;
                        const v = Math.min(1, m.speed / SHIP_MAX_SPEED);
                        if (v > 0.2) {
                          const c = Math.cos(m.angle), sn = Math.sin(m.angle);
                          const nx = -sn, ny = c * 0.5;
                          const flick = Math.floor(now / 160) % 3;
                          for (const side of [1, -1]) {
                            for (let i = 0; i < 3; i++) {
                              const along = -6 + i * 6 + (flick === i ? 1 : 0);
                              dot(`ws${side}${i}`, player.x + c * along + nx * 5.5 * side, player.y + 4 + sn * 0.5 * along + ny * 5.5 * side, 1, v * 0.55, '#e9fbfb');
                            }
                          }
                        }
                      }
                      return out;
                    })()}
                    <Animated.Image
                      source={(fullSail ? SHIP_3D_FULL_FRAMES : SHIP_3D_FRAMES)[shipFrame] /* the 2026-11-24 3D Black Pearl */}
                      resizeMode="contain"
                      style={[
                        styles.shipSprite,
                        { transform: [{ translateY: shipIdleSway }, { rotate: shipBankRotate }] },
                      ]}
                    />
                    {(() => {
                      // two of her crew pacing the deck (only where the deck is in view: broadside-ish headings)
                      const m = shipMotionRef.current;
                      const c = Math.cos(m.angle), sn = Math.sin(m.angle);
                      if (Math.abs(c) < 0.8) return null; // only near broadside, where her deck is open to view
                      const t = Date.now() / 1000;
                      const px = (u: number) => Math.round(u * 6) / 6 * ZOOM;
                      const hands = [
                        { ph: 0, shirt: '#8c2a22', span: 6, at: -3 },
                        { ph: 2.1, shirt: '#e8e0c8', span: 4, at: 7 },
                      ];
                      return hands.map((h, i) => {
                        const d = h.at + Math.sin(t * 0.35 + h.ph) * h.span;
                        const fx = c * d, fy = 6 + sn * d * 0.5;
                        const bob = Math.floor(t * 4 + i) % 2 ? 0 : 1 / 6;
                        return (
                          <View key={`crew${i}`} pointerEvents="none" style={{ position: 'absolute', left: SHIP_SPRITE_SIZE / 2 + px(fx) - px(1) / 2, top: SHIP_SPRITE_H / 2 + px(fy - 2.5 - bob) }}>
                            <View style={{ width: px(1), height: px(1), backgroundColor: '#d9a57a' }} />
                            <View style={{ width: px(1), height: px(1.5), backgroundColor: h.shirt }} />
                          </View>
                        );
                      });
                    })()}
                    {(() => {
                      const m = shipMotionRef.current;
                      const v = Math.min(1, m.speed / SHIP_MAX_SPEED);
                      if (v <= 0.12) return null;
                      const now = Date.now();
                      const px = (u: number) => Math.round(u * 6) / 6 * ZOOM;
                      const step = (o: number) => (o > 0.7 ? 0.9 : o > 0.45 ? 0.65 : o > 0.22 ? 0.4 : o > 0.08 ? 0.2 : 0);
                      const c = Math.cos(m.angle), sn = Math.sin(m.angle);
                      if (sn < -0.3) return null; // heading away: her bow is round the far side of the hull
                      const nx = -sn, ny = c * 0.5;
                      const bowX = player.x + c * 18, bowY = player.y + 4 + sn * 18 * 0.5;
                      const flick = Math.floor(now / 140) % 2;
                      const out: React.ReactNode[] = [];
                      for (const side of [1, -1]) {
                        for (let i = 0; i < 4; i++) {
                          const back = i * 2.2, out_ = 1.0 + i * (1.0 + v);
                          const size = i === 0 ? 1.5 : 1;
                          const o = step(v * (1 - i * 0.22) * (flick === i % 2 ? 1 : 0.75));
                          if (!o) continue;
                          out.push(
                            <View
                              key={`bw${side}${i}`}
                              pointerEvents="none"
                              style={{
                                position: 'absolute',
                                left: SHIP_SPRITE_SIZE / 2 + px(bowX - c * back + nx * out_ * side - player.x) - px(size) / 2,
                                top: SHIP_SPRITE_H / 2 + px(bowY - sn * 0.5 * back + ny * out_ * side - player.y) - px(size) / 2,
                                width: px(size),
                                height: px(size),
                                backgroundColor: i === 0 ? '#ffffff' : '#e6fafa',
                                opacity: o,
                              }}
                            />
                          );
                        }
                      }
                      return out;
                    })()}
                  </View>
                );
              })()
            )}
          </View>
        )}

        {/* Buildings and towers standing in front of Scally, drawn again on top of him so he
            disappears behind them instead of walking over their roofs. */}
        {viewport.width > 0 && !planMode && !overview && (
          <View
            pointerEvents="none"
            style={[
              styles.world,
              {
                width: WORLD_WIDTH,
                height: WORLD_HEIGHT,
                backgroundColor: 'transparent',
                transform: [
                  { translateX: viewport.width / 2 - WORLD_WIDTH / 2 + viewZoom * (WORLD_WIDTH / 2 - viewCenter.x) },
                  { translateY: viewport.height / 2 - WORLD_HEIGHT / 2 + viewZoom * (WORLD_HEIGHT / 2 - viewCenter.y) },
                  { scale: viewZoom },
                ],
              },
            ]}
          >
            <ArtSprites origin={ISLANDS.tortuga_cove.position} cam={camCoarse} occludeFor={sittingDir && sittingDir !== 'n' ? { x: player.x, y: player.y + PLAYER_FEET } : player} feetY={player.y + PLAYER_FEET} />
            {!overview && <SkyBirds origin={ISLANDS.tortuga_cove.position} cam={camCoarse} />}
            {SHOW_SOLIDS_DEBUG &&
              ART_SOLID_RECTS.filter((r) => Math.abs(r.l - cam.x) < 160 && Math.abs(r.t - cam.y) < 200).map((r, i) => (
                <View key={`sd${i}`} style={{ position: 'absolute', left: r.l, top: r.t, width: r.r - r.l, height: r.b - r.t, backgroundColor: 'rgba(255,0,0,0.35)' }} />
              ))}
          </View>
        )}

        {viewport.width > 0 && !planMode && (
          <DayNight cam={cam} zoom={viewZoom} viewport={viewport} origin={ISLANDS.tortuga_cove.position} extraLamps={planMode ? undefined : shipLanternLamps} windows={planMode ? undefined : ART_WINDOWS} />
        )}
        {viewport.width > 0 && !planMode && SHOW_TORTUGA_V2 &&
          Math.abs(player.x - ISLANDS.tortuga_cove.position.x) < 900 && Math.abs(player.y - ISLANDS.tortuga_cove.position.y) < 900 && (
            <WeatherMood rel={{ x: player.x - ISLANDS.tortuga_cove.position.x, y: player.y - ISLANDS.tortuga_cove.position.y }} viewport={viewport} />
          )}

        {viewport.width > 0 && merchantShipFlash && (() => {
          // The merchant you've intercepted, crossing her path: the 3D-rendered fluyt, facing the
          // opposite way, alongside the Black Pearl and scaled with the sea camera.
          const m = shipMotionRef.current;
          const across = m.angle + Math.PI;
          const fi = ship3dIndex(across);
          const k = viewZoom / ZOOM;
          const perpX = -Math.sin(m.angle);
          const perpY = Math.cos(m.angle);
          const offset = SHIP_SPRITE_SIZE * 1.1 * k;
          const sz = SHIP_SPRITE_SIZE * k;
          return (
            <RNImage
              source={MERCHANT_3D_FRAMES[fi]}
              resizeMode="contain"
              style={[
                styles.merchantShipFlash,
                { width: sz, height: sz, left: viewport.width / 2 - sz / 2 + perpX * offset, top: viewport.height / 2 - sz / 2 + perpY * offset },
              ]}
            />
          );
        })()}

        {viewport.width > 0 && (() => {
          // On Tortuga the radar zooms in and shows the island's own map (streets, paths, docks and
          // every building) so you can find your way; elsewhere it keeps the wide sea view.
          const tort = ISLANDS.tortuga_cove.position;
          const onTortuga =
            SHOW_TORTUGA_V2 && !planMode && Math.abs(player.x - tort.x) < 640 && Math.abs(player.y - tort.y) < 600;
          const radius = onTortuga ? 150 : MINIMAP_RADIUS;
          const wpp = (radius * 2) / MINIMAP_SIZE;
          const minX = player.x - radius;
          const minY = player.y - radius;
          const span = radius * 2;
          // Generous slack beyond the visible circle so items just outside it don't pop in/out
          // right at the edge as the player moves.
          const inView = (x: number, y: number) =>
            x >= minX - 100 && x <= minX + span + 100 && y >= minY - 100 && y <= minY + span + 100;

          // Each mirrors its corresponding SHOW_* toggle above, so the minimap doesn't leak the
          // same content back into view in miniature while the full map has it hidden.
          const forestProps = SHOW_SCENERY
            ? SCENERY.filter((p) => {
                if (!FOREST_EMOJI.has(p.emoji)) return false;
                const pos = sceneryWorldPosition(p, ISLANDS[p.islandId].position);
                return inView(pos.x, pos.y);
              })
            : [];
          const nearHouses = SHOW_HOUSES
            ? HOUSES.filter((h) => {
                const pos = houseWorldPosition(h, ISLANDS[h.islandId].position);
                return inView(pos.x, pos.y);
              })
            : [];
          const nearBuildings = SHOW_BUILDINGS
            ? BUILDINGS.filter((b) => {
                const pos = buildingWorldPosition(b, ISLANDS[b.islandId].position);
                return inView(pos.x, pos.y);
              })
            : [];
          const nearStreets = SHOW_STREETS
            ? STREETS.filter((s) => {
                const islandPos = ISLANDS[s.islandId].position;
                return (
                  inView(islandPos.x + s.from.x, islandPos.y + s.from.y) ||
                  inView(islandPos.x + s.to.x, islandPos.y + s.to.y)
                );
              })
            : [];
          const nearPiers = SHOW_STREETS
            ? PIERS.filter((p) => {
                const islandPos = ISLANDS[p.islandId].position;
                return (
                  inView(islandPos.x + p.from.x, islandPos.y + p.from.y) ||
                  inView(islandPos.x + p.to.x, islandPos.y + p.to.y)
                );
              })
            : [];
          const nearLords = SHOW_MAP_MARKERS
            ? PIRATE_LORDS.filter((l) => {
                const pos = pirateLordWorldPosition(l, ISLANDS[l.islandId].position);
                return inView(pos.x, pos.y);
              })
            : [];
          // Same two categories the edge-of-screen icons already track (see edgeIndicators below) —
          // ready resource nodes, and standalone side quests with their own map marker — but plotted
          // at their exact position instead of clamped to a screen edge, like a GTA blip.
          const nearResourceNodes = SHOW_MAP_MARKERS
            ? RESOURCE_NODES.filter((n) => {
                const pos = resourceNodeWorldPosition(n, ISLANDS[n.islandId].position);
                return (resourceNodeCooldowns[n.id] ?? 0) <= Date.now() && inView(pos.x, pos.y);
              })
            : [];
          const nearQuestMarkers = SHOW_MAP_MARKERS
            ? SIDE_QUESTS.filter((q) => {
                if (!q.offset || completedQuestIds.includes(q.id)) return false;
                const pos = sideQuestWorldPosition(q as SideQuest & { offset: { x: number; y: number } }, ISLANDS[q.islandId].position);
                return inView(pos.x, pos.y);
              })
            : [];

          const arrowLen = 12 * wpp;
          const arrowWidth = 8 * wpp;
          const arrowPoints = [
            `${player.x},${player.y - arrowLen}`,
            `${player.x + arrowWidth},${player.y + arrowLen * 0.6}`,
            `${player.x - arrowWidth},${player.y + arrowLen * 0.6}`,
          ].join(' ');

          return (
            <>
            <Pressable
              style={[styles.miniMap, { borderWidth: 0, backgroundColor: 'transparent', zIndex: 5 }]}
              onPress={() => onTortuga && setShowFullMap(true)}
              hitSlop={4}
            />
            <View pointerEvents="none" style={styles.miniMap}>
              <Svg width={MINIMAP_SIZE} height={MINIMAP_SIZE} viewBox={`${minX} ${minY} ${span} ${span}`}>
                <Rect x={minX} y={minY} width={span} height={span} fill="#124d73" />
                {ISLAND_LIST.map((island) => (
                  <Polygon
                    key={island.id}
                    points={island.shape
                      .map((p) => `${island.position.x + p.x},${island.position.y + p.y}`)
                      .join(' ')}
                    fill={island.isSafeZone ? '#4fae70' : '#3d9963'}
                    stroke={island.isSafeZone ? '#ffd166' : '#1f5a37'}
                    strokeWidth={20}
                  />
                ))}
                {onTortuga && (
                  <SvgImage
                    href={TORTUGA_MINIMAP}
                    x={tort.x - 620}
                    y={tort.y - 580}
                    width={1240}
                    height={1120}
                    preserveAspectRatio="none"
                  />
                )}
                {/* Overlapping same-color circles with no stroke read as one solid tree mass at
                    this scale, echoing a hand-drawn map's clustered-canopy forest texture. */}
                {forestProps.map((prop, i) => {
                  const pos = sceneryWorldPosition(prop, ISLANDS[prop.islandId].position);
                  return <Circle key={`forest-${i}`} cx={pos.x} cy={pos.y} r={50} fill="#1b4d32" />;
                })}
                {!onTortuga && nearStreets.map((street, i) => {
                  const islandPos = ISLANDS[street.islandId].position;
                  const x1 = islandPos.x + street.from.x;
                  const y1 = islandPos.y + street.from.y;
                  const x2 = islandPos.x + street.to.x;
                  const y2 = islandPos.y + street.to.y;
                  return street.style === 'main' ? (
                    <Line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#d9cdb0" strokeWidth={16} strokeLinecap="round" />
                  ) : (
                    <Line
                      key={i}
                      x1={x1}
                      y1={y1}
                      x2={x2}
                      y2={y2}
                      stroke="#a9825a"
                      strokeWidth={10}
                      strokeLinecap="round"
                    />
                  );
                })}
                {/* Piers/jetties — a distinct warm brown from both street colors above so they
                    read as a separate, wooden feature reaching off the coastline rather than
                    another road. */}
                {!onTortuga && nearPiers.map((pier, i) => {
                  const islandPos = ISLANDS[pier.islandId].position;
                  const x1 = islandPos.x + pier.from.x;
                  const y1 = islandPos.y + pier.from.y;
                  const x2 = islandPos.x + pier.to.x;
                  const y2 = islandPos.y + pier.to.y;
                  return (
                    <Line key={`pier-${i}`} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#8a5a2b" strokeWidth={14} strokeLinecap="square" />
                  );
                })}
                {nearHouses.map((house, i) => {
                  const pos = houseWorldPosition(house, ISLANDS[house.islandId].position);
                  return <Circle key={`house-${i}`} cx={pos.x} cy={pos.y} r={14} fill="#caa06a" />;
                })}
                {nearBuildings.map((building) => {
                  const pos = buildingWorldPosition(building, ISLANDS[building.islandId].position);
                  return (
                    <Circle
                      key={building.id}
                      cx={pos.x}
                      cy={pos.y}
                      r={20}
                      fill="#f4e9cd"
                      stroke="#2b1c12"
                      strokeWidth={6}
                    />
                  );
                })}
                {nearLords.map((lord) => {
                  const pos = pirateLordWorldPosition(lord, ISLANDS[lord.islandId].position);
                  const color = defeatedLordIds.includes(lord.id)
                    ? '#4caf50'
                    : isLordUnlocked(lord, defeatedLordIds, completedQuestIds)
                    ? '#ffd166'
                    : '#8a7a6a';
                  return (
                    <Circle key={lord.id} cx={pos.x} cy={pos.y} r={26} fill={color} stroke="#2b1c12" strokeWidth={8} />
                  );
                })}
                {nearResourceNodes.map((node) => {
                  const pos = resourceNodeWorldPosition(node, ISLANDS[node.islandId].position);
                  return (
                    <SvgText
                      key={`res-${node.id}`}
                      x={pos.x}
                      y={pos.y}
                      fontSize={18 * wpp}
                      textAnchor="middle"
                      alignmentBaseline="central"
                    >
                      {RESOURCES[node.resourceId].emoji}
                    </SvgText>
                  );
                })}
                {nearQuestMarkers.map((quest) => {
                  const pos = sideQuestWorldPosition(
                    quest as SideQuest & { offset: { x: number; y: number } },
                    ISLANDS[quest.islandId].position
                  );
                  return (
                    <SvgText
                      key={`quest-${quest.id}`}
                      x={pos.x}
                      y={pos.y}
                      fontSize={20 * wpp}
                      textAnchor="middle"
                      alignmentBaseline="central"
                    >
                      📜
                    </SvgText>
                  );
                })}
                {/* Parked and findable on the radar same as any other blip — hidden while
                    boarded, since at that point the player's own arrow marker is the ship. */}
                {!blackPearlBoarded && inView(blackPearlPosition.x, blackPearlPosition.y) && (
                  <SvgText
                    x={blackPearlPosition.x}
                    y={blackPearlPosition.y}
                    fontSize={20 * wpp}
                    textAnchor="middle"
                    alignmentBaseline="central"
                  >
                    {BLACK_PEARL_EMOJI}
                  </SvgText>
                )}
                {mainQuestTarget && inView(mainQuestTarget.x, mainQuestTarget.y) && (
                  <Circle
                    cx={mainQuestTarget.x}
                    cy={mainQuestTarget.y}
                    r={onTortuga ? 6 : 34}
                    fill="none"
                    stroke="#ffd166"
                    strokeWidth={onTortuga ? 2 : 10}
                  />
                )}
                {onTortuga &&
                  (() => {
                    // the Journal's current target, clamped to the radar's edge when it is further away
                    const prog = { completedErrands, dugSpots, seenClues, foundSkulls, readBottles, discoveredDistricts, resources: resourcesHeld, ferryUnlocked };
                    const rel = { x: player.x - tort.x, y: player.y - tort.y };
                    const live = tracked && !targetDone(tracked, prog) ? tracked : autoTarget(prog, rel);
                    if (!live) return null;
                    let tx = tort.x + live.x;
                    let ty = tort.y + live.y;
                    const dx = tx - player.x;
                    const dy = ty - player.y;
                    const d = Math.hypot(dx, dy);
                    const edge = radius * 0.86;
                    if (d > edge) {
                      tx = player.x + (dx / d) * edge;
                      ty = player.y + (dy / d) * edge;
                    }
                    const r = 5 * wpp;
                    return (
                      <Polygon
                        points={`${tx},${ty - r} ${tx + r},${ty} ${tx},${ty + r} ${tx - r},${ty}`}
                        fill="#b061ff"
                        stroke="#fff"
                        strokeWidth={1.2 * wpp}
                      />
                    );
                  })()}
                {/* The player marker is always plotted at the exact viewBox center — the world
                    scrolls under it as `player` changes, it never itself moves on screen. */}
                <Polygon
                  points={arrowPoints}
                  fill="#ff5252"
                  stroke="#fff"
                  strokeWidth={onTortuga ? 1.5 : 4}
                  transform={`rotate(${lastFacingAngleRef.current} ${player.x} ${player.y})`}
                />
              </Svg>
            </View>
            </>
          );
        })()}

        {dragOrigin && (
          <View
            pointerEvents="none"
            style={[styles.joystickBase, { left: dragOrigin.x - 45, top: dragOrigin.y - 45 }]}
          />
        )}
        {dragKnob && (
          <View
            pointerEvents="none"
            style={[styles.joystickKnob, { left: dragKnob.x - 20, top: dragKnob.y - 20 }]}
          />
        )}

        {resourceToast && (
          <View pointerEvents="none" style={styles.resourceToast}>
            <Text style={styles.resourceToastText}>{resourceToast}</Text>
          </View>
        )}

        {!nearbyBuildingPrompt && !planMode && SHOW_TORTUGA_V2 && !blackPearlBoarded && (() => {
          const o = ISLANDS.tortuga_cove.position;
          const it = nearestInteract({ x: player.x - o.x, y: player.y - o.y });
          if (!it) return null;
          const act = (i: Interact) => {
            const st = useGameStore.getState();
            const last = searchedRef.current.get(i.id) ?? 0;
            const nowS = Date.now() / 1000;
            if (i.kind === 'barrel') {
              if (last) return showResourceToast('🛢️ Already searched — just rope and salt fish.', 2000);
              searchedRef.current.set(i.id, nowS);
              const r = Math.random();
              if (r < 0.35) { const g = 1 + Math.floor(Math.random() * 3); st.addGold(g); showResourceToast(`🪙 Tucked between the staves: ${g} gold!`, 2400); }
              else if (r < 0.5) { st.addResource('rum', 1); showResourceToast('🍶 A forgotten bottle of rum!', 2400); }
              else showResourceToast('🛢️ Nothing but salted herring and old rope.', 2000);
            } else if (i.kind === 'palm') {
              if (last && nowS - last < 120) return showResourceToast('🌴 No more coconuts up there for now.', 2000);
              searchedRef.current.set(i.id, nowS);
              if (Math.random() < 0.6) { st.addResource('coconut', 1); showResourceToast('🥥 Thunk! A coconut drops.', 2200); }
              else showResourceToast('🌴 The fronds rustle. Nothing falls.', 1800);
            } else if (i.kind === 'bench') {
              // 3D Scally sits down on the bench (feet on the ground in front of the seat, facing the bench's way)
              const seat = benchSeat(i);
              if (seat) {
                const spot = { x: o.x + seat.x, y: o.y + seat.y - PLAYER_FEET };
                playerRef.current = spot;
                setPlayer(spot);
                setFacingDir(seat.dir);
                setSittingDir(seat.dir);
              }
              addTimeOffset(CYCLE_SECONDS / 4);
              showResourceToast('🪑 You sit and watch the island go by… the hours slip past.', 2600);
            } else if (i.kind === 'well') {
              if (last) return showResourceToast('🪙 One wish per well, matey.', 2000);
              searchedRef.current.set(i.id, nowS);
              if (Math.random() < 0.25) { st.addGold(2); showResourceToast('✨ The well glints back — 2 gold on the bucket!', 2600); }
              else showResourceToast('🪙 You toss in a wish. Somewhere, a parrot laughs.', 2400);
            } else {
              if (last && nowS - last < 45) return showResourceToast('🎣 Nothing biting yet — give it a moment.', 1800);
              searchedRef.current.set(i.id, nowS);
              if (Math.random() < 0.6) { st.addResource('fish', 1); showResourceToast('🐟 A fat fish off the bridge!', 2200); }
              else showResourceToast('🎣 A nibble… and it got away.', 1800);
            }
          };
          return (
            <Pressable style={styles.buildingPrompt} onPress={() => act(it)}>
              <Text style={styles.buildingPromptText}>{it.label}</Text>
            </Pressable>
          );
        })()}

        {nearbyBuildingPrompt && (
          <Pressable style={styles.buildingPrompt} onPress={confirmEnterBuilding}>
            <Text style={styles.buildingPromptEmoji}>{nearbyBuildingPrompt.emoji}</Text>
            <Text style={styles.buildingPromptText}>Enter {nearbyBuildingPrompt.name}?</Text>
          </Pressable>
        )}

        {(() => {
          if (overview || editMode || showJournal || showFullMap || !viewport.width) return null;
          const o = ISLANDS.tortuga_cove.position;
          const rel = { x: player.x - o.x, y: player.y - o.y };
          if (Math.abs(rel.x) > 620 || Math.abs(rel.y) > 580) return null;
          const progress = {
            completedErrands,
            dugSpots,
            seenClues,
            foundSkulls,
            readBottles,
            discoveredDistricts,
            resources: resourcesHeld,
            ferryUnlocked,
          };
          const live = tracked && !targetDone(tracked, progress) ? tracked : autoTarget(progress, rel);
          // A tracked dig points at its landmark until you've read the clue there, then at the spot.
          const t =
            live?.kind === 'dig'
              ? (() => {
                  const d = BP_DIGS.find((x) => x.id === live.id);
                  return d && Math.hypot(rel.x - d.lx, rel.y - d.ly) < 14 ? { ...live, x: d.x, y: d.y } : live;
                })()
              : live;
          return <TrackerArrow target={t} rel={rel} centre={{ x: viewport.width / 2, y: viewport.height / 2 }} />;
        })()}
        {nearbyErrandId && (() => {
          const e = BP_ERRANDS.find((er) => er.id === nearbyErrandId);
          if (!e) return null;
          const res = RESOURCES[e.resource as keyof typeof RESOURCES];
          const have = resourcesHeld[e.resource] ?? 0;
          const enough = have >= e.amount;
          return (
            <View style={styles.errandCard}>
              <Text style={styles.errandWho}>
                {e.person} · {e.district}
              </Text>
              <Text style={styles.errandLine}>"{e.line}"</Text>
              <Text style={styles.errandNeed}>
                Wants {e.amount} {res?.emoji} {res?.name} · you have {have} · reward {e.gold} gold
                {e.reward ? ` + ${e.reward.kind === 'crew' ? 'a new crew member' : e.reward.kind === 'map' ? 'a map piece' : e.reward.kind === 'ferry' ? 'the rowboat taxi' : `${e.reward.value} ${e.reward.kind}`}` : ''}
              </Text>
              <Pressable
                style={[styles.errandButton, !enough && { opacity: 0.45 }]}
                disabled={!enough}
                onPress={() => {
                  if (completeErrand(e.id, e.resource, e.amount, e.gold)) {
                    const rw = e.reward;
                    if (rw?.kind === 'ferry') unlockFerry();
                    else if (rw?.kind === 'crew') addCrewMember(String(rw.value), 3);
                    else if (rw?.kind === 'map')
                      String(rw.value)
                        .split('|')
                        .forEach((d) => {
                          if (!discoveredRef.current.includes(d)) {
                            discoveredRef.current = [...discoveredRef.current, d];
                            discoverDistrict(d);
                          }
                        });
                    else if (rw) addResource(rw.kind, Number(rw.value));
                    showResourceToast(`🪙 +${e.gold} gold — ${e.person} thanks you${rw ? `\n🎁 ${rw.text}` : ''}`, rw ? 4200 : 2600);
                    nearbyErrandRef.current = null;
                    setNearbyErrandId(null);
                  }
                }}
              >
                <Text style={styles.errandButtonText}>{enough ? 'Hand over' : `Gather ${e.amount - have} more`}</Text>
              </Pressable>
            </View>
          );
        })()}

        {nearbyFerry !== null && !nearbyErrandId && (
          <View style={styles.errandCard}>
            <Text style={styles.errandWho}>🚣 Rowboat taxi · {BP_FERRY[nearbyFerry].name}</Text>
            <Text style={styles.errandNeed}>2 gold a trip · you have {gold}</Text>
            <View style={styles.ferryRow}>
              {BP_FERRY.map((f, i) =>
                i === nearbyFerry ? null : (
                  <Pressable
                    key={f.name}
                    style={[styles.ferryStop, gold < 2 && { opacity: 0.45 }]}
                    disabled={gold < 2}
                    onPress={() => {
                      if (!spendGold(2)) return;
                      const o = ISLANDS.tortuga_cove.position;
                      const to = { x: o.x + f.x, y: o.y + f.y };
                      playerRef.current = to;
                      setPlayer(to);
                      nearbyFerryRef.current = i;
                      setNearbyFerry(i);
                      showResourceToast(`🚣 Rowed to ${f.name}`, 2000);
                    }}
                  >
                    <Text style={styles.ferryStopText}>{f.name}</Text>
                  </Pressable>
                )
              )}
            </View>
          </View>
        )}

        {tieUpSpot && blackPearlBoarded && (
          <Pressable style={styles.buildingPrompt} onPress={confirmTieUp}>
            <Text style={styles.buildingPromptEmoji}>⚓</Text>
            <Text style={styles.buildingPromptText}>Tie up here?</Text>
          </Pressable>
        )}
        {showCallShip && !showBoardPrompt && !blackPearlBoarded && blackPearlCaptured && (
          <Pressable style={styles.buildingPrompt} onPress={callShipHere}>
            <Text style={styles.buildingPromptEmoji}>🚢</Text>
            <Text style={styles.buildingPromptText}>Whistle for the Black Pearl</Text>
          </Pressable>
        )}
        {showBoardPrompt && (
          <Pressable style={styles.buildingPrompt} onPress={confirmBoardBlackPearl}>
            <Text style={styles.buildingPromptEmoji}>{BLACK_PEARL_EMOJI}</Text>
            <Text style={styles.buildingPromptText}>Board the Black Pearl?</Text>
          </Pressable>
        )}

        <Pressable
          style={styles.planToggle}
          onPress={() => setPlanMode((m) => !m)}
          hitSlop={6}
          accessibilityLabel={planMode ? 'Show the island art' : 'Show the island blueprint'}
        >
          <Text style={styles.planToggleText}>{planMode ? '🎨 Art' : '📐 Plan'}</Text>
        </Pressable>
        {planMode && (
          <Pressable style={[styles.planToggle, { top: 106 }]} onPress={() => setShowLayerPanel((v) => !v)} hitSlop={6}>
            <Text style={styles.planToggleText}>🗂 Layers</Text>
          </Pressable>
        )}
        <Pressable
          style={[styles.planToggle, { top: planMode ? 144 : 106 }]}
          onPress={() => {
            directionRef.current = null;
            setOverview((v) => !v);
          }}
          hitSlop={6}
        >
          <Text style={styles.planToggleText}>{overview ? '🔍 Close' : '🗺 Island'}</Text>
        </Pressable>
        {planMode && (
          <Pressable
            style={[styles.planToggle, { top: 182 }, editMode && { backgroundColor: '#d35400' }]}
            onPress={() => {
              directionRef.current = null;
              setEditMode((v) => !v);
              setEditSelected(null);
              setShowLayerPanel(false);
            }}
            hitSlop={6}
          >
            <Text style={styles.planToggleText}>{editMode ? '✓ Done' : '✏️ Edit'}</Text>
          </Pressable>
        )}
        {!editMode && (
          <Pressable
            style={[styles.planToggle, { top: planMode ? 220 : 144 }]}
            onPress={() => {
              directionRef.current = null;
              setShowLayerPanel(false);
              setShowJournal((v) => !v);
            }}
            hitSlop={6}
          >
            <Text style={styles.planToggleText}>📖 Journal</Text>
          </Pressable>
        )}
        {!editMode && !planMode && SHOW_TORTUGA_V2 && (
          <Pressable
            style={[styles.planToggle, { top: 220 }]}
            onPress={() => {
              directionRef.current = null;
              setShowJournal(false);
              setShowInspector((v) => !v);
            }}
            hitSlop={6}
          >
            <Text style={styles.planToggleText}>🔍 Art</Text>
          </Pressable>
        )}
        {showInspector && !planMode && !showJournal && (
          <ArtInspector origin={ISLANDS.tortuga_cove.position} player={player} onClose={() => setShowInspector(false)} />
        )}
        {showJournal && (
          <JournalPanel
            progress={{
              completedErrands,
              dugSpots,
              seenClues,
              foundSkulls,
              readBottles,
              discoveredDistricts,
              resources: resourcesHeld,
              ferryUnlocked,
            }}
            tracked={tracked}
            onTrack={(t) => {
              setTracked(t);
              if (t) setShowJournal(false);
            }}
            onClose={() => setShowJournal(false)}
          />
        )}
        {showFullMap && (() => {
          const o = ISLANDS.tortuga_cove.position;
          const rel = { x: player.x - o.x, y: player.y - o.y };
          const prog = { completedErrands, dugSpots, seenClues, foundSkulls, readBottles, discoveredDistricts, resources: resourcesHeld, ferryUnlocked };
          const live = tracked && !targetDone(tracked, prog) ? tracked : autoTarget(prog, rel);
          return (
            <FullMap rel={rel} target={live ? { x: live.x, y: live.y, label: live.label } : null} discovered={discoveredDistricts} viewport={viewport} onClose={() => setShowFullMap(false)} />
          );
        })()}
        {planMode && editMode && (
          <View style={styles.editBar}>
            <Text style={styles.editBarText}>
              Drag to move · tap to select · {editCount(edits)} edits
            </Text>
            <View style={styles.editBarButtons}>
              {Object.entries(ADDABLE).map(([what, d]) => (
                <Pressable
                  key={what}
                  style={styles.editBarButton}
                  onPress={() => {
                    if (!editPressOnce()) return;
                    const o = ISLANDS.tortuga_cove.position;
                    const r = addItem(editsRef.current, what, playerRef.current.x - o.x, playerRef.current.y - o.y);
                    setEdits(r.edits);
                    saveEdits(r.edits);
                    setEditSelected(r.key);
                  }}
                >
                  <Text style={styles.editBarButtonText}>＋{d.label}</Text>
                </Pressable>
              ))}
            </View>
            {(() => {
              const sel = findItem(edits, editSelected);
              if (!sel) return null;
              const resizable = sel.kind === 'buildings' || (sel.kind === 'added' && sel.label === 'cottage');
              const apply = (next: PlanEdits) => {
                if (!editPressOnce()) return;
                setEdits(next);
                saveEdits(next);
              };
              return (
                <View style={styles.editBarButtons}>
                  <Text style={[styles.editBarText, { alignSelf: 'center' }]}>{sel.label}</Text>
                  {resizable && (
                    <Pressable style={styles.editBarButton} onPress={() => apply(resizeItem(editsRef.current, sel, -2))}>
                      <Text style={styles.editBarButtonText}>− Smaller</Text>
                    </Pressable>
                  )}
                  {resizable && (
                    <Pressable style={styles.editBarButton} onPress={() => apply(resizeItem(editsRef.current, sel, 2))}>
                      <Text style={styles.editBarButtonText}>＋ Bigger</Text>
                    </Pressable>
                  )}
                  <Pressable
                    style={[styles.editBarButton, { backgroundColor: '#c0392b' }]}
                    onPress={() => {
                      apply(deleteItem(editsRef.current, sel));
                      setEditSelected(null);
                    }}
                  >
                    <Text style={styles.editBarButtonText}>🗑 Delete</Text>
                  </Pressable>
                </View>
              );
            })()}
            <View style={styles.editBarButtons}>
              <Pressable
                style={styles.editBarButton}
                onPress={async () => showResourceToast(await exportEdits(editsRef.current), 2600)}
              >
                <Text style={styles.editBarButtonText}>📋 Copy edits</Text>
              </Pressable>
              <Pressable
                style={styles.editBarButton}
                onPress={() => {
                  setEdits(EMPTY_EDITS);
                  saveEdits(EMPTY_EDITS);
                  setEditSelected(null);
                }}
              >
                <Text style={styles.editBarButtonText}>↺ Reset</Text>
              </Pressable>
            </View>
          </View>
        )}
        {planMode && showLayerPanel && (
          <View style={styles.layerPanel}>
            <View style={styles.layerPanelHeader}>
              <Text style={styles.layerPanelTitle}>Plan layers</Text>
              <Pressable onPress={() => setShowLayerPanel(false)} hitSlop={8}>
                <Text style={styles.layerPanelClose}>✕</Text>
              </Pressable>
            </View>
            <View style={styles.layerPanelQuick}>
              <Pressable onPress={() => setPlanLayers(Object.fromEntries(PLAN_LAYERS.map((l) => [l.id, true])))}>
                <Text style={styles.layerPanelQuickText}>All</Text>
              </Pressable>
              <Pressable onPress={() => setPlanLayers(DEFAULT_PLAN_LAYERS)}>
                <Text style={styles.layerPanelQuickText}>Default</Text>
              </Pressable>
              <Pressable onPress={() => setPlanLayers(Object.fromEntries(PLAN_LAYERS.map((l) => [l.id, false])))}>
                <Text style={styles.layerPanelQuickText}>None</Text>
              </Pressable>
            </View>
            <ScrollView style={{ flex: 1 }} contentContainerStyle={styles.layerGrid}>
              {PLAN_LAYERS.filter((l) => l.id !== 'paper').map((l) => (
                <Pressable
                  key={l.id}
                  style={styles.layerRow}
                  onPress={() => setPlanLayers((v) => ({ ...v, [l.id]: !v[l.id] }))}
                >
                  <Text style={styles.layerCheck}>{planLayers[l.id] ? '☑' : '☐'}</Text>
                  <Text style={[styles.layerName, !planLayers[l.id] && { opacity: 0.5 }]}>{l.name}</Text>
                </Pressable>
              ))}
            </ScrollView>
          </View>
        )}

        {compassAngleDeg !== null && (
          <View pointerEvents="none" style={styles.compassBadge}>
            <Text style={[styles.compassEmoji, { transform: [{ rotate: `${compassAngleDeg}deg` }] }]}>
              🧭
            </Text>
          </View>
        )}

        {edgeIndicators.map((indicator) => (
          <View
            key={indicator.id}
            pointerEvents="none"
            style={[
              styles.edgeIndicator,
              { left: indicator.pos.x - EDGE_ICON_SIZE / 2, top: indicator.pos.y - EDGE_ICON_SIZE / 2 },
            ]}
          >
            <Text style={styles.edgeIndicatorEmoji}>{indicator.emoji}</Text>
          </View>
        ))}
      </View>
      </GestureDetector>

      <View style={styles.footer}>
        <Text style={styles.islandDescription}>{zoneDescription}</Text>
        <Text style={styles.statusMessage}>
          Touch and drag anywhere to sail. Let go to stop.
        </Text>
      </View>

      <OnboardingOverlay />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#0b3d5c',
  },
  header: {
    paddingHorizontal: 16,
    paddingTop: 10,
    paddingBottom: 12,
    backgroundColor: '#2b1c12',
    borderBottomWidth: 3,
    borderBottomColor: '#c9a227',
  },
  captainTagRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  captainPortrait: {
    width: 32,
    height: 32,
    borderRadius: 16,
    borderWidth: 1.5,
    borderColor: '#c9a227',
  },
  captainFaceBadge: {
    position: 'absolute',
    bottom: -4,
    right: -4,
    width: 16,
    height: 16,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2b1c12',
    backgroundColor: '#2b1c12',
  },
  captainTag: {
    fontSize: 11,
    fontWeight: '800',
    color: '#ffd166',
    letterSpacing: 0.4,
    marginBottom: 2,
  },
  title: {
    fontSize: 20,
    fontWeight: '700',
    color: '#f4e9cd',
  },
  titleRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  debugButton: {
    backgroundColor: '#444',
    width: 28,
    height: 28,
    borderRadius: 6,
    alignItems: 'center',
    justifyContent: 'center',
  },
  debugButtonText: { fontSize: 14 },
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 6,
  },
  headerText: {
    color: '#f4e9cd',
    fontSize: 15,
  },
  crewButton: {
    backgroundColor: '#c9a227',
    borderWidth: 1,
    borderColor: '#7a5a1e',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
  },
  heatTrack: {
    height: 18,
    backgroundColor: '#1a1008',
    borderWidth: 1,
    borderColor: '#7a5a1e',
    borderRadius: 9,
    marginTop: 8,
    overflow: 'hidden',
    justifyContent: 'center',
  },
  heatFill: {
    position: 'absolute',
    left: 0,
    top: 0,
    bottom: 0,
    borderRadius: 9,
  },
  heatLabel: {
    fontSize: 11,
    color: '#fff',
    textAlign: 'center',
    fontWeight: '700',
  },
  crewButtonText: {
    color: '#2b1c12',
    fontWeight: '700',
  },
  questTracker: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: 'rgba(255, 209, 102, 0.12)',
    borderWidth: 1,
    borderColor: '#c9a227',
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 6,
    marginTop: 8,
  },
  questTrackerLabel: {
    color: '#ffd166',
    fontWeight: '800',
    fontSize: 11,
  },
  questTrackerText: {
    color: '#f4e9cd',
    fontSize: 12,
    marginLeft: 8,
    flexShrink: 1,
    textAlign: 'right',
  },
  mapContainer: {
    flex: 1,
    marginHorizontal: 12,
    borderRadius: 16,
    backgroundColor: '#124d73',
    overflow: 'hidden',
  },
  world: {
    position: 'absolute',
    backgroundColor: '#124d73',
  },
  building: {
    position: 'absolute',
    width: BUILDING_SIZE,
    height: BUILDING_SIZE,
    borderRadius: 8,
    backgroundColor: 'rgba(0,0,0,0.35)',
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 2,
    borderColor: '#f4e9cd',
  },
  // Layer-rebuild placeholder (see SHOW_* comments above): a brighter, more legible box than the
  // default `building` look, since right now the box IS the building — there's no art on top of
  // it yet to carry the read. Real size/position come from the same size/pos math the eventual
  // art will use, so this is a true 1:1 stand-in, not a schematic approximation.
  buildingBoxPlaceholder: {
    backgroundColor: 'rgba(212, 163, 23, 0.55)',
    borderWidth: 2,
    borderColor: '#fff3d6',
    paddingHorizontal: 3,
  },
  buildingBoxLabel: {
    fontSize: 4.6,
    lineHeight: 5.6,
    fontWeight: '700',
    color: '#1a1006',
    textAlign: 'center',
  },
  // Buildings whose type emoji isn't already shaped like a structure (tavern's mugs, fishmonger's
  // fish, smithy's hammer, ...) get a plain house as a base instead, with the real type emoji
  // sitting on top of it like a small badge on the roof.
  buildingHouseBase: {
    fontSize: 30,
  },
  buildingTypeBadge: {
    position: 'absolute',
    top: 3,
    left: 0,
    right: 0,
    textAlign: 'center',
    fontSize: 14,
    zIndex: 2,
  },
  landmark: {
    position: 'absolute',
    width: BUILDING_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
  },
  // The garden/yard tint itself now renders as an SVG circle in the streets layer (so roads
  // paint over it), not here — this is just the plain icon container.
  house: {
    position: 'absolute',
    width: 26,
    height: 26,
    alignItems: 'center',
    justifyContent: 'center',
  },
  houseEmoji: {
    fontSize: 18,
  },
  scenery: {
    position: 'absolute',
    width: 26,
    height: 26,
    alignItems: 'center',
    justifyContent: 'center',
  },
  streetNpc: {
    position: 'absolute',
    width: 10,
    height: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  streetNpcEmoji: {
    fontSize: 7,
  },
  // Positioned over the walking figure's torso only (roughly where a shirt sits on a 7pt-tall
  // glyph centered in a 10x10 box) — tuned against real screenshots, not exact font metrics.
  streetNpcClothingPatch: {
    position: 'absolute',
    left: 3.2,
    top: 3.6,
    width: 3.6,
    height: 2,
    borderRadius: 1,
  },
  buildingEmoji: {
    fontSize: 24,
  },
  questMarkerIcon: {
    width: 26,
    height: 26,
  },
  buildingQuestIndicator: {
    position: 'absolute',
    top: -6,
    right: -6,
    width: 18,
    height: 18,
    zIndex: 1,
  },
  questMarkerAvailable: {
    borderColor: '#ffd166',
  },
  questMarkerAccepted: {
    borderColor: '#ff8c42',
  },
  questMarkerDone: {
    borderColor: '#4caf50',
    opacity: 0.6,
  },
  resourceNode: {
    position: 'absolute',
    width: BUILDING_SIZE - 8,
    height: BUILDING_SIZE - 8,
    borderRadius: (BUILDING_SIZE - 8) / 2,
    backgroundColor: 'rgba(0,0,0,0.35)',
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 2,
  },
  resourceNodeReady: {
    borderColor: '#4caf50',
  },
  resourceNodeCooling: {
    borderColor: '#666',
    opacity: 0.45,
  },
  salvageLocked: {
    borderColor: '#444',
    opacity: 0.3,
  },
  rescueMarkerEmpty: {
    borderColor: '#777',
    opacity: 0.55,
  },
  resourceToast: {
    position: 'absolute',
    top: 16,
    left: 16,
    right: 16,
    alignSelf: 'center',
    maxWidth: 420,
    backgroundColor: 'rgba(6, 35, 49, 0.92)',
    borderWidth: 1,
    borderColor: '#ffd166',
    borderRadius: 10,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  resourceToastText: {
    color: '#f4e9cd',
    fontWeight: '700',
    fontSize: 14,
  },
  buildingPrompt: {
    position: 'absolute',
    bottom: 16,
    left: 16,
    right: 16,
    alignSelf: 'center',
    maxWidth: 420,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
    backgroundColor: 'rgba(43, 28, 18, 0.95)',
    borderWidth: 2,
    borderColor: '#ffd166',
    borderRadius: 14,
    paddingHorizontal: 18,
    paddingVertical: 14,
  },
  buildingPromptEmoji: {
    fontSize: 22,
  },
  buildingPromptText: {
    color: '#f4e9cd',
    fontWeight: '800',
    fontSize: 15,
  },
  compassBadge: {
    position: 'absolute',
    top: 12,
    right: 12,
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: 'rgba(0,0,0,0.45)',
    borderWidth: 2,
    borderColor: '#f4e9cd',
    alignItems: 'center',
    justifyContent: 'center',
  },
  compassEmoji: {
    fontSize: 26,
  },
  planToggle: {
    position: 'absolute',
    top: 68,
    right: 12,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 14,
    backgroundColor: 'rgba(0,0,0,0.55)',
    borderWidth: 2,
    borderColor: '#f4e9cd',
  },
  errandCard: {
    position: 'absolute',
    left: 14,
    right: 14,
    bottom: 18,
    padding: 12,
    borderRadius: 14,
    backgroundColor: 'rgba(36,24,14,0.94)',
    borderWidth: 2,
    borderColor: '#c9a227',
  },
  errandWho: { color: '#f4e9cd', fontSize: 15, fontWeight: '800' },
  ferryRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 8 },
  ferryStop: { backgroundColor: '#c9a227', borderRadius: 8, paddingHorizontal: 10, paddingVertical: 7 },
  ferryStopText: { color: '#24180e', fontWeight: '800', fontSize: 13 },
  errandLine: { color: '#f4e9cd', fontSize: 14, fontStyle: 'italic', marginTop: 4 },
  errandNeed: { color: '#e8c872', fontSize: 13, marginTop: 6 },
  errandButton: { alignSelf: 'flex-start', marginTop: 8, paddingHorizontal: 14, paddingVertical: 7, borderRadius: 10, backgroundColor: '#c9a227' },
  errandButtonText: { color: '#24180e', fontSize: 14, fontWeight: '800' },
  editBar: {
    position: 'absolute',
    left: 12,
    right: 12,
    bottom: 16,
    padding: 10,
    borderRadius: 12,
    backgroundColor: 'rgba(244,241,230,0.97)',
    borderWidth: 2,
    borderColor: '#d35400',
  },
  editBarText: { color: '#2b2a27', fontSize: 13, fontWeight: '700', textAlign: 'center' },
  editBarButtons: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', gap: 8, marginTop: 8 },
  editBarButton: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 10, backgroundColor: '#2b2a27' },
  editBarButtonText: { color: '#f4e9cd', fontSize: 13, fontWeight: '700' },
  layerPanel: {
    position: 'absolute',
    top: 220,
    bottom: 16,
    right: 12,
    width: 340,
    padding: 10,
    borderRadius: 12,
    backgroundColor: 'rgba(244,241,230,0.97)',
    borderWidth: 2,
    borderColor: '#2b2a27',
  },
  layerPanelHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
  layerPanelTitle: { color: '#1f3b5c', fontSize: 15, fontWeight: '800', letterSpacing: 1 },
  layerPanelClose: { color: '#2b2a27', fontSize: 16, fontWeight: '700' },
  layerPanelQuick: { flexDirection: 'row', gap: 14, marginBottom: 6 },
  layerPanelQuickText: { color: '#3b6e9c', fontSize: 13, fontWeight: '700', textDecorationLine: 'underline' },
  layerGrid: { flexDirection: 'row', flexWrap: 'wrap' },
  layerRow: { width: '50%', flexDirection: 'row', alignItems: 'center', paddingVertical: 2, paddingRight: 4 },
  layerCheck: { fontSize: 16, color: '#2b2a27', width: 22 },
  layerName: { fontSize: 11.5, color: '#2b2a27', flexShrink: 1 },
  planToggleText: {
    color: '#f4e9cd',
    fontSize: 13,
    fontWeight: '700',
  },
  edgeIndicator: {
    position: 'absolute',
    width: EDGE_ICON_SIZE,
    height: EDGE_ICON_SIZE,
    borderRadius: EDGE_ICON_SIZE / 2,
    backgroundColor: 'rgba(0,0,0,0.45)',
    borderWidth: 2,
    borderColor: '#f4e9cd',
    alignItems: 'center',
    justifyContent: 'center',
  },
  edgeIndicatorEmoji: {
    fontSize: 17,
  },
  fort: {
    position: 'absolute',
    width: BUILDING_SIZE,
    height: BUILDING_SIZE,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 3,
  },
  fortLocked: {
    backgroundColor: 'rgba(0,0,0,0.35)',
    borderColor: '#777',
    opacity: 0.6,
  },
  fortAvailable: {
    backgroundColor: 'rgba(122, 31, 31, 0.5)',
    borderColor: '#ffd166',
  },
  fortDefeated: {
    backgroundColor: 'rgba(44, 122, 75, 0.5)',
    borderColor: '#4caf50',
  },
  blackPearlMarkerGuarded: {
    backgroundColor: 'rgba(122, 31, 31, 0.5)',
    borderColor: '#ffd166',
  },
  blackPearlMarkerCaptured: {
    backgroundColor: 'rgba(44, 122, 75, 0.5)',
    borderColor: '#4caf50',
  },
  monkeyOnDeck: {
    position: 'absolute',
    width: 20,
    height: 20,
    left: '20%',
    top: '18%',
  },
  player: {
    position: 'absolute',
    width: PLAYER_SIZE,
    height: PLAYER_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
  },
  // v2 frames are a 112x128 canvas with the standing figure 108px tall; sized so he stands the
  // same height as before (the old frames filled ~97% of theirs).
  playerSprite: {
    width: PLAYER_SIZE * 1.5 * 1.15,
    height: PLAYER_SIZE * 1.5 * 1.15,
  },
  // Soft ground shadow under his boots (feet sit 4px above the bottom of the 128px v2 canvas).
  playerShadow: {
    position: 'absolute',
    left: PLAYER_SIZE * 1.725 * 0.5 - PLAYER_SIZE * 1.725 * 0.21,
    top: PLAYER_SIZE * 1.725 * (124 / 128) - PLAYER_SIZE * 1.725 * 0.045,
    width: PLAYER_SIZE * 1.725 * 0.42,
    height: PLAYER_SIZE * 1.725 * 0.09,
    borderRadius: PLAYER_SIZE,
    backgroundColor: 'rgba(30, 18, 8, 0.45)',
  },
  // Each frame in the active walk/idle/run/flourish set overlays the same box, absolutely
  // positioned so they all stack exactly on top of each other — only the active one's `opacity`
  // is 1. See the "ghosting" fix note on the player-sprite render.
  // v3 frames are 297x315: the bottom 297x297 square fills the sprite box exactly as the v2 frames did, and the
  // extra strip on top (cheer jump, raised arms) hangs above the box.
  playerSpriteFrame: {
    position: 'absolute',
    top: `${(-18 / 297) * 100}%`,
    left: 0,
    width: '100%',
    height: `${(315 / 297) * 100}%`,
  },
  // Invisible, zero-footprint — exists purely so every Scally frame image gets mounted (and thus
  // decoded by the browser) well before it's ever actually needed. See the "ghosting" fix note.
  preloadFrames: {
    width: 0,
    height: 0,
    overflow: 'hidden',
  },
  preloadFrame: {
    width: 1,
    height: 1,
  },
  shipWrap: {
    width: SHIP_SPRITE_SIZE,
    height: SHIP_SPRITE_H,
    alignItems: 'center',
    justifyContent: 'center',
  },
  shipSprite: {
    width: SHIP_SPRITE_SIZE,
    height: SHIP_SPRITE_H,
  },
  shipWake: {
    position: 'absolute',
    width: SHIP_WAKE_SIZE,
    height: SHIP_WAKE_SIZE,
    opacity: 0.85,
  },
  merchantShipFlash: {
    position: 'absolute',
  },
  miniMap: {
    position: 'absolute',
    top: 12,
    left: 12,
    width: MINIMAP_SIZE,
    height: MINIMAP_SIZE,
    borderRadius: MINIMAP_SIZE / 2,
    borderWidth: 3,
    borderColor: '#c9a227',
    overflow: 'hidden',
    backgroundColor: '#124d73',
  },
  joystickBase: {
    position: 'absolute',
    width: 90,
    height: 90,
    borderRadius: 45,
    backgroundColor: 'rgba(244, 233, 205, 0.15)',
    borderWidth: 2,
    borderColor: 'rgba(244, 233, 205, 0.4)',
  },
  joystickKnob: {
    position: 'absolute',
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: 'rgba(255, 209, 102, 0.85)',
  },
  footer: {
    padding: 16,
    backgroundColor: '#0b3d5c',
  },
  islandDescription: {
    color: '#f4e9cd',
    fontSize: 14,
    fontStyle: 'italic',
  },
  statusMessage: {
    color: '#ffd166',
    marginTop: 6,
    fontSize: 13,
    fontWeight: '600',
  },
});
