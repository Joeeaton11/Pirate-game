import { NativeStackScreenProps } from '@react-navigation/native-stack';
import React, { useEffect, useRef, useState } from 'react';
import { Image, LayoutChangeEvent, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Gesture, GestureDetector } from 'react-native-gesture-handler';
import { SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { backgroundForBuilding } from '../data/buildingBackgrounds';
import { BUILDINGS, BuildingType } from '../data/buildings';
import { CREW_TEMPLATES } from '../data/crew';
import { AMBIENT_NPCS, BuildingInterior, InteriorFurniture, interiorForBuilding } from '../data/interiors';
import { CRAFTING_RECIPES, ITEMS } from '../data/items';
import { RESOURCE_LIST, RESOURCES } from '../data/resources';
import { SFX, useAmbientLoop, useFootsteps } from '../audio/ambience';
import { FacingDirection, ICON_EXCLAIM, ICON_SPEECH, scallySpriteSource, WAVE_FRAMES } from '../data/scallySprites';
import { CHEEKY_HOP, CHEEKY_IDLE } from '../data/monkeySprites';
import { NPC_SPRITES } from '../data/npcSprites';
import { ROOM_KIT } from '../data/roomKit';
import { SHIP_UPGRADES } from '../data/shipUpgrades';
import { SIDE_QUESTS } from '../data/sideQuests';
import { TREASURES } from '../data/treasures';
import { RootStackParamList } from '../navigation/types';
import { useGameStore } from '../store/gameStore';

type Props = NativeStackScreenProps<RootStackParamList, 'Building'>;

// Base floor tone shown beneath the background Image while it loads, and at the room's edges if the
// art doesn't perfectly fill the floor-plan aspect ratio. INTERIOR_COLORS (the old full-screen fill)
// is gone now that both views render real backdrop art — see buildingBackgrounds.ts.
const FLOOR_COLORS: Record<BuildingType, string> = {
  tavern: '#5c3a20',
  beach: '#a8834a',
  manor: '#4a3760',
  college: '#234a5c',
  shrine: '#234a44',
  shop: '#3a4a5c',
  market: '#3a4a3a',
  fort: '#4a4438',
  chapel: '#3a3a4a',
  warehouse: '#4a3c28',
  customs: '#3a3a2c',
  smithy: '#3a2a22',
  ruins: '#3a4a30',
  gaol: '#3a3a40',
  watchtower: '#463c30',
};

const PLAYER_SIZE = 28;
const NPC_SIZE = 34;
// Rooms used to render at native size with no camera — the whole floor plan fit on screen at a
// glance, nothing to explore. Zooming in (like the outdoor map's own ZOOM) and following the player
// with a camera instead makes the same room data feel like a real space you walk around in, and
// makes furniture/NPCs read bigger and clearer for free, without re-authoring every floor plan.
const INTERIOR_ZOOM = 2;
// The outdoor map moves at LAND_SPEED(45) * its own ZOOM(5) = 225px/s on screen. Rooms only just
// got their own zoom, so ROOM_SPEED needs dividing by INTERIOR_ZOOM to land on that same effective
// screen speed — the old value (90, applied with no zoom at all) was really only 90px/s, well under
// half the outdoor pace, which is the "movement feels slow" bug.
const ROOM_SPEED = 225 / INTERIOR_ZOOM; // world units per second
const DEADZONE = 10;
const MAX_DRAG = 55;
const TICK_MS = 33;
const INTERACT_RADIUS = 38;
/** How close Scally must be to a room hotspot to look at it. */
const HOTSPOT_RADIUS = 34;
const WAVE_FRAME_MS = 140; // in step with the room's 140 ms flicker re-render
/** Rooms open this much closer in, then ease out over ENTRY_ZOOM_MS. */
const ENTRY_ZOOM_BOOST = 0.3;
const ENTRY_ZOOM_MS = 650;
// Ambient (quest-less) NPCs amble at a fraction of the player's pace — a leisurely wander, not a
// race across the room. Quest patrons and the building's own NPC never move: the player (and the
// game's own proximity/interact logic) always needs to find them exactly where the floor plan says.
const AMBIENT_WANDER_SPEED = 40; // world units per second
// How far from an ambient NPC's registered spot a chair/stool counts as "their" seat. Keeps a
// tavern sailor circulating around the bar he's stood at rather than wandering across the whole
// room to sit at a table on the far side.
const AMBIENT_SEAT_RADIUS = 140;

interface AmbientWaypoint {
  x: number;
  y: number;
  seat: boolean;
  facing?: 'front' | 'right';
}

interface AmbientWanderState {
  x: number;
  y: number;
  phase: 'paused' | 'walking';
  seated: boolean;
  target: AmbientWaypoint;
  waitUntil: number;
}

// Clearance added to every solid furniture piece's own footprint so the player stops a believable
// half-body-width short of it, not toe-to-toe.
const PLAYER_FURNITURE_CLEARANCE = PLAYER_SIZE / 2;
// Chairs/stools are deliberately NOT solid — they're small, often clustered tight around a table,
// and NPCs sit in them, so blocking on them would make navigating up to a seated NPC fiddly for no
// real benefit. Doors and decorative floor items (rug/prop) obviously can't block either. Table,
// barrel, shelf, and counter are the pieces actually worth bumping into.

interface FurnitureObstacle {
  x: number;
  y: number;
  radius: number; // already includes the player's own clearance
}

/** Same circle-vs-circle collision-with-sliding trick MapScreen.tsx uses for outdoor
 * buildings/houses (slideAroundObstacles), generalized to per-obstacle radii since furniture
 * pieces aren't all the same size the way outdoor buildings are. If the full move is blocked,
 * retry the X-only and Y-only projections before giving up, so the player slides along a table's
 * edge instead of hard-stopping or clipping through it. This is the "invisible outline" half of
 * painted-backdrop furniture: a table/barrel/shelf/counter blocks movement at roughly its real
 * footprint whether it's a placeholder box today or painted straight into a backdrop later —
 * nothing here depends on how (or whether) the piece is actually rendered. */
function slideAroundFurniture(
  current: { x: number; y: number },
  raw: { x: number; y: number },
  obstacles: FurnitureObstacle[],
  walls: { l: number; r: number; t: number; b: number }[] = []
): { x: number; y: number } {
  const blocked = (pos: { x: number; y: number }) =>
    obstacles.some((o) => Math.hypot(pos.x - o.x, pos.y - o.y) < o.radius) ||
    walls.some((w) => pos.x > w.l - WALL_PAD && pos.x < w.r + WALL_PAD && pos.y > w.t - WALL_PAD && pos.y < w.b + WALL_PAD);
  if (!blocked(raw)) return raw;
  const slideX = { x: raw.x, y: current.y };
  if (!blocked(slideX)) return slideX;
  const slideY = { x: current.x, y: raw.y };
  if (!blocked(slideY)) return slideY;
  return current;
}

/** One-liners townsfolk call out as you pass. Keyed by NPC spot id. */
const CHATTER: Record<string, string[]> = {
  default: ['Ahoy!', 'Mind yer purse, lad.', 'Fair winds.', 'Seen any treasure?'],
  patron_tortuga_drunk: ['Another round!', '*hic* ...where was I?', 'Best rum in Tortuga!'],
  patron_tortuga_rival: ['Keep walkin\', boy.', 'This table\'s taken.', 'Watch yerself.'],
  patron_tortuga_mystic: ['The cards speak of you...', 'Cross my palm with gold.', 'I see a storm coming.'],
  patron_tortuga_local: ['What\'ll it be?', 'Coming through!', 'Mind the tray!'],
  tortuga_amb_sailor: ['Fair winds, lad.', 'Sea\'s choppy today.', 'Seen a kraken once.'],
  tortuga_amb_cook: ['Stew\'s nearly ready!', 'Don\'t ask what\'s in it.', 'Hungry, captain?'],
  tortuga_amb_lass: ['Buy me a drink?', 'Nice hat, captain.', 'Ooh, a monkey!'],
  tortuga_amb_browser: ['Daylight robbery, this.', 'Ooh, ribbons!', 'Is that monkey for sale?'],
  tortuga_amb_deckhand: ['Just a needle, I said.', 'Mind the crates.', 'Bargain, that.'],
  tortuga_amb_apprentice: ['Hot! Hot! Hot!', 'Mind the sparks!', 'Fetch the tongs!'],
  tortuga_amb_clerk: ['Sign here. And here.', 'Fees are due.', 'Next!'],
  tortuga_amb_captain: ['Lost to pirates, again.', 'Where\'s my berth?', 'Bloody tides.'],
  tortuga_amb_galley: ['Rope for the cat...', 'Got any lemons?', 'Smells like tar in here.'],
  tortuga_amb_sailmaker: ['Lovely canvas.', 'Tear it, buy it.', 'Needle and palm, lad.'],
};

/** Scally and Cheeky in rooms, in room units (a painted room is 360 across; its door ~45 wide). */
// v3 (3D) frames are 297x315 with the figure 245px tall: this keeps him the same height indoors as the v2 art
// (which was a 112x128 canvas 40 wide) and his feet in the same place.
const ROOM_SCALLY_W = 45.7;
const ROOM_SCALLY_H = ROOM_SCALLY_W * (315 / 297);
const ROOM_CHEEKY = 22;
/** Room units walked per walk frame (keeps the stride matched to his speed, like outdoors). */
const ROOM_UNITS_PER_FRAME = 4.2;
/** Leaving by the door: once he has walked this far from where he came in, stepping back onto the
 * door (or a painted room's exit zone) takes him outside. */
const DOOR_ARM_DISTANCE = 26;
/** Townsfolk walk-cycle speed (ms per frame) — their wander speed is fixed, so time-based is fine. */
const NPC_WALK_FRAME_MS = 115;
/** How close two townsfolk (or a townsperson and Scally) may get, in room units. */
const NPC_PERSONAL_SPACE = 16;
const DOOR_EXIT_RADIUS = 14;

function facingFromVector(x: number, y: number): FacingDirection {
  const a = (Math.atan2(y, x) * 180) / Math.PI; // 0 = east, 90 = south (screen y grows down)
  const dirs: FacingDirection[] = ['e', 'se', 's', 'sw', 'w', 'nw', 'n', 'ne'];
  return dirs[(Math.round(a / 45) + 8) % 8];
}

/** How close Scally's feet may get to a painted wall, in room units. */
const WALL_PAD = 3;

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

/** Keeps the room camera from showing past the floor plan's own edges. The center-on-player
 * transform below (same formula as MapScreen's outdoor world transform) always renders the
 * player at the exact center of the viewport, which is correct everywhere in open space — but
 * with no clamp, standing near a wall centers the camera on a point close to that wall too,
 * and the camera happily shows blank space beyond the room's bounds because the transform has
 * no notion of "there's nothing past here." interior floor plans are only modestly bigger than
 * the zoomed viewport (unlike the outdoor world, which dwarfs its own viewport), and doors sit
 * right at a room's edge, so this isn't a rare corner case — it's what the very first frame
 * after walking in looks like. Returns the position the CAMERA should center on; the player's
 * own token still renders at their real, unclamped position. */
function clampCameraAxis(playerPos: number, extent: number, viewportExtent: number, zoom: number) {
  const halfView = viewportExtent / (2 * zoom);
  if (extent <= halfView * 2) return extent / 2; // room smaller than the camera's view window — just center it
  return clamp(playerPos, halfView, extent - halfView);
}

function renderFurniture(item: InteriorFurniture, key: number) {
  switch (item.type) {
    case 'counter': {
      const width = item.width ?? 120;
      const height = item.height ?? 24;
      return (
        <View
          key={key}
          style={[
            styles.counter,
            { left: item.x - width / 2, top: item.y - height / 2, width, height },
          ]}
        />
      );
    }
    case 'table':
      return (
        <View key={key} style={[styles.table, { left: item.x - 26, top: item.y - 26 }]} />
      );
    case 'chair':
      return (
        <Text key={key} style={[styles.chairEmoji, { left: item.x - 11, top: item.y - 11 }]}>
          🪑
        </Text>
      );
    case 'stool':
      return (
        <View key={key} style={[styles.stool, { left: item.x - 10, top: item.y - 10 }]} />
      );
    case 'barrel':
      return (
        <View key={key} style={[styles.barrel, { left: item.x - 12, top: item.y - 12 }]} />
      );
    case 'shelf':
      return (
        <View key={key} style={[styles.shelf, { left: item.x - 30, top: item.y - 10 }]} />
      );
    case 'rug':
      return (
        <View key={key} style={[styles.rug, { left: item.x - 60, top: item.y - 40 }]} />
      );
    case 'door': {
      const size = item.fontSize ?? 26;
      return (
        <Text
          key={key}
          style={[styles.doorEmoji, { fontSize: size, left: item.x - size / 2, top: item.y - size / 2 }]}
        >
          🚪
        </Text>
      );
    }
    case 'prop': {
      const size = item.fontSize ?? 22;
      return (
        <Text
          key={key}
          style={[styles.propEmoji, { fontSize: size, left: item.x - size / 2, top: item.y - size / 2 }]}
        >
          {item.emoji}
        </Text>
      );
    }
    default:
      return null;
  }
}

export default function BuildingScreen({ navigation }: Props) {
  const currentBuildingId = useGameStore((s) => s.currentBuildingId);
  const gold = useGameStore((s) => s.gold);
  const hiredBuildingIds = useGameStore((s) => s.hiredBuildingIds);
  const inventory = useGameStore((s) => s.inventory);
  const hireFromBuilding = useGameStore((s) => s.hireFromBuilding);
  const buyItem = useGameStore((s) => s.buyItem);
  const resources = useGameStore((s) => s.resources);
  const sellResource = useGameStore((s) => s.sellResource);
  const craftItem = useGameStore((s) => s.craftItem);
  const convertResource = useGameStore((s) => s.convertResource);
  const theftCooldowns = useGameStore((s) => s.theftCooldowns);
  const stealFromShop = useGameStore((s) => s.stealFromShop);
  const shipUpgrades = useGameStore((s) => s.shipUpgrades);
  const buyShipUpgrade = useGameStore((s) => s.buyShipUpgrade);
  const foundTreasureIds = useGameStore((s) => s.foundTreasureIds);
  const buyTreasure = useGameStore((s) => s.buyTreasure);
  const setCurrentBuilding = useGameStore((s) => s.setCurrentBuilding);
  const markSeen = useGameStore((s) => s.markSeen);
  const setCurrentSideQuest = useGameStore((s) => s.setCurrentSideQuest);
  const completedQuestIds = useGameStore((s) => s.completedQuestIds);
  const [sentToQuarters, setSentToQuarters] = useState(false);
  const [theftResult, setTheftResult] = useState<{ caught: boolean; amount: number } | null>(null);
  const [showCounter, setShowCounter] = useState(false);
  const [nearbyNpcId, setNearbyNpcId] = useState<string | null>(null);
  const [ambientMessage, setAmbientMessage] = useState<string | null>(null);
  // A painted-room hotspot (poster, map, fire...) Scally is standing by, when no one's in reach.
  const [nearbyHotspot, setNearbyHotspot] = useState<number | null>(null);
  // Scally waves hello when he starts talking to someone; holds the wave's start time.
  const [waveStart, setWaveStart] = useState<number | null>(null);
  // Short zoom-in as the room opens (1 = settled).
  const [entryT, setEntryT] = useState(0);
  const ambientMessageTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const building = BUILDINGS.find((b) => b.id === currentBuildingId);
  const patronQuests = building
    ? SIDE_QUESTS.filter((q) => q.hostedByBuildingId === building.id)
    : [];
  const interior: BuildingInterior | null = building
    ? interiorForBuilding(
        building.id,
        patronQuests.map((q) => q.id)
      )
    : null;

  const [roomPlayer, setRoomPlayer] = useState(() => interior?.entryPosition ?? { x: 0, y: 0 });
  // The room's name shows as a short banner on the way in instead of a permanent header, so the
  // whole screen below the status bar is room.
  const insets = useSafeAreaInsets();
  // Scally's walk/idle animation in the room, and Cheeky trotting at his heels.
  const [roomAnim, setRoomAnim] = useState<{ dir: FacingDirection; moving: boolean; frame: number; idle: number }>(
    { dir: 'n', moving: false, frame: 0, idle: 0 }
  );
  const strideRef = useRef(0);
  const cheekyRef = useRef<{ x: number; y: number } | null>(null);
  const [roomCheeky, setRoomCheeky] = useState<{ x: number; y: number } | null>(null);
  const doorArmedRef = useRef(false);
  const leavingRef = useRef(false);
  // Townsfolk call out a line when you walk past (one at a time, each at most every 15 s).
  const [chatter, setChatter] = useState<{ id: string; text: string; until: number } | null>(null);
  const chatterRef = useRef<{ id: string; text: string; until: number } | null>(null);
  const lastChatRef = useRef<Record<string, number>>({});
  // Room sound: plank footsteps, the tavern's crowd, and a crackling hearth/forge where there is one.
  const roomId = interior?.buildingId ?? '';
  const hasFire = roomId === 'tortuga_tavern' || roomId === 'tortuga_smithy';
  useFootsteps(roomAnim.moving && !showCounter, 'wood', 280, 0.4);
  useAmbientLoop(SFX.murmur, roomId === 'tortuga_tavern' && !showCounter ? 0.35 : roomId === 'tortuga_tavern' ? 0.15 : 0);
  useAmbientLoop(SFX.fire, hasFire ? (showCounter ? 0.12 : 0.3) : 0);
  // Re-render a few times a second for candle flicker and the bobbing parrot.
  const [flickerT, setFlickerT] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setFlickerT(Date.now()), 140);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    const start = Date.now();
    const t = setInterval(() => {
      const k = Math.min(1, (Date.now() - start) / ENTRY_ZOOM_MS);
      setEntryT(k);
      if (k >= 1) clearInterval(t);
    }, 30);
    return () => clearInterval(t);
  }, []);
  const idleSinceRef = useRef(Date.now());
  useEffect(() => {
    const t = setInterval(() => setRoomAnim((a) => (a.moving ? a : { ...a, idle: a.idle + 1 })), 160);
    return () => clearInterval(t);
  }, []);
  const [showRoomName, setShowRoomName] = useState(true);
  useEffect(() => {
    const t = setTimeout(() => setShowRoomName(false), 2500);
    return () => clearTimeout(t);
  }, []);
  const roomPlayerRef = useRef(roomPlayer);
  roomPlayerRef.current = roomPlayer;
  const directionRef = useRef<{ x: number; y: number } | null>(null);

  // Which npcSpots are ambient (no quest, not the building's own NPC) and where each is allowed to
  // wander: its own registered spot, plus any chair/stool within AMBIENT_SEAT_RADIUS of it. Quest
  // patrons and 'main' are deliberately left out — they always stay exactly where the floor plan
  // and quest logic expect them.
  const ambientWaypoints = React.useMemo(() => {
    const map: Record<string, AmbientWaypoint[]> = {};
    if (!interior) return map;
    const seats = interior.furniture.filter((f) => f.type === 'chair' || f.type === 'stool');
    for (const spot of interior.npcSpots) {
      // Keepers and quest-givers with a walk cycle pace a few steps either side of their spot
      // (so they stay easy to find and talk to); everyone else is a free-roaming local.
      const sprite = NPC_SPRITES[spot.id === 'main' ? `${interior.buildingId}:main` : spot.id];
      const pinned = spot.id === 'main' || patronQuests.some((q) => q.id === spot.id) || !AMBIENT_NPCS[spot.id];
      if (pinned) {
        if (!sprite?.walk || spot.seated) continue;
        const reach = spot.id === 'main' ? 26 : 12;
        map[spot.id] = [
          { x: spot.x, y: spot.y, seat: false },
          { x: spot.x - reach, y: spot.y, seat: false },
          { x: spot.x + reach, y: spot.y, seat: false },
        ];
        continue;
      }
      const nearbySeats = seats
        .filter((s) => Math.hypot(s.x - spot.x, s.y - spot.y) <= AMBIENT_SEAT_RADIUS)
        // painted rooms: a side-on seat needs a side sitting pose
        .filter((s) => !interior.backdrop || (s.facing === 'right' ? !!sprite?.sitSide : true))
        .map((s) => ({ x: s.x, y: s.y, seat: true, facing: s.facing }));
      map[spot.id] = [{ x: spot.x, y: spot.y, seat: false }, ...nearbySeats];
    }
    return map;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interior?.buildingId]);

  // Invisible collision geometry for solid furniture, built straight from the same x/y (and
  // width/height, for a counter) already authored for rendering — no new data needed. Radii below
  // match renderFurniture()'s own placeholder dimensions so today's colored-box art and tomorrow's
  // painted backdrop both collide the same way regardless of what's actually drawn on screen.
  const furnitureObstacles = React.useMemo(() => {
    const obstacles: FurnitureObstacle[] = [];
    if (!interior) return obstacles;
    for (const item of interior.furniture) {
      switch (item.type) {
        case 'table':
          // Painted rooms measure tables off the art (feet stop at the table edge), so seated
          // drinkers on the far side stay within talking distance.
          obstacles.push({ x: item.x, y: item.y, radius: interior.backdrop ? 22 : 26 + PLAYER_FURNITURE_CLEARANCE });
          break;
        case 'barrel':
          obstacles.push({ x: item.x, y: item.y, radius: interior.backdrop ? 14 : 12 + PLAYER_FURNITURE_CLEARANCE });
          break;
        case 'shelf': {
          // Rendered as a 60x20 rect — two circles spaced along its width so the whole span
          // blocks, not just a point at its center.
          const radius = 14 + PLAYER_FURNITURE_CLEARANCE;
          obstacles.push({ x: item.x - 15, y: item.y, radius });
          obstacles.push({ x: item.x + 15, y: item.y, radius });
          break;
        }
        case 'counter': {
          const width = item.width ?? 120;
          const height = item.height ?? 24;
          const radius = height / 2 + PLAYER_FURNITURE_CLEARANCE;
          // Chain circles along its length so the counter blocks edge-to-edge instead of just at
          // its center — the same circle-obstacle model MapScreen already uses, extended to a
          // piece with real length.
          const step = Math.max(radius, 20);
          for (let cx = item.x - width / 2 + step / 2; cx <= item.x + width / 2; cx += step) {
            obstacles.push({ x: cx, y: item.y, radius });
          }
          break;
        }
        default:
          break; // chair/stool/rug/prop/door stay walk-through
      }
    }
    return obstacles;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interior?.buildingId]);

  const ambientWanderRef = useRef<Map<string, AmbientWanderState>>(new Map());
  const [ambientPositions, setAmbientPositions] = useState<
    Record<string, { x: number; y: number; seated: boolean }>
  >({});

  useEffect(() => {
    const map = new Map<string, AmbientWanderState>();
    const initial: Record<string, { x: number; y: number; seated: boolean }> = {};
    for (const [id, waypoints] of Object.entries(ambientWaypoints)) {
      const home = waypoints[0];
      map.set(id, {
        x: home.x,
        y: home.y,
        phase: 'paused',
        seated: false,
        target: home,
        // Stagger the first move so a room's ambient NPCs don't all set off in lockstep.
        waitUntil: Date.now() + 1000 + Math.random() * 4000,
      });
      initial[id] = { x: home.x, y: home.y, seated: false };
    }
    ambientWanderRef.current = map;
    setAmbientPositions(initial);
  }, [ambientWaypoints]);
  const [dragKnob, setDragKnob] = useState<{ x: number; y: number } | null>(null);
  const [dragOrigin, setDragOrigin] = useState<{ x: number; y: number } | null>(null);
  const [roomViewport, setRoomViewport] = useState({ width: 0, height: 0 });

  function onLayoutRoomOuter(event: LayoutChangeEvent) {
    const { width, height } = event.nativeEvent.layout;
    setRoomViewport({ width, height });
  }
  const dragOriginRef = useRef<{ x: number; y: number } | null>(null);

  useEffect(() => {
    if (building?.recruit) {
      markSeen(building.recruit.templateId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [building?.id]);

  useEffect(() => {
    return () => {
      if (ambientMessageTimeoutRef.current) clearTimeout(ambientMessageTimeoutRef.current);
    };
  }, []);

  useEffect(() => {
    if (!interior || showCounter) return;
    const iv = setInterval(() => {
      const dt = TICK_MS / 1000;
      const direction = directionRef.current;
      if (direction) {
        const prevX = roomPlayerRef.current.x;
        const prevY = roomPlayerRef.current.y;
        const rawX = clamp(roomPlayerRef.current.x + direction.x * ROOM_SPEED * dt, 0, interior.width);
        const rawY = clamp(roomPlayerRef.current.y + direction.y * ROOM_SPEED * dt, 0, interior.height);
        roomPlayerRef.current = slideAroundFurniture(
          roomPlayerRef.current,
          { x: rawX, y: rawY },
          furnitureObstacles,
          interior.walls
        );
        const moved = Math.hypot(roomPlayerRef.current.x - prevX, roomPlayerRef.current.y - prevY);
        strideRef.current += moved;
        const dir = facingFromVector(direction.x, direction.y);
        const frame = Math.floor(strideRef.current / ROOM_UNITS_PER_FRAME);
        setRoomAnim((a) => (a.moving && a.dir === dir && a.frame === frame ? a : { ...a, dir, moving: moved > 0.01, frame }));
        setRoomPlayer(roomPlayerRef.current);

        // Leave by walking back out of the door.
        const entry = interior.entryPosition;
        const p = roomPlayerRef.current;
        if (!doorArmedRef.current && Math.hypot(p.x - entry.x, p.y - entry.y) > DOOR_ARM_DISTANCE) {
          doorArmedRef.current = true;
        }
        const door = interior.furniture.find((f) => f.type === 'door');
        const atExit = interior.exitZone
          ? p.x > interior.exitZone.l && p.x < interior.exitZone.r && p.y > interior.exitZone.t && p.y < interior.exitZone.b
          : !!door && Math.hypot(p.x - door.x, p.y - door.y) < DOOR_EXIT_RADIUS;
        if (doorArmedRef.current && atExit && direction.y > 0.3 && !leavingRef.current) {
          leavingRef.current = true;
          handleLeaveBuilding();
        }
        idleSinceRef.current = Date.now();
      } else {
        setRoomAnim((a) => (a.moving ? { ...a, moving: false } : a));
      }

      // Cheeky follows a little behind and to the side — and if Scally stands still for a bit
      // next to an empty stool, Cheeky hops up onto it.
      {
        const p = roomPlayerRef.current;
        const c = cheekyRef.current ?? { x: p.x - 16, y: p.y + 2 };
        let tx = p.x - 15;
        let ty = p.y + 3;
        if (Date.now() - idleSinceRef.current > 2500) {
          const stool = (interior.props ?? []).find(
            (q) => q.kit === 'stool' && Math.hypot(q.x - p.x, q.y - p.y) < 60
          );
          if (stool) {
            tx = stool.x;
            ty = stool.y - 9;
          }
        }
        const d = Math.hypot(tx - c.x, ty - c.y);
        if (d > 1) {
          const k = Math.min(1, (dt * ROOM_SPEED * 1.05) / d);
          cheekyRef.current = { x: c.x + (tx - c.x) * k, y: c.y + (ty - c.y) * k };
          setRoomCheeky(cheekyRef.current);
        } else if (!cheekyRef.current) {
          cheekyRef.current = c;
          setRoomCheeky(c);
        }
      }

      // Chatter: the nearest townsperson within earshot says something.
      {
        const nowC = Date.now();
        if (chatterRef.current && nowC > chatterRef.current.until) {
          chatterRef.current = null;
          setChatter(null);
        }
        if (!chatterRef.current) {
          const p = roomPlayerRef.current;
          for (const spot of interior.npcSpots) {
            if (spot.id === 'main') continue;
            const live = ambientWanderRef.current.get(spot.id);
            const nx = live ? live.x : spot.x;
            const ny = live ? live.y : spot.y;
            if (Math.hypot(p.x - nx, p.y - ny) > 46) continue;
            if (nowC - (lastChatRef.current[spot.id] ?? 0) < 15000) continue;
            const lines = CHATTER[spot.id] ?? CHATTER.default;
            const c = { id: spot.id, text: lines[Math.floor(Math.random() * lines.length)], until: nowC + 2600 };
            lastChatRef.current[spot.id] = nowC;
            chatterRef.current = c;
            setChatter(c);
            break;
          }
        }
      }

      // Ambient NPCs amble between their home spot and any nearby seating: sit for a while,
      // stand, wander to another chair (or back to their spot), repeat. This is what makes a
      // room feel lived-in rather than a static backdrop with icons pinned to it.
      const now = Date.now();
      let ambientMoved = false;
      // Where everyone else is (and is heading), so nobody shares a seat or walks through anyone.
      const others = (selfId: string) => {
        const list: { x: number; y: number; tx?: number; ty?: number }[] = [];
        for (const spot of interior.npcSpots) {
          if (spot.id === selfId) continue;
          const st = ambientWanderRef.current.get(spot.id);
          if (st) list.push({ x: st.x, y: st.y, tx: st.target.x, ty: st.target.y });
          else list.push({ x: spot.x, y: spot.y });
        }
        // the regulars sat at the bar count too
        (interior.props ?? []).forEach((q) => {
          if (q.kit.startsWith('bar_')) list.push({ x: q.x, y: q.y });
        });
        return list;
      };
      for (const [id, waypoints] of Object.entries(ambientWaypoints)) {
        const state = ambientWanderRef.current.get(id);
        if (!state) continue;
        if (state.phase === 'paused') {
          if (now >= state.waitUntil) {
            // Only pick a spot nobody is standing on, sitting at or already walking to.
            const busy = others(id);
            const free = waypoints.filter(
              (w) =>
                !busy.some(
                  (o) =>
                    Math.hypot(o.x - w.x, o.y - w.y) < NPC_PERSONAL_SPACE ||
                    (o.tx !== undefined && Math.hypot(o.tx - w.x, o.ty! - w.y) < NPC_PERSONAL_SPACE)
                )
            );
            if (!free.length) {
              state.waitUntil = now + 1500;
              continue;
            }
            state.target = free[Math.floor(Math.random() * free.length)];
            state.phase = 'walking';
            state.seated = false;
          }
          continue;
        }
        const dx = state.target.x - state.x;
        const dy = state.target.y - state.y;
        const dist = Math.hypot(dx, dy);
        const step = AMBIENT_WANDER_SPEED * dt;
        if (dist <= step) {
          state.x = state.target.x;
          state.y = state.target.y;
          state.phase = 'paused';
          state.seated = state.target.seat;
          // Seated NPCs linger much longer than ones just pausing mid-room.
          state.waitUntil = now + (state.seated ? 6000 + Math.random() * 9000 : 2000 + Math.random() * 4000);
        } else {
          const nx = state.x + (dx / dist) * step;
          const ny = state.y + (dy / dist) * step;
          // Someone (or Scally) in the way: stop and wait for them to pass, then carry on or
          // pick somewhere else.
          const p = roomPlayerRef.current;
          const blocked =
            others(id).some((o) => {
              const dNow = Math.hypot(o.x - state.x, o.y - state.y);
              const dNext = Math.hypot(o.x - nx, o.y - ny);
              return dNext < NPC_PERSONAL_SPACE && dNext < dNow;
            }) || (Math.hypot(p.x - nx, p.y - ny) < NPC_PERSONAL_SPACE && Math.hypot(p.x - nx, p.y - ny) < Math.hypot(p.x - state.x, p.y - state.y));
          if (blocked) {
            state.phase = 'paused';
            state.seated = false;
            state.waitUntil = now + 700 + Math.random() * 900;
          } else {
            state.x = nx;
            state.y = ny;
          }
        }
        ambientMoved = true;
      }
      if (ambientMoved) {
        const next: Record<string, { x: number; y: number; seated: boolean }> = {};
        ambientWanderRef.current.forEach((s, wid) => {
          next[wid] = { x: s.x, y: s.y, seated: s.seated };
        });
        setAmbientPositions(next);
      }

      let nearest: string | null = null;
      let nearestDist = INTERACT_RADIUS;
      for (const spot of interior.npcSpots) {
        const live = ambientWanderRef.current.get(spot.id);
        const px = live ? live.x : spot.x;
        const py = live ? live.y : spot.y;
        const d = Math.hypot(roomPlayerRef.current.x - px, roomPlayerRef.current.y - py);
        if (d <= nearestDist) {
          nearest = spot.id;
          nearestDist = d;
        }
      }
      setNearbyNpcId(nearest);
      let spot: number | null = null;
      if (!nearest && interior.hotspots) {
        let best = HOTSPOT_RADIUS;
        interior.hotspots.forEach((h, i) => {
          const d = Math.hypot(roomPlayerRef.current.x - h.x, roomPlayerRef.current.y - h.y);
          if (d <= (h.r ?? best) && d <= best) {
            spot = i;
            best = d;
          }
        });
      }
      setNearbyHotspot(spot);
    }, TICK_MS);
    return () => clearInterval(iv);
  }, [interior, showCounter, ambientWaypoints, furnitureObstacles]);

  const panGesture = Gesture.Pan()
    .minDistance(0)
    .shouldCancelWhenOutside(false)
    .onBegin((e) => {
      dragOriginRef.current = { x: e.x, y: e.y };
      setDragOrigin({ x: e.x, y: e.y });
      setDragKnob({ x: e.x, y: e.y });
    })
    .onUpdate((e) => {
      const dist = Math.hypot(e.translationX, e.translationY);
      if (dist > DEADZONE) {
        const clampedDist = Math.min(dist, MAX_DRAG);
        directionRef.current = {
          x: (e.translationX / dist) * (clampedDist / MAX_DRAG),
          y: (e.translationY / dist) * (clampedDist / MAX_DRAG),
        };
      } else {
        directionRef.current = null;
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
      directionRef.current = null;
      dragOriginRef.current = null;
      setDragOrigin(null);
      setDragKnob(null);
    });

  if (!building || !interior) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.centered}>
          <Text style={styles.dialogue}>There's nobody here.</Text>
          <Pressable style={styles.leaveButton} onPress={() => navigation.goBack()}>
            <Text style={styles.leaveButtonText}>Leave</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    );
  }

  const buildingId = building.id;
  // Real backdrop art for this building's interior — a specific documented match where one exists,
  // else the closest scene for its BuildingType (see buildingBackgrounds.ts). Replaces the flat
  // INTERIOR_COLORS/FLOOR_COLORS fill both views used before this wiring pass.
  const backgroundSource = backgroundForBuilding(buildingId, building.type);
  const recruit = building.recruit;
  const template = recruit ? CREW_TEMPLATES[recruit.templateId] : null;
  const alreadyHired = hiredBuildingIds.includes(buildingId);
  const canAffordRecruit = !!recruit && gold >= recruit.cost;
  const shopItems = building.itemsForSale ?? [];
  const treasureItems = building.treasuresForSale ?? [];
  const stealResource = building.stealResourceId ? RESOURCES[building.stealResourceId] : null;
  const stealReadyAt = theftCooldowns[buildingId] ?? 0;
  const stealReady = Date.now() >= stealReadyAt;

  function handleHire() {
    if (!recruit) return;
    const result = hireFromBuilding(buildingId, recruit.templateId, recruit.level, recruit.cost);
    if (result.success) setSentToQuarters(!result.boardedShip);
  }

  function handleSteal() {
    const result = stealFromShop(buildingId);
    if (result.success && result.amount !== undefined) {
      setTheftResult({ caught: result.caught, amount: result.amount });
    }
  }

  function showAmbientMessage(message: string) {
    setAmbientMessage(message);
    if (ambientMessageTimeoutRef.current) clearTimeout(ambientMessageTimeoutRef.current);
    ambientMessageTimeoutRef.current = setTimeout(() => setAmbientMessage(null), 2500);
  }

  function handleTalk() {
    if (!nearbyNpcId) return;
    setWaveStart(Date.now());
    if (nearbyNpcId === 'main') {
      setShowCounter(true);
      return;
    }
    const ambient = AMBIENT_NPCS[nearbyNpcId];
    if (ambient) {
      showAmbientMessage(`${ambient.name}: "${ambient.flavor}"`);
      return;
    }
    setCurrentSideQuest(nearbyNpcId);
    navigation.navigate('SideQuest');
  }

  function handleLeaveBuilding() {
    setCurrentBuilding(null);
    navigation.goBack();
  }

  const nearbyPatronQuest = nearbyNpcId ? patronQuests.find((q) => q.id === nearbyNpcId) : undefined;
  const nearbyAmbient = nearbyNpcId ? AMBIENT_NPCS[nearbyNpcId] : undefined;
  const nearbyLabel =
    nearbyNpcId === 'main' ? building.npcName : nearbyPatronQuest?.npcName ?? nearbyAmbient?.name ?? '';

  if (showCounter) {
    return (
      <SafeAreaView style={styles.safeArea} edges={['top']}>
        <Image source={backgroundSource} style={StyleSheet.absoluteFill} resizeMode="cover" />
        {/* Dark scrim over the art so the plain header text and any card without its own
            translucent backing (the item/recruit cards already carry rgba(0,0,0,...) fills of
            their own and read fine without help) stay legible over a busy background. */}
        <View style={[StyleSheet.absoluteFill, styles.counterScrim]} />
        <ScrollView contentContainerStyle={styles.scrollContent}>
          <View style={styles.header}>
            <Text style={styles.buildingEmoji}>{building.npcEmoji}</Text>
            <Text style={styles.buildingName}>{building.npcName}</Text>
          </View>

          <View style={styles.npcCard}>
            <Text style={styles.dialogue}>"{building.dialogue}"</Text>
          </View>

          {recruit && template && (
            <>
              <View style={styles.recruitCard}>
                <Text style={styles.recruitEmoji}>{template.emoji}</Text>
                <View style={{ flex: 1 }}>
                  <Text style={styles.recruitName}>
                    {template.name} · Lv.{recruit.level}
                  </Text>
                  <Text style={styles.recruitSubtext}>
                    {template.specialty} · {template.rarity}
                  </Text>
                </View>
              </View>

              {alreadyHired ? (
                <View style={styles.hiredBanner}>
                  <Text style={styles.hiredBannerText}>
                    {sentToQuarters
                      ? 'Signed on, but your ship is full — waiting in the Crew Quarters.'
                      : 'Already signed on with your crew.'}
                  </Text>
                </View>
              ) : (
                <Pressable
                  style={[styles.hireButton, !canAffordRecruit && styles.disabledButton]}
                  onPress={handleHire}
                  disabled={!canAffordRecruit}
                >
                  <Text style={styles.hireButtonText}>
                    Hire for {recruit.cost} gold {!canAffordRecruit && '(not enough gold)'}
                  </Text>
                </Pressable>
              )}
            </>
          )}

          {shopItems.length > 0 && (
            <View style={styles.shopSection}>
              <Text style={styles.shopHeading}>General Store</Text>
              {shopItems.map((itemId) => {
                const item = ITEMS[itemId];
                const owned = inventory[itemId] ?? 0;
                const canAfford = gold >= item.price;
                return (
                  <View key={itemId} style={styles.itemRow}>
                    <Text style={styles.itemEmoji}>{item.emoji}</Text>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.itemName}>
                        {item.name} {owned > 0 && `(owned ${owned})`}
                      </Text>
                      <Text style={styles.itemDescription}>{item.description}</Text>
                    </View>
                    <Pressable
                      style={[styles.buyButton, !canAfford && styles.disabledButton]}
                      onPress={() => buyItem(itemId, item.price)}
                      disabled={!canAfford}
                    >
                      <Text style={styles.buyButtonText}>{item.price}g</Text>
                    </Pressable>
                  </View>
                );
              })}
            </View>
          )}

          {treasureItems.length > 0 && (
            <View style={styles.shopSection}>
              <Text style={styles.shopHeading}>Treasure</Text>
              {treasureItems.map((treasureId) => {
                const treasure = TREASURES[treasureId];
                const found = foundTreasureIds.includes(treasureId);
                const price = treasure.price ?? 0;
                const canAffordTreasure = gold >= price;
                return (
                  <View key={treasureId} style={styles.itemRow}>
                    <Text style={styles.itemEmoji}>{treasure.emoji}</Text>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.itemName}>{treasure.name}</Text>
                      <Text style={styles.itemDescription}>{treasure.flavor}</Text>
                    </View>
                    {found ? (
                      <Text style={styles.buyButtonText}>✓ Found</Text>
                    ) : (
                      <Pressable
                        style={[styles.buyButton, !canAffordTreasure && styles.disabledButton]}
                        onPress={() => buyTreasure(treasureId, price)}
                        disabled={!canAffordTreasure}
                      >
                        <Text style={styles.buyButtonText}>{price}g</Text>
                      </Pressable>
                    )}
                  </View>
                );
              })}
            </View>
          )}

          {building.buysResources && (
            <View style={styles.shopSection}>
              <Text style={styles.shopHeading}>Craft</Text>
              {CRAFTING_RECIPES.map((recipe) => {
                const item = ITEMS[recipe.itemId];
                const resource = RESOURCES[recipe.resourceId];
                const owned = resources[recipe.resourceId] ?? 0;
                const canCraft = owned >= recipe.resourceCost;
                return (
                  <View key={recipe.itemId} style={styles.itemRow}>
                    <Text style={styles.itemEmoji}>{item.emoji}</Text>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.itemName}>{item.name}</Text>
                      <Text style={styles.itemDescription}>
                        Needs {recipe.resourceCost} {resource.emoji} {resource.name} (have {owned})
                      </Text>
                    </View>
                    <Pressable
                      style={[styles.buyButton, !canCraft && styles.disabledButton]}
                      onPress={() => craftItem(recipe.itemId)}
                      disabled={!canCraft}
                    >
                      <Text style={styles.buyButtonText}>Craft</Text>
                    </Pressable>
                  </View>
                );
              })}
            </View>
          )}

          {building.buysResources && (
            <View style={styles.shopSection}>
              <Text style={styles.shopHeading}>Sell Resources</Text>
              {RESOURCE_LIST.map((resource) => {
                const owned = resources[resource.id] ?? 0;
                return (
                  <View key={resource.id} style={styles.itemRow}>
                    <Text style={styles.itemEmoji}>{resource.emoji}</Text>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.itemName}>{resource.name}</Text>
                      <Text style={styles.itemDescription}>
                        {owned} owned · {resource.sellPrice}g each
                      </Text>
                    </View>
                    <Pressable
                      style={[styles.buyButton, owned === 0 && styles.disabledButton]}
                      onPress={() => sellResource(resource.id, owned)}
                      disabled={owned === 0}
                    >
                      <Text style={styles.buyButtonText}>Sell All</Text>
                    </Pressable>
                  </View>
                );
              })}
            </View>
          )}

          {building.sellsUpgrades && (
            <View style={styles.shopSection}>
              <Text style={styles.shopHeading}>Ship Upgrades</Text>
              {SHIP_UPGRADES.map((upgrade) => {
                const owned = shipUpgrades.includes(upgrade.id);
                const resource = RESOURCES[upgrade.resourceId];
                const resourceOwned = resources[upgrade.resourceId] ?? 0;
                const canAfford = gold >= upgrade.goldCost && resourceOwned >= upgrade.resourceCost;
                return (
                  <View key={upgrade.id} style={styles.itemRow}>
                    <Text style={styles.itemEmoji}>{upgrade.emoji}</Text>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.itemName}>{upgrade.name} {owned && '(owned)'}</Text>
                      <Text style={styles.itemDescription}>{upgrade.description}</Text>
                      {!owned && (
                        <Text style={styles.itemDescription}>
                          {upgrade.goldCost}g + {upgrade.resourceCost} {resource.emoji} {resource.name} (have{' '}
                          {resourceOwned})
                        </Text>
                      )}
                    </View>
                    {!owned && (
                      <Pressable
                        style={[styles.buyButton, !canAfford && styles.disabledButton]}
                        onPress={() => buyShipUpgrade(upgrade.id)}
                        disabled={!canAfford}
                      >
                        <Text style={styles.buyButtonText}>Buy</Text>
                      </Pressable>
                    )}
                  </View>
                );
              })}
            </View>
          )}

          {stealResource && (
            <View style={styles.shopSection}>
              <Text style={styles.shopHeading}>Take Your Chances</Text>
              {theftResult && (
                <View style={theftResult.caught ? styles.caughtBanner : styles.cleanBanner}>
                  <Text style={styles.theftBannerText}>
                    {theftResult.caught
                      ? `Caught red-handed! Got away with ${theftResult.amount} ${stealResource.name}, but word's spreading.`
                      : `Clean grab — ${theftResult.amount} ${stealResource.name}, no one the wiser. Probably.`}
                  </Text>
                </View>
              )}
              <View style={styles.itemRow}>
                <Text style={styles.itemEmoji}>{stealResource.emoji}</Text>
                <View style={{ flex: 1 }}>
                  <Text style={styles.itemName}>Steal {stealResource.name}</Text>
                  <Text style={styles.itemDescription}>
                    Free, but raises heat — more if you're caught. {!stealReady && 'Watched too closely right now.'}
                  </Text>
                </View>
                <Pressable
                  style={[styles.stealButton, !stealReady && styles.disabledButton]}
                  onPress={handleSteal}
                  disabled={!stealReady}
                >
                  <Text style={styles.buyButtonText}>Steal</Text>
                </Pressable>
              </View>
            </View>
          )}
        </ScrollView>

        <View style={styles.footer}>
          <Pressable style={styles.leaveButton} onPress={() => setShowCounter(false)}>
            <Text style={styles.leaveButtonText}>Back</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    );
  }

  // The angled painterly perspective the backdrop art is heading toward needs real depth, not
  // "player always on top": someone standing further back in a room has to render behind a
  // counter or table the player is stood in front of, and vice versa. Flat/wall-set decor (a rug
  // on the floor, a door or window/fireplace prop set into the wall) has no depth of its own and
  // always stays beneath everything; every piece of furniture with real height, every NPC, and
  // the player are collected here and drawn back-to-front by y position instead.
  const backgroundFurnitureNodes: React.ReactNode[] = [];
  const depthSortedEntities: { key: string; y: number; node: React.ReactNode }[] = [];

  // A painted room already shows its furniture: the list is collision and seating data only.
  (interior.backdrop ? [] : interior.furniture).forEach((item, i) => {
    if (item.type === 'rug' || item.type === 'door' || item.type === 'prop') {
      backgroundFurnitureNodes.push(
        <React.Fragment key={`bg-${i}`}>{renderFurniture(item, i)}</React.Fragment>
      );
    } else {
      depthSortedEntities.push({ key: `furniture-${i}`, y: item.y, node: renderFurniture(item, i) });
    }
  });

  interior.npcSpots.forEach((spot) => {
    const isMain = spot.id === 'main';
    const patronQuest = !isMain ? patronQuests.find((q) => q.id === spot.id) : undefined;
    const ambient = !isMain && !patronQuest ? AMBIENT_NPCS[spot.id] : undefined;
    const emoji = isMain ? building.npcEmoji : patronQuest?.npcEmoji ?? ambient?.emoji ?? '👤';
    const hasOpenQuest = !!patronQuest && !completedQuestIds.includes(patronQuest.id);
    // Ambient NPCs report their live wandered position; everyone else stays pinned to their
    // authored floor-plan spot.
    const live = ambientPositions[spot.id];
    const x = live?.x ?? spot.x;
    const y = live?.y ?? spot.y;
    const seated = live?.seated ?? false;
    const sprite = NPC_SPRITES[isMain ? `${building.id}:main` : spot.id];
    if (sprite) {
      // Painted character: drawn the same height as Scally, feet on the spot. While walking
      // between spots they play their side-view walk cycle, flipped to face the way they go.
      const wander = ambientWanderRef.current.get(spot.id);
      const walking = !!sprite.walk && wander?.phase === 'walking';
      const goingLeft = walking && wander!.target.x < wander!.x;
      const frames = walking ? (goingLeft ? sprite.walkLeft! : sprite.walk!) : null;
      const isSeated = !walking && (spot.seated || seated);
      const facing = spot.seated ? spot.seat ?? 'front' : wander?.target.facing ?? 'front';
      const sideSit = isSeated && facing === 'right' && !!sprite.sitSide;
      const sitting = isSeated && !sideSit && !!sprite.sit;
      const pouring = isMain && nearbyNpcId === 'main' && !walking && !!sprite.pour;
      const src = frames
        ? frames[Math.floor(Date.now() / NPC_WALK_FRAME_MS) % frames.length]
        : sideSit
        ? sprite.sitSide!
        : sitting
        ? sprite.sit!
        : pouring
        ? sprite.pour!
        : sprite.src;
      const h = ROOM_SCALLY_H * 0.95 * (frames ? sprite.walkScale ?? 1 : sitting || sideSit ? 0.8 : 1);
      const w =
        h *
        (frames
          ? sprite.walkAspect ?? sprite.aspect
          : sideSit
          ? sprite.sitSideAspect ?? sprite.aspect
          : sitting
          ? sprite.sitAspect ?? sprite.aspect
          : pouring
          ? sprite.pourAspect ?? sprite.aspect
          : sprite.aspect);
      const chat = chatter && chatter.id === spot.id ? chatter.text : null;
      depthSortedEntities.push({
        key: spot.id,
        y,
        node: (
          <View style={{ position: 'absolute', left: x - w / 2, top: y - h, width: w, height: h }}>
            <Image source={src} resizeMode="contain" style={{ width: w, height: h }} />
            {chat && (
              <View pointerEvents="none" style={[styles.chatBubble, { left: w / 2 - 45, top: -16 }]}>
                <Text style={styles.chatBubbleText}>{chat}</Text>
              </View>
            )}
            {hasOpenQuest && (
              <Image
                source={ICON_EXCLAIM}
                resizeMode="contain"
                style={{ position: 'absolute', top: -14, left: w / 2 - 6, width: 12, height: 14 }}
              />
            )}
          </View>
        ),
      });
      return;
    }
    depthSortedEntities.push({
      key: spot.id,
      y,
      node: (
        <View
          style={[
            styles.npcToken,
            { left: x - NPC_SIZE / 2, top: y - NPC_SIZE / 2 },
            seated && styles.npcTokenSeated,
          ]}
        >
          {hasOpenQuest && (
            <Image source={ICON_EXCLAIM} resizeMode="contain" style={styles.questIndicator} />
          )}
          <Text style={styles.npcTokenEmoji}>{emoji}</Text>
        </View>
      ),
    });
  });

  if (roomCheeky) {
    const hopDir: 'e' | 'w' | 's' | 'n' =
      roomAnim.dir === 'n' ? 'n' : roomAnim.dir === 's' ? 's' : roomAnim.dir.includes('w') ? 'w' : roomAnim.dir.includes('e') ? 'e' : 's';
    const cheekySrc = roomAnim.moving
      ? CHEEKY_HOP[hopDir][roomAnim.frame % CHEEKY_HOP[hopDir].length]
      : CHEEKY_IDLE[roomAnim.idle % CHEEKY_IDLE.length];
    const onStool = (interior.props ?? []).some(
      (q) => q.kit === 'stool' && Math.abs(q.x - roomCheeky.x) < 1.5 && Math.abs(q.y - 9 - roomCheeky.y) < 1.5
    );
    depthSortedEntities.push({
      key: 'cheeky',
      y: onStool ? roomCheeky.y + 12 : roomCheeky.y,
      node: (
        <Image
          source={cheekySrc}
          resizeMode="contain"
          style={{
            position: 'absolute',
            left: roomCheeky.x - ROOM_CHEEKY / 2,
            top: roomCheeky.y - ROOM_CHEEKY * 0.9,
            width: ROOM_CHEEKY,
            height: ROOM_CHEEKY,
          }}
        />
      ),
    });
  }

  // Kit furniture: each piece sorts by its bottom edge (minus its baked shadow) like a character.
  (interior.props ?? []).forEach((p, i) => {
    const k = ROOM_KIT[p.kit];
    if (!k) return;
    depthSortedEntities.push({
      key: `prop-${i}`,
      y: p.y - 4,
      node: (
        <Image
          source={k.src}
          resizeMode="stretch"
          style={{
            position: 'absolute',
            left: p.x - k.w / 2,
            top: p.y - k.h,
            width: k.w,
            height: k.h,
            transform: p.flip ? [{ scaleX: -1 }] : undefined,
          }}
        />
      ),
    });
  });

  // Painted-room cut-outs (bar counter, table tops) drawn over whoever stands behind them.
  if (interior.backdrop) {
    (interior.foreground ?? []).forEach((f, i) => {
      depthSortedEntities.push({
        key: `fg-${i}`,
        y: f.b,
        node: (
          <View
            pointerEvents="none"
            style={{ position: 'absolute', left: f.l, top: f.t, width: f.r - f.l, height: f.b - f.t, overflow: 'hidden' }}
          >
            <Image
              source={interior.backdrop!}
              resizeMode="stretch"
              style={{ position: 'absolute', left: -f.l, top: -f.t, width: interior.width, height: interior.height }}
            />
          </View>
        ),
      });
    });
  }

  const waveFrame = waveStart !== null ? Math.floor((Date.now() - waveStart) / WAVE_FRAME_MS) : -1;
  const waving = waveFrame >= 0 && waveFrame < WAVE_FRAMES.length && !roomAnim.moving;
  depthSortedEntities.push({
    key: 'player',
    y: roomPlayer.y,
    node: (
      <Image
        source={waving ? WAVE_FRAMES[waveFrame] : scallySpriteSource(roomAnim.dir, roomAnim.moving, roomAnim.frame, roomAnim.idle)}
        resizeMode="contain"
        style={{
          position: 'absolute',
          left: roomPlayer.x - ROOM_SCALLY_W / 2,
          top: roomPlayer.y - ROOM_SCALLY_H * 0.92,
          width: ROOM_SCALLY_W,
          height: ROOM_SCALLY_H,
        }}
      />
    ),
  });

  // Array.prototype.sort is stable since ES2019 (Hermes included), so entities pushed with equal
  // y keep the fixed order they were pushed in above — furniture, then NPCs, then the player —
  // which is the more forgiving default for an exact tie.
  depthSortedEntities.sort((a, b) => a.y - b.y);

  // Zoom in at least INTERIOR_ZOOM, and further if needed so the room always fills the screen
  // (no empty bands above and below a short room on a tall phone).
  const entryEase = 1 - Math.pow(1 - entryT, 3);
  const roomZoom =
    Math.max(INTERIOR_ZOOM, roomViewport.width / interior.width, roomViewport.height / interior.height) *
    (1 + ENTRY_ZOOM_BOOST * (1 - entryEase));
  const cameraX = clampCameraAxis(roomPlayer.x, interior.width, roomViewport.width, roomZoom);
  const cameraY = clampCameraAxis(roomPlayer.y, interior.height, roomViewport.height, roomZoom);

  return (
    <SafeAreaView style={styles.safeArea} edges={['top']}>
      <GestureDetector gesture={panGesture}>
        <View style={styles.roomOuter} onLayout={onLayoutRoomOuter}>
          {roomViewport.width > 0 && (
          <View
            style={[
              styles.room,
              {
                width: interior.width,
                height: interior.height,
                backgroundColor: FLOOR_COLORS[building.type],
                // Same camera math as the outdoor map's own world transform: center the player on
                // screen, then zoom in around them — the room is bigger on screen than the viewport
                // once INTERIOR_ZOOM > 1, so only part of it is visible at once and you have to
                // actually walk around to see the rest, instead of the whole floor plan fitting on
                // screen at a glance.
                transform: [
                  {
                    translateX:
                      roomViewport.width / 2 -
                      interior.width / 2 +
                      roomZoom * (interior.width / 2 - cameraX),
                  },
                  {
                    translateY:
                      roomViewport.height / 2 -
                      interior.height / 2 +
                      roomZoom * (interior.height / 2 - cameraY),
                  },
                  { scale: roomZoom },
                ],
              },
            ]}
          >
            {interior.backdrop ? (
              <Image
                source={interior.backdrop}
                style={{ position: 'absolute', left: 0, top: 0, width: interior.width, height: interior.height }}
                resizeMode="stretch"
              />
            ) : (
              <Image source={backgroundSource} style={StyleSheet.absoluteFill} resizeMode="cover" />
            )}

            {backgroundFurnitureNodes}

            {depthSortedEntities.map((entity) => (
              <React.Fragment key={entity.key}>{entity.node}</React.Fragment>
            ))}

            {interior.backdrop &&
              (interior.bobs ?? []).map((b, i) => {
                const up = Math.floor(flickerT / 140) % 22 < 2 ? -1.2 : 0;
                return (
                  <View
                    key={`bob-${i}`}
                    pointerEvents="none"
                    style={{ position: 'absolute', left: b.l, top: b.t + up, width: b.r - b.l, height: b.b - b.t, overflow: 'hidden' }}
                  >
                    <Image
                      source={interior.backdrop!}
                      resizeMode="stretch"
                      style={{ position: 'absolute', left: -b.l, top: -b.t, width: interior.width, height: interior.height }}
                    />
                  </View>
                );
              })}

            {(interior.lights ?? []).map((l, i) => {
              const f = 0.1 + 0.05 * Math.sin(flickerT / 90 + i * 1.7) + 0.03 * Math.sin(flickerT / 37 + i);
              return (
                <View
                  key={`light-${i}`}
                  pointerEvents="none"
                  style={{
                    position: 'absolute',
                    left: l.x - l.r,
                    top: l.y - l.r,
                    width: l.r * 2,
                    height: l.r * 2,
                    borderRadius: l.r,
                    backgroundColor: `rgba(255,170,70,${f.toFixed(3)})`,
                  }}
                />
              );
            })}
          </View>
          )}

          {dragOrigin && (
            <View
              pointerEvents="none"
              style={[styles.joystickBase, { left: dragOrigin.x - 35, top: dragOrigin.y - 35 }]}
            />
          )}
          {dragKnob && (
            <View
              pointerEvents="none"
              style={[styles.joystickKnob, { left: dragKnob.x - 16, top: dragKnob.y - 16 }]}
            />
          )}
        </View>
      </GestureDetector>

      {ambientMessage && (
        <View style={[styles.ambientToast, styles.roomOverlayBottom, { bottom: insets.bottom + 24 }]}>
          <Text style={styles.ambientToastText}>{ambientMessage}</Text>
        </View>
      )}

      {(currentBuildingId === 'tortuga_distillery' || currentBuildingId === 'tortuga_sugar_mill') && (
        <Pressable
          style={[styles.distilButton, { top: insets.top + 64 }, (resources.sugarcane ?? 0) < 3 && { opacity: 0.55 }]}
          onPress={() =>
            showAmbientMessage(
              convertResource('sugarcane', 3, 'rum', 1)
                ? '🥃 Three bundles of cane, one barrel of rum. The Distillery thanks you.'
                : `You need 3 🎋 sugarcane to make rum — you have ${resources.sugarcane ?? 0}.`
            )
          }
        >
          <Text style={styles.talkButtonText}>Distil 3 🎋 → 1 🥃</Text>
          <Text style={styles.distilHave}>
            🎋 {resources.sugarcane ?? 0} · 🥃 {resources.rum ?? 0}
          </Text>
        </Pressable>
      )}

      {!nearbyNpcId && nearbyHotspot !== null && interior.hotspots?.[nearbyHotspot] && !ambientMessage && (
        <Pressable
          style={[styles.talkButton, styles.roomOverlayBottom, { bottom: insets.bottom + 24 }]}
          onPress={() => showAmbientMessage(interior.hotspots![nearbyHotspot].text)}
        >
          <Text style={styles.talkButtonText}>🔍 Look at the {interior.hotspots[nearbyHotspot].label}</Text>
        </Pressable>
      )}

      {nearbyNpcId && !ambientMessage && (
        <Pressable style={[styles.talkButton, styles.roomOverlayBottom, { bottom: insets.bottom + 24 }]} onPress={handleTalk}>
          <Image source={ICON_SPEECH} resizeMode="contain" style={styles.talkButtonIcon} />
          <Text style={styles.talkButtonText}>Talk to {nearbyLabel}</Text>
        </Pressable>
      )}

      {showRoomName && (
        <View style={[styles.roomNameBanner, { top: insets.top + 12 }]} pointerEvents="none">
          <Text style={styles.roomNameText}>
            {building.emoji} {building.name}
          </Text>
        </View>
      )}

      <Pressable style={[styles.roomLeavePill, { top: insets.top + 12 }]} onPress={handleLeaveBuilding} hitSlop={8}>
        <Text style={styles.roomLeavePillText}>⬅ Leave</Text>
      </Pressable>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  centered: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 12 },
  scrollContent: { paddingBottom: 12 },
  // Sits between the counter view's background Image and its content. Tuned dark enough that the
  // plain header text and the dialogue quote (neither has a translucent card of its own) stay
  // legible over a busy scene, but light enough that the art underneath still reads as art.
  counterScrim: { backgroundColor: 'rgba(0,0,0,0.32)' },
  header: { alignItems: 'center', paddingTop: 24, paddingBottom: 12 },
  buildingEmoji: { fontSize: 40 },
  buildingName: { color: '#f4e9cd', fontSize: 18, fontWeight: '700', marginTop: 4 },
  roomOuter: {
    flex: 1,
    overflow: 'hidden',
    backgroundColor: '#120b06',
  },
  room: {
    position: 'absolute',
    borderRadius: 12,
    borderWidth: 3,
    borderColor: 'rgba(0,0,0,0.35)',
    overflow: 'hidden',
  },
  counter: {
    position: 'absolute',
    backgroundColor: '#3d2a18',
    borderRadius: 6,
    borderWidth: 2,
    borderColor: '#6b4a2a',
  },
  table: {
    position: 'absolute',
    width: 52,
    height: 52,
    borderRadius: 26,
    backgroundColor: '#6b4a2a',
    borderWidth: 2,
    borderColor: '#3d2a18',
  },
  stool: {
    position: 'absolute',
    width: 20,
    height: 20,
    borderRadius: 10,
    backgroundColor: '#8a6b3a',
    borderWidth: 1,
    borderColor: '#3d2a18',
  },
  barrel: {
    position: 'absolute',
    width: 24,
    height: 24,
    borderRadius: 6,
    backgroundColor: '#5c3a20',
    borderWidth: 2,
    borderColor: '#2e1d10',
  },
  shelf: {
    position: 'absolute',
    width: 60,
    height: 20,
    borderRadius: 4,
    backgroundColor: '#3d2a18',
    borderWidth: 2,
    borderColor: '#6b4a2a',
  },
  rug: {
    position: 'absolute',
    width: 150,
    height: 100,
    borderRadius: 16,
    backgroundColor: 'rgba(122, 31, 31, 0.35)',
  },
  chairEmoji: {
    position: 'absolute',
    fontSize: 20,
  },
  doorEmoji: {
    position: 'absolute',
    opacity: 0.9,
  },
  propEmoji: {
    position: 'absolute',
  },
  npcToken: {
    position: 'absolute',
    width: NPC_SIZE,
    height: NPC_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
  },
  npcTokenEmoji: { fontSize: 28 },
  // Small settle-down cue for a seated ambient NPC — no dedicated seated sprite exists yet, so a
  // slight drop and shrink is what reads as "sitting" until real seated art replaces the emoji.
  npcTokenSeated: { transform: [{ translateY: 5 }, { scale: 0.9 }] },
  questIndicator: {
    position: 'absolute',
    top: -16,
    left: NPC_SIZE / 2 - 8,
    width: 16,
    height: 16,
  },
  roomPlayer: {
    position: 'absolute',
    width: PLAYER_SIZE,
    height: PLAYER_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
  },
  roomPlayerEmoji: { fontSize: 22 },
  joystickBase: {
    position: 'absolute',
    width: 70,
    height: 70,
    borderRadius: 35,
    backgroundColor: 'rgba(244, 233, 205, 0.15)',
    borderWidth: 2,
    borderColor: 'rgba(244, 233, 205, 0.4)',
  },
  joystickKnob: {
    position: 'absolute',
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: 'rgba(255, 209, 102, 0.85)',
  },
  talkButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    alignSelf: 'center',
    backgroundColor: '#ffd166',
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderRadius: 10,
    marginBottom: 8,
  },
  talkButtonIcon: { width: 20, height: 20 },
  distilButton: {
    position: 'absolute',
    right: 12,
    backgroundColor: '#ffd166',
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 10,
    alignItems: 'center',
  },
  distilHave: { color: '#0b3d5c', fontSize: 11, fontWeight: '700', marginTop: 2 },
  talkButtonText: { color: '#0b3d5c', fontWeight: '800', fontSize: 14 },
  ambientToast: {
    alignSelf: 'center',
    backgroundColor: 'rgba(6, 35, 49, 0.92)',
    borderWidth: 1,
    borderColor: '#ffd166',
    borderRadius: 10,
    paddingHorizontal: 16,
    paddingVertical: 10,
    marginBottom: 8,
    maxWidth: '85%',
  },
  ambientToastText: { color: '#f4e9cd', fontSize: 13, fontStyle: 'italic', textAlign: 'center' },
  npcCard: {
    backgroundColor: 'rgba(0,0,0,0.25)',
    marginHorizontal: 20,
    borderRadius: 16,
    padding: 20,
    alignItems: 'center',
    marginTop: 12,
  },
  dialogue: {
    color: '#f4e9cd',
    fontStyle: 'italic',
    textAlign: 'center',
    marginTop: 10,
    fontSize: 14,
    lineHeight: 20,
  },
  recruitCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    backgroundColor: 'rgba(0,0,0,0.2)',
    marginHorizontal: 20,
    marginTop: 16,
    borderRadius: 12,
    padding: 14,
  },
  recruitEmoji: { fontSize: 40 },
  recruitName: { color: '#f4e9cd', fontWeight: '700', fontSize: 15 },
  recruitSubtext: { color: '#cfe3ee', fontSize: 12, marginTop: 2 },
  hireButton: {
    backgroundColor: '#2c7a4b',
    marginHorizontal: 20,
    marginTop: 12,
    paddingVertical: 14,
    borderRadius: 10,
    alignItems: 'center',
  },
  disabledButton: { backgroundColor: '#4a4a4a' },
  hireButtonText: { color: '#f4e9cd', fontWeight: '700', fontSize: 15 },
  hiredBanner: {
    backgroundColor: 'rgba(0,0,0,0.25)',
    marginHorizontal: 20,
    marginTop: 12,
    paddingVertical: 14,
    borderRadius: 10,
    alignItems: 'center',
  },
  hiredBannerText: { color: '#ffd166', fontWeight: '700' },
  shopSection: {
    marginHorizontal: 20,
    marginTop: 20,
  },
  shopHeading: {
    color: '#ffd166',
    fontWeight: '800',
    fontSize: 15,
    marginBottom: 8,
  },
  itemRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: 'rgba(0,0,0,0.2)',
    borderRadius: 12,
    padding: 12,
    marginBottom: 8,
  },
  itemEmoji: { fontSize: 30 },
  itemName: { color: '#f4e9cd', fontWeight: '700', fontSize: 14 },
  itemDescription: { color: '#cfe3ee', fontSize: 11, marginTop: 2 },
  buyButton: {
    backgroundColor: '#8a5a2b',
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 8,
  },
  buyButtonText: { color: '#f4e9cd', fontWeight: '700' },
  stealButton: {
    backgroundColor: '#7a1f1f',
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 8,
  },
  caughtBanner: {
    backgroundColor: 'rgba(122, 31, 31, 0.35)',
    borderWidth: 1,
    borderColor: '#e53935',
    borderRadius: 10,
    padding: 10,
    marginBottom: 8,
  },
  cleanBanner: {
    backgroundColor: 'rgba(76, 175, 80, 0.15)',
    borderWidth: 1,
    borderColor: '#4caf50',
    borderRadius: 10,
    padding: 10,
    marginBottom: 8,
  },
  theftBannerText: { color: '#f4e9cd', fontSize: 12, fontWeight: '600' },
  footer: { padding: 20, paddingTop: 8 },
  roomNameBanner: {
    position: 'absolute',
    alignSelf: 'center',
    backgroundColor: 'rgba(20,12,6,0.82)',
    borderColor: '#c9a35a',
    borderWidth: 2,
    borderRadius: 10,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  roomNameText: { color: '#f3dca4', fontWeight: '800', fontSize: 18 },
  // Talk button and NPC one-liners float over the bottom of the room instead of taking a strip.
  roomOverlayBottom: { position: 'absolute', marginBottom: 0 },
  chatBubble: {
    position: 'absolute',
    width: 90,
    alignItems: 'center',
  },
  chatBubbleText: {
    backgroundColor: 'rgba(250,240,215,0.95)',
    color: '#2a1a0c',
    fontSize: 5.5,
    fontWeight: '700',
    paddingHorizontal: 3,
    paddingVertical: 1.5,
    borderRadius: 3,
    overflow: 'hidden',
    textAlign: 'center',
  },
  roomLeavePill: {
    position: 'absolute',
    left: 12,
    backgroundColor: 'rgba(20,12,6,0.78)',
    borderColor: '#c9a35a',
    borderWidth: 1.5,
    borderRadius: 18,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  roomLeavePillText: { color: '#f3dca4', fontWeight: '800', fontSize: 14 },
  leaveButton: {
    backgroundColor: '#f4e9cd',
    paddingVertical: 14,
    borderRadius: 10,
    alignItems: 'center',
  },
  leaveButtonText: { color: '#0b3d5c', fontWeight: '800', fontSize: 15 },
});
