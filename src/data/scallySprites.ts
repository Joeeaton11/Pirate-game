// v2 SPRITES (2026-11-16): walk/run/idle in all 8 directions plus wave/celebrate/attack/hurt, made
// from one locked pose per direction animated as AI video and cut to pixel frames on one shared
// 112x128 canvas (tools/sprites/video_to_frames.py). W/SW/NW are mirrors of E/SE/NE. Older notes
// below describe the art this replaced.
// Captain Scally's on-map sprite art. Sliced from the production sprite sheet the user supplied
// (assets/brand/scally_sprite_sheet_source.png, "Scallywags" style guide) into per-frame
// transparent PNGs under assets/sprites/scally/ — see GAME_DESIGN.md for the art-overhaul note.
//
// Walk cycle: real 8-directional art, 3rd-generation source (assets/brand/scally_walk12_source.png,
// "Captain Scally — Walk Animations (8 Directions)" — 12-frame-per-direction sheet with a genuine
// alpha channel), cut 2026-08-22. Replaces the 2nd-generation 6/7-frame cut
// (scally_walk_8dir_source.png) after the user's own hands-on testing caught that cut's real defect:
// every direction's forward-reaching leg was always the same physical leg — the trailing leg never
// took its turn leading, so the stride read as a shuffle rather than a walk ("we don't alternate
// which foot goes forward" / "it's always the furthest foot from us that is first"). Confirmed
// against the raw source art (not the crop) via per-frame boot-blob tracking before recutting —
// see GAME_DESIGN.md for the full write-up and the East-direction pixel evidence.
//
// This sheet's own printed labels ("1"-"12" per direction) undercounted again — measured 13 real
// character columns per direction after a compass-name label plaque (its own extra column), with
// the 13th confirmed a loop-closing duplicate of column 1 (visual + pixel-diff check, both South and
// East). Cut using columns 1-12 only. All directions now share a flat 12-frame count — the first
// time this walk cycle hasn't had uneven per-direction frame counts.
//
// EAST direction only, upgraded again 2026-08-22 (4th-generation source,
// assets/brand/scally_walk_e_v4_source.png) — the 3rd-gen sheet above still failed the same
// leg-alternation defect on East specifically (see GAME_DESIGN.md item 154). This 4th attempt added
// a permanent gold ankle-buckle on the OUTSIDE of both boots per the user's own design idea, giving
// a fixed visual anchor to check whether leg identity actually swaps. Confirmed genuine: the buckle
// sits on the front (forward) boot in frame 1 and the back (trailing) boot in frame 7 — the exact
// halfway point of the 12-frame loop — meaning the two legs actually trade which one leads, the
// thing three straight prior sheets failed to do. Source art was ~2.2x the scale of the other
// directions' sheets; resized down (LANCZOS) to match the other directions' ~117px height after
// cutting. See GAME_DESIGN.md item 155 for the full write-up.
//
// WEST is a horizontal mirror of that fixed East cycle (2026-08-22), not new generated art — a pure
// side-profile walk cycle is symmetric under a left-right flip (same reason every 2D game mirrors
// its side sprites instead of drawing both directions separately), and the buckle detail being on
// the outside of BOTH boots (rather than one asymmetric "marked" boot) means the mirror doesn't
// misplace it onto the wrong foot. Confirmed by direct visual check — no artifacts, hair/bandana
// still trails correctly behind the now-leftward-facing head, leg alternation is preserved exactly
// since only pixels are flipped, frame order is untouched. `s`/`se`/`ne`/`n`/`nw`/`sw` are still on
// the 3rd-gen sheet and still have the unresolved leg-alternation defect — see GAME_DESIGN.md item
// 156 for the mirror write-up and item 155 for the original East fix.

export type FacingDirection = 'n' | 'ne' | 'e' | 'se' | 's' | 'sw' | 'w' | 'nw';
// v3 (2027-01-01): the 3D Scally, rendered and pixelated (tools/char3d). Walk, run and idle below now use
// these; the v2 arrays are kept for reference. Walk/run frames step by distance travelled (see MapScreen).
import { V3_WALK, V3_RUN, V3_IDLE, V3_WAVE, V3_SIT, V3_CHEER, V3_ATTACK, V3_ALL } from './scally3d.generated';
export { V3_SIT, V3_ATTACK, V3_ALL };

/** Every direction now has exactly 12 real frames (see header note) — no more per-direction
 * variance, so this is both the shared upper bound for MapScreen's walk-frame counter and each
 * direction's own real length. */
export const WALK_FRAME_COUNT = 10;

const WALK_SOURCES_V2: Record<FacingDirection, any[]> = {
  s: [
    require('../../assets/sprites/scally/v2/px6/walk_s_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_s_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_s_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_s_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_s_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_s_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_s_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_s_7.png'),
  ],
  se: [
    require('../../assets/sprites/scally/v2/px6/walk_se_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_se_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_se_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_se_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_se_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_se_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_se_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_se_7.png'),
  ],
  e: [
    require('../../assets/sprites/scally/v2/px6/walk_e_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_e_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_e_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_e_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_e_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_e_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_e_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_e_7.png'),
  ],
  ne: [
    require('../../assets/sprites/scally/v2/px6/walk_ne_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_ne_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_ne_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_ne_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_ne_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_ne_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_ne_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_ne_7.png'),
  ],
  n: [
    require('../../assets/sprites/scally/v2/px6/walk_n_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_n_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_n_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_n_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_n_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_n_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_n_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_n_7.png'),
  ],
  nw: [
    require('../../assets/sprites/scally/v2/px6/walk_nw_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_nw_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_nw_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_nw_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_nw_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_nw_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_nw_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_nw_7.png'),
  ],
  w: [
    require('../../assets/sprites/scally/v2/px6/walk_w_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_w_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_w_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_w_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_w_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_w_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_w_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_w_7.png'),
  ],
  sw: [
    require('../../assets/sprites/scally/v2/px6/walk_sw_0.png'),
    require('../../assets/sprites/scally/v2/px6/walk_sw_1.png'),
    require('../../assets/sprites/scally/v2/px6/walk_sw_2.png'),
    require('../../assets/sprites/scally/v2/px6/walk_sw_3.png'),
    require('../../assets/sprites/scally/v2/px6/walk_sw_4.png'),
    require('../../assets/sprites/scally/v2/px6/walk_sw_5.png'),
    require('../../assets/sprites/scally/v2/px6/walk_sw_6.png'),
    require('../../assets/sprites/scally/v2/px6/walk_sw_7.png'),
  ],
};

// Real bug found 2026-08-23 while re-auditing all the idle animations at the user's request: this
// used to be 3 and MapScreen wrapped its breathing-loop counter with `% IDLE_FRAME_COUNT` *before*
// picking a frame from the direction's own array — the exact same "pre-wrap to the wrong number"
// mistake the run-cycle stutter fix (see MapScreen's walk/bounce-sync effect) caught for the run
// cycle, just silent here instead of visibly stuttering. Since south's breathing loop has 7 real
// frames (see IDLE_SOURCES below) but the counter never advanced past 2, south's "upgraded 7-frame
// breathing loop" was silently only ever showing its first 3 frames — more than half the loop never
// played, the whole session it's existed. e/n/w's 3-frame loop happened to match `% 3` exactly, so
// only south was actually broken; the render itself was always correct (it already re-derives
// `% frames.length` per direction — see MapScreen's player-sprite render), the bug was purely in how
// far this counter was allowed to advance before that. Fixed by raising it to the LCM of every real
// idle-frame count this cycle can hit (7 for south, 3 for the cardinals, 1 for the diagonals' static
// hold) so no direction's modulo is ever truncated again, however many frames a future idle upgrade
// adds — this is a wrap bound only, not a "the idle loop has N frames" claim.
export const IDLE_FRAME_COUNT = 8;

// Wired a third time, 2026-08-15 — this time by actually fixing the thing the first two attempts'
// revert notes said was the real blocker instead of retrying the same swap. `isMoving` used to flip
// on every pointer-move update the instant drag distance crossed DEADZONE, with no margin — a slow
// drag or hand tremor hovering right at that line flipped it several times a second. Any real idle
// pose wired on top of that flicker popped Scally between a mid-stride walk frame and a
// feet-together standing frame — a much bigger visual jump than the old "hold walk frame 0"
// approach, and it read as hopping rather than walking. Fixed at the source in MapScreen's pan
// gesture: entering "moving" still fires the instant drag crosses DEADZONE (unchanged — real
// movement itself, driven by `directionRef`, was never the flickery part), but *leaving* moving only
// fires once drag distance drops below a lower `STOP_DEADZONE`, so a value oscillating in the gap
// between the two doesn't toggle animation state at all. With that hysteresis in place, an
// `isMoving` flip is a genuine start/stop, and swapping to a real breathing pose on it stopped
// reading as a hop in testing.
// Real breathing loop only exists for the 4 cardinals — the 8-directional walk sheet didn't
// include a matching idle set, and the original idle cut (from a different, earlier source sheet)
// never covered diagonals either. Diagonals fall back to a held single frame — that direction's own
// first walk frame — rather than forcing a breathing loop that doesn't exist; a static hold reads
// as "standing still facing that way," which is honest, versus reusing a neighboring cardinal's
// idle art, which would visibly snap the pose the instant movement stopped.
//
// South's own breathing loop was upgraded 2026-08-22 from 3 frames (the original cut) to a real
// 7-frame loop cut from a new "Captain Scally — Idle Animations" reference sheet's own "1. IDLE —
// BREATHING" panel — a strict art upgrade, same character/pose family, just a longer, smoother
// cycle. That sheet only drew breathing for the front-facing view, so e/n/w keep their original
// 3-frame art unchanged rather than sitting at a mismatched frame count with no matching art to
// upgrade them to.
const IDLE_SOURCES_V2: Record<FacingDirection, any[]> = {
  s: [
    require('../../assets/sprites/scally/v2/px6/idle_s_0.png'),
    require('../../assets/sprites/scally/v2/px6/idle_s_1.png'),
    require('../../assets/sprites/scally/v2/px6/idle_s_2.png'),
    require('../../assets/sprites/scally/v2/px6/idle_s_3.png'),
    require('../../assets/sprites/scally/v2/px6/idle_s_4.png'),
    require('../../assets/sprites/scally/v2/px6/idle_s_5.png'),
    require('../../assets/sprites/scally/v2/px6/idle_s_6.png'),
    require('../../assets/sprites/scally/v2/px6/idle_s_7.png'),
  ],
  e: [
    require('../../assets/sprites/scally/v2/px6/idle_e_0.png'),
    require('../../assets/sprites/scally/v2/px6/idle_e_1.png'),
    require('../../assets/sprites/scally/v2/px6/idle_e_2.png'),
    require('../../assets/sprites/scally/v2/px6/idle_e_3.png'),
    require('../../assets/sprites/scally/v2/px6/idle_e_4.png'),
    require('../../assets/sprites/scally/v2/px6/idle_e_5.png'),
    require('../../assets/sprites/scally/v2/px6/idle_e_6.png'),
    require('../../assets/sprites/scally/v2/px6/idle_e_7.png'),
  ],
  n: [
    require('../../assets/sprites/scally/v2/px6/idle_n_0.png'),
    require('../../assets/sprites/scally/v2/px6/idle_n_1.png'),
    require('../../assets/sprites/scally/v2/px6/idle_n_2.png'),
    require('../../assets/sprites/scally/v2/px6/idle_n_3.png'),
    require('../../assets/sprites/scally/v2/px6/idle_n_4.png'),
    require('../../assets/sprites/scally/v2/px6/idle_n_5.png'),
    require('../../assets/sprites/scally/v2/px6/idle_n_6.png'),
    require('../../assets/sprites/scally/v2/px6/idle_n_7.png'),
  ],
  w: [
    require('../../assets/sprites/scally/v2/px6/idle_w_0.png'),
    require('../../assets/sprites/scally/v2/px6/idle_w_1.png'),
    require('../../assets/sprites/scally/v2/px6/idle_w_2.png'),
    require('../../assets/sprites/scally/v2/px6/idle_w_3.png'),
    require('../../assets/sprites/scally/v2/px6/idle_w_4.png'),
    require('../../assets/sprites/scally/v2/px6/idle_w_5.png'),
    require('../../assets/sprites/scally/v2/px6/idle_w_6.png'),
    require('../../assets/sprites/scally/v2/px6/idle_w_7.png'),
  ],
  se: [WALK_SOURCES_V2.se[0]],
  ne: [WALK_SOURCES_V2.ne[0]],
  nw: [WALK_SOURCES_V2.nw[0]],
  sw: [WALK_SOURCES_V2.sw[0]],
};

const WALK_SOURCES: Record<FacingDirection, any[]> = V3_WALK;
const IDLE_SOURCES: Record<FacingDirection, any[]> = V3_IDLE;

/** Bust portrait, cut from the same sheet — now wired into the map header (see MapScreen.tsx). */
export const SCALLY_PORTRAIT = require('../../assets/sprites/scally/portrait.png');

/** Which frame image to show for a given facing direction/movement state. Moving cycles through
 * that direction's own walk frames (`frameIndex`, from MapScreen's shared walk-cycle interval —
 * every direction is a flat 12 frames now, see WALK_SOURCES' doc comment); idle cycles that
 * direction's own breathing loop (7 frames for south, 3 for the other cardinals) or holds a single
 * static frame for diagonals (`idleFrameIndex`, from MapScreen's own separate, slower interval —
 * see IDLE_SOURCES' doc comment for the debounce history and the diagonal fallback).
 * `idleFrameIndex` defaults to 0 (a plain standing pose) for any caller that doesn't track it. */
export function scallySpriteSource(
  direction: FacingDirection,
  moving: boolean,
  frameIndex: number,
  idleFrameIndex = 0
) {
  const frames = scallySpriteFrames(direction, moving);
  const index = moving ? frameIndex : idleFrameIndex;
  return frames[index % frames.length];
}

/** Same lookup as `scallySpriteSource` but returns the whole frame array instead of picking one —
 * used by MapScreen to pre-mount every frame of whichever cycle is currently showing (see the
 * "ghosting" fix note on `MapScreen`'s player-sprite render) rather than swapping a single
 * `<Image>`'s source every tick. */
export function scallySpriteFrames(direction: FacingDirection, moving: boolean): any[] {
  return moving ? WALK_SOURCES[direction] : IDLE_SOURCES[direction];
}

// The old `turnFrameFor`/`TurnFrame` mid-pivot system (turn_se/ne/nw/sw.png, a different, earlier
// source sheet's "Turn Frames" panel) was a workaround for the 4-cardinal-only walk cycle having no
// real diagonal art — it flashed a single pivot pose while facingDir crossed between two adjacent
// cardinals. Removed 2026-08-22 now that genuine sustained 8-directional walk art exists (a real
// diagonal walk cycle makes a momentary pivot flash redundant, and the old pivot poses don't line up
// with the new art's diagonal stance anyway). turn_se/ne/nw/sw.png were deleted from
// assets/sprites/scally/ along with the old 4-cardinal walk_down/left/right/up_*.png files they
// were cut alongside — see GAME_DESIGN.md for the write-up.

// --- Emotes ("Animated Idle / Emotes" panel) ---------------------------------------------------
// Re-wired 2026-08-15 (see the IDLE_SOURCES note above for the isMoving-debounce fix that made
// this safe again). Two real narrative triggers (see MapScreen.tsx): VICTORY flashes on a
// quest/Pirate Lord completion, WAVE flashes when a building's enter-prompt appears (greeting the
// door). Both are gated on `!isMoving` and drop out immediately if movement resumes while one is
// showing, so an emote can never freeze a stride the way item 79's first attempt did.
export const EMOTE_WAVE = require('../../assets/sprites/scally/emote_wave.png');
export const EMOTE_VICTORY = require('../../assets/sprites/scally/emote_victory.png');
export const WAVE_ANIMATION_MS = 900;
export const VICTORY_ANIMATION_MS = 1600;

// --- Idle flourishes ("Captain Scally — Idle Animations" reference sheet) ----------------------
// Stand still long enough with no story-moment emote showing and Scally cycles through a little
// flourish rather than holding the same breathing loop forever — the same "idle animation after
// inactivity" trick old-school RPGs use to keep a stationary character from reading as frozen.
//
// Originally (2026-08-15) this pool held 4 single static frames cut from an earlier "Animated
// Idle / Emotes" sheet (a cheer fist-pump, a chin-scratch, a laugh, a seated pose). Replaced
// entirely 2026-08-22 by 9 full multi-frame looping animations cut from a dedicated new reference
// sheet — the old single-pose set is now a strict downgrade of what's available (the sheet even
// includes richer versions of 3 of the same ideas: BORED/BOOT KICK vs. the old think pose,
// SITTING ON BARREL vs. the old sit pose, HAT TIP/GRIN vs. the old cheer pose), so it was removed
// rather than kept alongside — see GAME_DESIGN.md for the write-up. Each entry is now a real frame
// array (7 or 8 frames — this sheet's per-animation counts are genuinely uneven, same lesson as
// every other delivery this session: measured directly off the sheet, not trusted from its own
// printed frame-number labels, which had gaps) instead of one held image, cycled by MapScreen's
// own idle-flourish interval at IDLE_FLOURISH_FRAME_MS per frame while showing.
export interface IdleFlourish {
  key: string;
  frames: any[];
}
export const IDLE_FLOURISHES: IdleFlourish[] = [
  {
    key: 'hat_tip_grin',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_hat_tip_grin_0.png'),
      require('../../assets/sprites/scally/idle_flourish_hat_tip_grin_1.png'),
      require('../../assets/sprites/scally/idle_flourish_hat_tip_grin_2.png'),
      require('../../assets/sprites/scally/idle_flourish_hat_tip_grin_3.png'),
      require('../../assets/sprites/scally/idle_flourish_hat_tip_grin_4.png'),
      require('../../assets/sprites/scally/idle_flourish_hat_tip_grin_5.png'),
      require('../../assets/sprites/scally/idle_flourish_hat_tip_grin_6.png'),
    ],
  },
  {
    key: 'juggling_coins',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_juggling_coins_0.png'),
      require('../../assets/sprites/scally/idle_flourish_juggling_coins_1.png'),
      require('../../assets/sprites/scally/idle_flourish_juggling_coins_2.png'),
      require('../../assets/sprites/scally/idle_flourish_juggling_coins_3.png'),
      require('../../assets/sprites/scally/idle_flourish_juggling_coins_4.png'),
      require('../../assets/sprites/scally/idle_flourish_juggling_coins_5.png'),
      require('../../assets/sprites/scally/idle_flourish_juggling_coins_6.png'),
    ],
  },
  {
    key: 'reading_map',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_reading_map_0.png'),
      require('../../assets/sprites/scally/idle_flourish_reading_map_1.png'),
      require('../../assets/sprites/scally/idle_flourish_reading_map_2.png'),
      require('../../assets/sprites/scally/idle_flourish_reading_map_3.png'),
      require('../../assets/sprites/scally/idle_flourish_reading_map_4.png'),
      require('../../assets/sprites/scally/idle_flourish_reading_map_5.png'),
      require('../../assets/sprites/scally/idle_flourish_reading_map_6.png'),
      require('../../assets/sprites/scally/idle_flourish_reading_map_7.png'),
    ],
  },
  {
    key: 'sitting_barrel',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_sitting_barrel_0.png'),
      require('../../assets/sprites/scally/idle_flourish_sitting_barrel_1.png'),
      require('../../assets/sprites/scally/idle_flourish_sitting_barrel_2.png'),
      require('../../assets/sprites/scally/idle_flourish_sitting_barrel_3.png'),
      require('../../assets/sprites/scally/idle_flourish_sitting_barrel_4.png'),
      require('../../assets/sprites/scally/idle_flourish_sitting_barrel_5.png'),
      require('../../assets/sprites/scally/idle_flourish_sitting_barrel_6.png'),
    ],
  },
  {
    key: 'bored_boot_kick',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_0.png'),
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_1.png'),
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_2.png'),
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_3.png'),
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_4.png'),
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_5.png'),
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_6.png'),
      require('../../assets/sprites/scally/idle_flourish_bored_boot_kick_7.png'),
    ],
  },
  {
    key: 'scratch_thinking',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_scratch_thinking_0.png'),
      require('../../assets/sprites/scally/idle_flourish_scratch_thinking_1.png'),
      require('../../assets/sprites/scally/idle_flourish_scratch_thinking_2.png'),
      require('../../assets/sprites/scally/idle_flourish_scratch_thinking_3.png'),
      require('../../assets/sprites/scally/idle_flourish_scratch_thinking_4.png'),
      require('../../assets/sprites/scally/idle_flourish_scratch_thinking_5.png'),
      require('../../assets/sprites/scally/idle_flourish_scratch_thinking_6.png'),
    ],
  },
  {
    // Only 7 real frames, not 8 - the source sheet's own printed "8" column has no character in
    // it at all, just the tail end of frame 6's own long rod/bobber swinging further out (see
    // GAME_DESIGN.md item 161). Cutting it as an 8th frame produced a body-less flash in the loop.
    key: 'fishing',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_fishing_0.png'),
      require('../../assets/sprites/scally/idle_flourish_fishing_1.png'),
      require('../../assets/sprites/scally/idle_flourish_fishing_2.png'),
      require('../../assets/sprites/scally/idle_flourish_fishing_3.png'),
      require('../../assets/sprites/scally/idle_flourish_fishing_4.png'),
      require('../../assets/sprites/scally/idle_flourish_fishing_5.png'),
      require('../../assets/sprites/scally/idle_flourish_fishing_6.png'),
    ],
  },
  {
    key: 'stretch_yawn',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_stretch_yawn_0.png'),
      require('../../assets/sprites/scally/idle_flourish_stretch_yawn_1.png'),
      require('../../assets/sprites/scally/idle_flourish_stretch_yawn_2.png'),
      require('../../assets/sprites/scally/idle_flourish_stretch_yawn_3.png'),
      require('../../assets/sprites/scally/idle_flourish_stretch_yawn_4.png'),
      require('../../assets/sprites/scally/idle_flourish_stretch_yawn_5.png'),
      require('../../assets/sprites/scally/idle_flourish_stretch_yawn_6.png'),
    ],
  },
  {
    key: 'sleeping_snoring',
    frames: [
      require('../../assets/sprites/scally/idle_flourish_sleeping_snoring_0.png'),
      require('../../assets/sprites/scally/idle_flourish_sleeping_snoring_1.png'),
      require('../../assets/sprites/scally/idle_flourish_sleeping_snoring_2.png'),
      require('../../assets/sprites/scally/idle_flourish_sleeping_snoring_3.png'),
      require('../../assets/sprites/scally/idle_flourish_sleeping_snoring_4.png'),
      require('../../assets/sprites/scally/idle_flourish_sleeping_snoring_5.png'),
      require('../../assets/sprites/scally/idle_flourish_sleeping_snoring_6.png'),
    ],
  },
];
/** How long standing still before a flourish is eligible to interrupt the normal idle loop. */
export const IDLE_FLOURISH_DELAY_MS = 5000;
/** How long a flourish plays once picked, before returning to the ordinary breathing loop. Long
 * enough for roughly 2 full loops of the longest (8-frame) animation at IDLE_FLOURISH_FRAME_MS —
 * cut off mid-cycle rather than on a clean loop boundary, same as the walk/run cycles already do
 * when movement stops, which reads fine since it's a continuous loop either way. */
export const IDLE_FLOURISH_HOLD_MS = 2400;
/** Per-frame cadence for a showing idle flourish — slower than the walk cycle's 110ms since these
 * are unhurried idle vignettes, not active motion. */
export const IDLE_FLOURISH_FRAME_MS = 150;

// --- Faces / Portraits (small expression icons) -------------------------------------------------
// Six mood variants. Live on the map header's portrait badge (see MapScreen.tsx), not
// EncounterScreen — battles are fought by whichever crew member is active, not Scally herself, so
// pinning his expression to a duel he isn't visually in would misrepresent the actual fighter.
// All six now have a real, honest trigger there instead:
//   - NEUTRAL / DETERMINED / HURT: the original heat-tier mood badge (clear / being watched /
//     genuinely in danger) — unchanged, just extended to cover the low-heat case with an actual
//     face instead of no badge at all.
//   - WINK: heat-zero only, an occasional idle blink (same mechanism already shipped for Cheeky
//     the monkey's dockside wink, just applied to the captain) — a small personality beat with no
//     story stakes, so it only shows up when nothing else is asking for attention.
//   - HAPPY / LAUGH: brief transient flashes over whichever badge is currently showing, fired the
//     instant `completedQuestIds` (HAPPY) or `defeatedLordIds` (LAUGH, the bigger win) grows.
export const SCALLY_FACES = [
  require('../../assets/sprites/scally/face_0.png'),
  require('../../assets/sprites/scally/face_1.png'),
  require('../../assets/sprites/scally/face_2.png'),
  require('../../assets/sprites/scally/face_3.png'),
  require('../../assets/sprites/scally/face_4.png'),
  require('../../assets/sprites/scally/face_5.png'),
];
export const FACE_NEUTRAL = SCALLY_FACES[0];
export const FACE_DETERMINED = SCALLY_FACES[1];
export const FACE_HURT = SCALLY_FACES[2];
/** A sly half-grin, one eye closed — the sixth face, previously cut but nameless/unused. */
export const FACE_WINK = SCALLY_FACES[3];
export const FACE_HAPPY = SCALLY_FACES[4];
export const FACE_LAUGH = SCALLY_FACES[5];

// --- Faces with Cheeky on the shoulder (locked design, see scally/reference/CHARACTER_LOCK.md) ---
// Once Cheeky has joined (Black Pearl captured), the header badge swaps each solo face for its
// "with Cheeky" twin. Mapped by mood, not by file index: the cheeky set was generated as
// grin / smirk / determined / laughing / shocked / victory cheer (LAUGH = defeating a rival lord).
const CHEEKY_FACE_GRIN = require('../../assets/sprites/scally/face_cheeky_0.png');
const CHEEKY_FACE_SMIRK = require('../../assets/sprites/scally/face_cheeky_1.png');
const CHEEKY_FACE_DETERMINED = require('../../assets/sprites/scally/face_cheeky_2.png');
const CHEEKY_FACE_LAUGHING = require('../../assets/sprites/scally/face_cheeky_3.png');
const CHEEKY_FACE_SHOCKED = require('../../assets/sprites/scally/face_cheeky_4.png');
const CHEEKY_FACE_CHEER = require('../../assets/sprites/scally/face_cheeky_5.png');
const WITH_CHEEKY = new Map<number, number>([
  [FACE_NEUTRAL, CHEEKY_FACE_GRIN],
  [FACE_DETERMINED, CHEEKY_FACE_DETERMINED],
  [FACE_HURT, CHEEKY_FACE_SHOCKED],
  [FACE_WINK, CHEEKY_FACE_SMIRK],
  [FACE_HAPPY, CHEEKY_FACE_LAUGHING],
  [FACE_LAUGH, CHEEKY_FACE_CHEER],
]);
/** The captain's portrait, swapped for the Cheeky-on-shoulder version once Cheeky is with him. */
export function captainPortrait(face: number, cheekyWithHim: boolean): number {
  return cheekyWithHim ? (WITH_CHEEKY.get(face) ?? face) : face;
}

// --- Run cycle (side view) -----------------------------------------------------------------------
// Re-wired 2026-08-15. The original swap read as a pop (bigger stride + the existing walkBounce
// animation exaggerating the jump between the two poses); rather than a hard instant swap,
// MapScreen now (a) reuses the same walk-cycle frame counter for the run frames too, since both
// sets are RUN_FRAME_COUNT === WALK_FRAME_COUNT === 5, so a mid-stride swap always lands on the
// matching stride position instead of resetting to frame 0, and (b) dampens walkBounce's amplitude
// specifically while running, since the run pose's own bigger stride already reads as more motion
// without the added bounce stacking on top of it.
export const RUN_FRAME_COUNT = 10;
/** 8-directional run cycle (v2, 2026-11-16). */
const RUN_SOURCES_BY_DIR_V2: Record<FacingDirection, any[]> = {
  s: [
    require('../../assets/sprites/scally/v2/px6/run_s_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_s_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_s_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_s_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_s_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_s_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_s_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_s_7.png'),
  ],
  se: [
    require('../../assets/sprites/scally/v2/px6/run_se_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_se_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_se_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_se_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_se_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_se_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_se_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_se_7.png'),
  ],
  e: [
    require('../../assets/sprites/scally/v2/px6/run_e_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_e_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_e_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_e_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_e_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_e_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_e_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_e_7.png'),
  ],
  ne: [
    require('../../assets/sprites/scally/v2/px6/run_ne_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_ne_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_ne_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_ne_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_ne_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_ne_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_ne_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_ne_7.png'),
  ],
  n: [
    require('../../assets/sprites/scally/v2/px6/run_n_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_n_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_n_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_n_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_n_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_n_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_n_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_n_7.png'),
  ],
  nw: [
    require('../../assets/sprites/scally/v2/px6/run_nw_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_nw_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_nw_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_nw_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_nw_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_nw_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_nw_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_nw_7.png'),
  ],
  w: [
    require('../../assets/sprites/scally/v2/px6/run_w_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_w_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_w_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_w_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_w_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_w_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_w_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_w_7.png'),
  ],
  sw: [
    require('../../assets/sprites/scally/v2/px6/run_sw_0.png'),
    require('../../assets/sprites/scally/v2/px6/run_sw_1.png'),
    require('../../assets/sprites/scally/v2/px6/run_sw_2.png'),
    require('../../assets/sprites/scally/v2/px6/run_sw_3.png'),
    require('../../assets/sprites/scally/v2/px6/run_sw_4.png'),
    require('../../assets/sprites/scally/v2/px6/run_sw_5.png'),
    require('../../assets/sprites/scally/v2/px6/run_sw_6.png'),
    require('../../assets/sprites/scally/v2/px6/run_sw_7.png'),
  ],
};
/** Mirror of the south run — used when Scally last faced left, so running down the screen leans
 * the way he was heading instead of always towards the right. */
const RUN_S_MIRRORED_V2: any[] = [
  require('../../assets/sprites/scally/v2/px6/run_sm_0.png'),
  require('../../assets/sprites/scally/v2/px6/run_sm_1.png'),
  require('../../assets/sprites/scally/v2/px6/run_sm_2.png'),
  require('../../assets/sprites/scally/v2/px6/run_sm_3.png'),
  require('../../assets/sprites/scally/v2/px6/run_sm_4.png'),
  require('../../assets/sprites/scally/v2/px6/run_sm_5.png'),
  require('../../assets/sprites/scally/v2/px6/run_sm_6.png'),
  require('../../assets/sprites/scally/v2/px6/run_sm_7.png'),
];
export const RUN_SOURCES_BY_DIR: Record<FacingDirection, any[]> = V3_RUN;
/** The 3D run has a true south view, so the mirrored-south variant is just the south run. */
export const RUN_S_MIRRORED: any[] = V3_RUN.s;
/** Kept for older callers: the east run. */
export const RUN_SOURCES = RUN_SOURCES_BY_DIR.e;
export function runSpriteSource(frameIndex: number, direction: FacingDirection = 'e') {
  const f = RUN_SOURCES_BY_DIR[direction];
  return f[frameIndex % f.length];
}
/** Heat level (0-1) at/above which a moving Scally sprints instead of walks. */
export const RUN_HEAT_THRESHOLD = 0.6;

// --- Special / Interact poses ---------------------------------------------------------------------
// ATTACK/SWORD_READY re-wired 2026-08-15: the on-foot equivalent of the ship's Stop/Skid flash (see
// shipSprites.ts) — a forced fight while not boarded flashes both poses for ATTACK_FLASH_MS each
// before cutting to the battle screen, instead of an instant cut. This is a one-shot transition,
// not a per-frame overlay, so it was never actually implicated in the walk-cycle hop bug (item 83's
// revert removed it only as cleanup alongside the render it briefly overrode, not because it caused
// the bug itself).
export const POSE_ATTACK = require('../../assets/sprites/scally/attack.png');
/** v2 one-shot animations (2026-11-16): each plays once through, ANIM_FRAME_MS per frame. */
export const ANIM_FRAME_MS = 110;
/** 3D wave for whichever way he is facing (loops; MapScreen holds it for WAVE_ANIMATION_MS). */
export function waveFramesFor(dir: FacingDirection): any[] {
  return V3_WAVE[dir];
}
/** Interiors still call this: the 3D front-facing wave. */
export const WAVE_FRAMES: any[] = V3_WAVE.s;
export const WAVE_FRAMES_V2 = [
    require('../../assets/sprites/scally/v2/px6/wave_0.png'),
    require('../../assets/sprites/scally/v2/px6/wave_1.png'),
    require('../../assets/sprites/scally/v2/px6/wave_2.png'),
    require('../../assets/sprites/scally/v2/px6/wave_3.png'),
    require('../../assets/sprites/scally/v2/px6/wave_4.png'),
    require('../../assets/sprites/scally/v2/px6/wave_5.png'),
    require('../../assets/sprites/scally/v2/px6/wave_6.png'),
    require('../../assets/sprites/scally/v2/px6/wave_7.png'),
    require('../../assets/sprites/scally/v2/px6/wave_8.png'),
    require('../../assets/sprites/scally/v2/px6/wave_9.png'),
  ];
/** 3D victory cheer (dip, jump with a fist punched up, land and hold it), facing the camera. */
export const CELEBRATE_FRAMES: any[] = V3_CHEER.s;
export const CELEBRATE_FRAMES_V2 = [
    require('../../assets/sprites/scally/v2/px6/celebrate_0.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_1.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_2.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_3.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_4.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_5.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_6.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_7.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_8.png'),
    require('../../assets/sprites/scally/v2/px6/celebrate_9.png'),
  ];
/** 3D cutlass slash for the way he's facing, each frame held for two ticks. */
export function attackFramesFor(dir: FacingDirection): any[] {
  return V3_ATTACK[dir].flatMap((f: any) => [f, f]);
}
export const ATTACK_FRAMES: any[] = attackFramesFor('e');
export const ATTACK_FRAMES_V2 = [
    require('../../assets/sprites/scally/v2/px6/attack_0.png'),
    require('../../assets/sprites/scally/v2/px6/attack_1.png'),
    require('../../assets/sprites/scally/v2/px6/attack_2.png'),
    require('../../assets/sprites/scally/v2/px6/attack_3.png'),
    require('../../assets/sprites/scally/v2/px6/attack_4.png'),
    require('../../assets/sprites/scally/v2/px6/attack_5.png'),
    require('../../assets/sprites/scally/v2/px6/attack_6.png'),
    require('../../assets/sprites/scally/v2/px6/attack_7.png'),
  ];
export const HURT_FRAMES = [
    require('../../assets/sprites/scally/v2/px6/hurt_0.png'),
    require('../../assets/sprites/scally/v2/px6/hurt_1.png'),
    require('../../assets/sprites/scally/v2/px6/hurt_2.png'),
    require('../../assets/sprites/scally/v2/px6/hurt_3.png'),
    require('../../assets/sprites/scally/v2/px6/hurt_4.png'),
    require('../../assets/sprites/scally/v2/px6/hurt_5.png'),
    require('../../assets/sprites/scally/v2/px6/hurt_6.png'),
    require('../../assets/sprites/scally/v2/px6/hurt_7.png'),
  ];
export const POSE_SWORD_READY = require('../../assets/sprites/scally/sword_ready.png');
/** How long the attack flash holds right as a forced duel triggers, before the screen cuts to
 * Encounter. */
export const ATTACK_FLASH_MS = 450;
// POSE_CHEER_FIST / POSE_POINT stay cut but unwired. Both need a real one-off story moment (a
// specific recruit celebration, a specific "look over there" beat) rather than a generic map-loop
// trigger — the two nearest candidates (lord-fort and side-quest markers) navigate to a different
// screen the instant you're close enough to reach them, so there's no on-map moment left standing
// to show the pose in. Forcing one in anyway would be a scope decision disguised as an asset swap
// (the same reasoning that left ICON_QUESTION and Cheeky's climb/hang/sleep frames unwired below).
export const POSE_CHEER_FIST = require('../../assets/sprites/scally/cheer_fist.png');
export const POSE_POINT = require('../../assets/sprites/scally/point.png');

// --- Ghosting fix: full frame preload list --------------------------------------------------------
// Added 2026-08-23 after the user reported Scally intermittently vanishing mid-stride while moving,
// then "stuttering back into shot." Reproduced in a real headless-Chromium run (not just reported,
// confirmed): the whole player marker — sprite AND the ring beneath it — would blink out for a
// single render on ~2-4 frames out of every 40 sampled during a walk burst, on every direction
// tested (not just the newly-replaced east/west art), and it kept happening even after 4+ seconds
// of warm-up walking had already put every one of that direction's frame images on screen — ruling
// out "browser hasn't fetched this image yet" as the cause. The real cause: MapScreen was rendering
// ONE `<Image>` and swapping its `source` every 110ms; on the web, swapping an `<img>`'s src forces
// the browser to decode the new bitmap from scratch, and at a 12-frame, ~9fps cycle that decode can
// occasionally miss a paint, showing nothing for a tick. Fixed at the render level by mounting every
// frame of the active cycle as separate, permanently-mounted `<Image>`s stacked in place and only
// toggling `opacity` between them (an instant, decode-free operation) — see MapScreen's player-sprite
// render. This list is the second half of that fix: preloading every direction's frames up front
// (not just the one currently facing) means a fresh direction change never re-triggers the same
// first-time-decode risk that caused the original bug.
export const ALL_SCALLY_MAP_FRAMES: any[] = [
  ...(Object.values(WALK_SOURCES) as any[][]).flat(),
  ...(Object.values(IDLE_SOURCES) as any[][]).flat(),
  ...(Object.values(RUN_SOURCES_BY_DIR) as any[][]).flat(),
  ...RUN_S_MIRRORED,
  ...WAVE_FRAMES_V2,
  ...V3_ALL,
  ...CELEBRATE_FRAMES,
  ...ATTACK_FRAMES,
  ...HURT_FRAMES,
  ...IDLE_FLOURISHES.flatMap((f) => f.frames),
  EMOTE_WAVE,
  EMOTE_VICTORY,
  POSE_ATTACK,
  POSE_SWORD_READY,
];

// --- Lip-sync mouth frames ("Captain Scally: Lip Sync & Talking Animations" reference sheet) ----
// 29 full torso poses (same crossed-arms stance throughout — only the mouth shape changes), cut
// with the same connected-component method as every other sheet (see assets/sprites/README.md's
// "Cutting convention"). Organized exactly as the source sheet's own three sections and keyed by
// viseme name so ConversationBox (or anything else) can pick the frame that matches whichever
// letter is currently being "spoken" — see src/data/visemes.ts for the letter -> viseme lookup
// that drives that. Full narrative in GAME_DESIGN.md.
export const LIP_SYNC_FRAMES = {
  // Vowels
  vowel_a: require('../../assets/sprites/scally/lipsync/vowel_a.png'),
  vowel_e: require('../../assets/sprites/scally/lipsync/vowel_e.png'),
  vowel_i: require('../../assets/sprites/scally/lipsync/vowel_i.png'),
  vowel_o: require('../../assets/sprites/scally/lipsync/vowel_o.png'),
  vowel_u: require('../../assets/sprites/scally/lipsync/vowel_u.png'),
  vowel_oo: require('../../assets/sprites/scally/lipsync/vowel_oo.png'),
  vowel_ee: require('../../assets/sprites/scally/lipsync/vowel_ee.png'),
  vowel_ah: require('../../assets/sprites/scally/lipsync/vowel_ah.png'),
  vowel_ou: require('../../assets/sprites/scally/lipsync/vowel_ou.png'),
  // Consonants
  consonant_bmp: require('../../assets/sprites/scally/lipsync/consonant_bmp.png'),
  consonant_fv: require('../../assets/sprites/scally/lipsync/consonant_fv.png'),
  consonant_th: require('../../assets/sprites/scally/lipsync/consonant_th.png'),
  consonant_l: require('../../assets/sprites/scally/lipsync/consonant_l.png'),
  consonant_w_oo: require('../../assets/sprites/scally/lipsync/consonant_w_oo.png'),
  consonant_r: require('../../assets/sprites/scally/lipsync/consonant_r.png'),
  consonant_sz: require('../../assets/sprites/scally/lipsync/consonant_sz.png'),
  consonant_shchj: require('../../assets/sprites/scally/lipsync/consonant_shchj.png'),
  consonant_dtn: require('../../assets/sprites/scally/lipsync/consonant_dtn.png'),
  consonant_kg: require('../../assets/sprites/scally/lipsync/consonant_kg.png'),
  consonant_hy: require('../../assets/sprites/scally/lipsync/consonant_hy.png'),
  // Blends & other sounds
  blend_br: require('../../assets/sprites/scally/lipsync/blend_br.png'),
  blend_dr: require('../../assets/sprites/scally/lipsync/blend_dr.png'),
  blend_tr: require('../../assets/sprites/scally/lipsync/blend_tr.png'),
  blend_pr: require('../../assets/sprites/scally/lipsync/blend_pr.png'),
  blend_kr: require('../../assets/sprites/scally/lipsync/blend_kr.png'),
  blend_gr: require('../../assets/sprites/scally/lipsync/blend_gr.png'),
  blend_cl: require('../../assets/sprites/scally/lipsync/blend_cl.png'),
  blend_gl: require('../../assets/sprites/scally/lipsync/blend_gl.png'),
  blend_sn: require('../../assets/sprites/scally/lipsync/blend_sn.png'),
} as const;

export type VisemeKey = keyof typeof LIP_SYNC_FRAMES;

/** consonant_bmp is drawn lips-together (the sheet's own closed-mouth frame for B/M/P) — the
 * natural "not talking" pose for this set, and the same pose family as every other frame here so
 * resting between lines doesn't pop to a different scale/crop. */
export const VISEME_REST: VisemeKey = 'consonant_bmp';

// --- Talking expressions ("Captain Scally: Talking Expressions" reference sheet) ---------------
// 20 full torso poses — same crossed-arms family and crop as LIP_SYNC_FRAMES, but varying the
// *face* instead of just the mouth. These are NOT a drop-in replacement for LIP_SYNC_FRAMES during
// active dialogue: the lip-sync sheet's whole mouth-shape set was drawn against one fixed facial
// expression, so there's no "surprised" or "angry" version of each of the 29 mouth shapes — only
// this one frame per expression, mouth already closed/set. Swapping expression mid-word would
// therefore look identical for every syllable rather than talking, i.e. wrong for the same reason
// the mouth-shape set doesn't have expression variants. Real uses are ones that don't require
// syncing to letters: a per-line REST/mood pose for ConversationBox (before typing starts / after
// it ends, no mouth animation running), or a reaction pose on another screen entirely (battle
// outcome, quest completion) — not yet wired to either; see GAME_DESIGN.md for the open question.
export const TALK_EXPRESSIONS = {
  neutral: require('../../assets/sprites/scally/talk_expressions/neutral.png'),
  happy: require('../../assets/sprites/scally/talk_expressions/happy.png'),
  big_smile: require('../../assets/sprites/scally/talk_expressions/big_smile.png'),
  laugh: require('../../assets/sprites/scally/talk_expressions/laugh.png'),
  smug: require('../../assets/sprites/scally/talk_expressions/smug.png'),
  confident: require('../../assets/sprites/scally/talk_expressions/confident.png'),
  determined: require('../../assets/sprites/scally/talk_expressions/determined.png'),
  surprised: require('../../assets/sprites/scally/talk_expressions/surprised.png'),
  scared: require('../../assets/sprites/scally/talk_expressions/scared.png'),
  angry: require('../../assets/sprites/scally/talk_expressions/angry.png'),
  thinking: require('../../assets/sprites/scally/talk_expressions/thinking.png'),
  wink: require('../../assets/sprites/scally/talk_expressions/wink.png'),
  raised_brow: require('../../assets/sprites/scally/talk_expressions/raised_brow.png'),
  curious: require('../../assets/sprites/scally/talk_expressions/curious.png'),
  disappointed: require('../../assets/sprites/scally/talk_expressions/disappointed.png'),
  tired: require('../../assets/sprites/scally/talk_expressions/tired.png'),
  excited: require('../../assets/sprites/scally/talk_expressions/excited.png'),
  shouting: require('../../assets/sprites/scally/talk_expressions/shouting.png'),
  tongue_out: require('../../assets/sprites/scally/talk_expressions/tongue_out.png'),
  puffed_cheeks: require('../../assets/sprites/scally/talk_expressions/puffed_cheeks.png'),
} as const;

export type TalkExpressionKey = keyof typeof TALK_EXPRESSIONS;

// --- Extras: hand-drawn UI icons -------------------------------------------------------------------
export const ICON_EXCLAIM = require('../../assets/sprites/scally/icon_exclaim.png');
export const ICON_QUESTION = require('../../assets/sprites/scally/icon_question.png');
export const ICON_SPEECH = require('../../assets/sprites/scally/icon_speech.png');
export const ICON_MAP = require('../../assets/sprites/scally/icon_map.png');
