# Orb Odyssey RPG (Godot 4.7+)

Open `project.godot` in Godot 4.7+ and press F5 — this boots `ui/main_menu.tscn`
(splash -> title -> save slots -> name prompt, see "Main menu" below), which hands
off to `main.tscn` for actual gameplay.
To iterate on gameplay without going through the menu every time, open
`main.tscn` directly and press F6 (run current scene) instead. Everything is
built in code from small modules, so there are no hand-edited .tscn files
besides `main.tscn` and `ui/main_menu.tscn` (both are just a bare root node with
a script attached — all their content is built in `_ready()`) — but that's just
how this project started, not a rule: see "Building your own map" below for
hand-building levels visually in the editor, which works fine.

Contents: Main menu · Controls · Layout · Extending · Building your own map · Lighting and color grading · Dialogue · Combat · Inventory · Quests · Hotbar and abilities · Gore and death · Assets and textures · Water splash and effects · Foliage · Fantasy interiors · Fire · The living world (Chesburg, stepped animation, night windows, the well).

## Main menu
`ui/main_menu.tscn` (script `ui/main_menu.gd`) is a controller over a persistent 3D
backdrop plus a stack of full-screen pages, shown one at a time with fades:

1. **Splash** (`ui/menu/splash_screen.tscn`) — opaque black card; any key skips. It flickers
   between the redrawn `assets/ui/splash_screen_1/2/3.jpg` frames (the `frames` export) every
   ~0.12s so the lines boil like an animation. The menu plays `title_track.ogg` throughout.
2. **Stage** (`ui/menu/menu_stage.tscn`) — pitch-black world, a `StarField` of random white
   dots, and `MenuHero`: the real `krits.glb`, forced to flat white, tumbling freely on all
   three axes (`tumble_speed`) in a looping pose. After the splash it floats centred for a beat, then slides to the right.
   Its pose is a clip named like "main menu" (case/spaces/underscores ignored), else `idle` —
   export that clip from Blender and it's used automatically; if none is found a warning
   lists every clip the model has.
3. **Title** — big "Krits" on the left, blinking "Press any key to continue", then Play /
   Settings / Quit (the hand-drawn `assets/ui/button_1/2/3.png` as normal/hover/pressed,
   styled in `ui/menu/menu_theme.tres`).
4. **Save slots** — three tall rectangles (left/middle/right) + a small Return button. A
   used slot loads straight into the game (a Delete button under it, with confirmation,
   wipes it); an empty one goes to the name prompt.
   **Settings** (`ui/menu/settings_screen.*`) — four tabs: Display (window mode, VSync, FPS cap,
   render distance), Audio (master/music/effects, mute when unfocused), Controls (camera
   sensitivity, invert Y, key rebinding) and Accessibility (screen shake). Values live in the
   `Settings` autoload (`core/settings.gd`: one DEFAULTS table, saved to `user://settings.cfg`,
   applied at startup). To add an option: add its key to DEFAULTS, add a control to the scene
   with `metadata/setting` = that key (bound automatically), and handle it in `Settings._apply()`
   or read `Settings.get_value()` where it's used. Rebindable actions are listed in
   `InputSetup.BINDINGS`. "Reset to Defaults" resets the tab being viewed.
5. **Name prompt** — "What's my name?"; the first character typed snaps the box to "Krits"
   and the shared `DialogueBox` says "oh yeah I remember it now". Dismissing that line
   creates the save and starts the game.

Every page extends `MenuScreen` and only ever emits `navigate(target, payload)`; `MainMenu`
does the fading and choreography. To add a page: new `MenuScreen` scene, instance it in
`main_menu.tscn`, register it in `MainMenu._screens`.

Saves are three files (`user://save_slot_1..3.json`) managed by `Game` (`current_slot`,
`slot_summary()`, `start_new_game()`); an old single-file `user://save.json` is adopted as
slot 1 on first launch. `Game.player_name` is stored per save.

## Controls
WASD move · Mouse camera · Space jump · Shift roll (ground) / air dive (air) ·
Ctrl crouch (ground) / ground pound (air) · F1-F11 debug tools (see DebugTools) · Tab inventory · 1-6 hotbar · M fast travel · Esc pause menu

Tricks: roll+jump = long jump · jump right after a pound = high jump ·
dive, long-jump, or roll into a wall = wall bounce (pops you into the air;
dive/long-jump can chain another dive, rolling into one launches you off the
ground) · ground pound works out of a dive · stopping or sharply reversing
direction on the ground skids into a brief slide — no steering until it ends ·
jumping out of a skid caused by reversing direction (not just stopping) does
a Mario 64-style side flip instead of a plain jump — higher arc, launches
toward the new direction.

## Layout
- shading/   toon.gdshader + toon_material.tres — the project-wide cel-shading look. ModelUtil
			 (core/) uses this automatically for every rigged character (see below): one dedicated
			 ShaderMaterial duplicated per mesh surface, same as the old DIFFUSE_TOON setup it
			 replaced, so flash-on-hit/slime-tint keep working via ModelUtil.get_tint()/set_tint()
			 rather than touching the shader directly. For a world prop instead, assign
			 toon_material.tres (or a copy of it) to a mesh surface/material override by hand. The
			 shadow edge is the main reason this exists over just using `diffuse_toon`: it overrides
			 light() so the shadow's own edge gets quantized by `shadow_threshold`/`shadow_softness`
			 exactly like the lit/dark band does, instead of a hard-banded diffuse term sitting next
			 to the engine's default soft PCF shadow blur. `rim_strength`/`specular_strength` default
			 to 0 (both effects off) — raise either to add a rim light or a toon specular highlight
			 band per-material. outline_overlay.gdshader is OutlineSystem's (core/) screen-space, depth-aware
			 edge-detect pass — see there for why outlines are a global compositor pass and not a
			 per-mesh effect.
- core/      Events (signal bus), Game (stats, flags, spawns, save), InputSetup,
			 OutlineSystem (one shared screen-space black outline around every character that opts
			 in via ModelUtil.apply_cel_shading()'s outline_hook — a single outer silhouette per
			 character rather than one inverted-hull outline per body-part mesh, which could leak a
			 stray line at seams between touching parts; see its own header comment for the full
			 technique),
			 VFX (one-shot particle effects usable from any Node3D, e.g. WorldEnemy's pop-in puff)
- player/    Player + PlayerConfig (all tunables), StateMachine, states/ (one file per move), camera,
			 PlayerVisual (loads assets/player/Krits.glb, plays its baked animations by name),
			 PlayerEffects (particles), PlayerAudio (movement SFX, sounds/SFX/ — jump, long jump,
			 air dive, wall/roll bounce, skid, side flip, orb attack, footsteps, and the ground
			 pound's three phases (ready/jump/land); every one-shot gets a slight random
			 pitch_scale nudge except air dive and long jump, which stay fixed). Footsteps
			 are timed to the running clip's own loop (PlayerVisual.run_phase()), not a
			 fixed timer — see GroundState._update_footsteps().
- assets/    player/Krits.glb — rigged character + animations (idle, run, jump_start1/2/3, falling,
			 air_dive, roll_loop, long_jump, ground_pound, ground_pound_land, crouch_idle,
			 crouch_walk, roll_collision, slide, side_jump, attack1/2/3). jump_start and attack
			 each have 3 interchangeable variants, picked at random per jump / per orb hit
			 (PlayerVisual).
			 Re-export over this file to update the model/animations.
- combat/    EncounterManager (a circular barrier dissolves into place right where the fight starts,
			 nobody teleports anywhere) -> Arena (orbs, combo, the circular wall, stage_root for its
			 dissolving geometry), Enemy/EnemyData, Bullet + patterns/ (Radial, Aimed, Spiral; `pierces_shield`
			 flag), SlimePuddle (damage/slow/no-jump ground hazard). EnemyData also supports an optional
			 telegraphed leap attack and a randomized burst-shoot volley (see EnemyLibrary.green_slime for
			 an enemy using both, plus a puddle trail) on top of the plain generic bullet patterns.
			 What touching an Orb does depends on the equipped WeaponData.kind (Arena._on_orb_hit()):
			 Sword is the plain combo hit above; Bow spawns ARROW/SHOOT orbs (arrows bank damage,
			 a shoot orb releases the whole bank, a shoot with nothing banked whiffs); Staff spawns
			 FIRE/ICE/EARTH rune orbs (touching one just queues it into a 3-slot buffer, no damage,
			 no bounce — a pickup, not a hit) plus one CAST orb per fight — touching CAST looks up
			 whatever's queued against a named spell table (Arena._build_spell_table()/
			 _lookup_spell(), Magicka-style), applying a damage multiplier plus each queued
			 element's own status effect via Enemy.apply_burn()/apply_slow()/apply_stun(); an
			 unlisted combination still falls back to a sensible default (_fallback_spell()) so no
			 cast is ever wasted. Queuing a 4th rune instead overloads the staff
			 (Arena._overload_staff()): self-damage that pierces the shield, a tri-color burst, and
			 a small outward/upward fling. ARROW/FIRE/ICE/EARTH orbs also render differently from
			 the rest (Orb._refresh()): a hollow, semi-transparent core with a billboard icon at the
			 center (Orb.ICON_TEXTURE_PATHS — drop an image in at that path and it shows
			 automatically) instead of the plain solid orb every other kind uses.
- stats/     PlayerStats (HP/Shield/Damage, entirely equipment-driven — see equipment/ — plus
			 gold and shield recharge; no levels)
- equipment/ EquipmentData (base: id/display_name/price) + ArmorData (HP), ShieldData (Shield),
			 WeaponData (Damage, plus a `kind` of Sword/Bow/Staff — each with its own orb
			 behavior in Arena, see combat/ above), EquipmentLibrary (the catalog, same
			 static-builder pattern as EnemyLibrary). ShopMenu (ui/) lists/buys/equips from it;
			 ShopKeeper (world/) is the in-world trigger that opens it.
- world/     Interactable (shared range/prompt/trigger base — floats a prompt while the player's in
			 range and able to use it, calls _interact() on press), NPC and ShopKeeper both extend it
			 (talk vs. open ShopMenu). Door also extends it: walking up and pressing interact swaps the
			 active level for its `target_level`, landing the player on whichever Spawnpoint/DoorSpawn
			 in it has `target_spawn_id` (see Main._on_level_travel_requested()/LoadingScreen (ui/) for
			 the cartoon iris wipe it happens behind). DoorSpawn is a lightweight interior-only arrival
			 marker (no fast-travel unlock/heal, unlike Spawnpoint). interior_room.tscn is a building-
			 interior blockout in the same per-box spirit as TestLevel, but as real scene nodes instead
			 of code: six separate thin StaticBody3D panels (Floor, Ceiling, WallNorth/South/East/West),
			 each with its own CollisionShape3D — a true hollow shell, not one solid block covering the
			 whole room (an earlier, code-generated version of this scene made exactly that mistake: one
			 BoxShape3D sized to the whole room is solid collision filling the ENTIRE volume, not a
			 hollow one, so anything spawned inside it got shoved out unpredictably — it read as falling
			 through/off the floor). The ceiling and walls use a cull_mode-FRONT material so what
			 renders is each panel's INNER face rather than its outer one; the floor uses the ordinary
			 cull-back material since its top face already faces the right way. Carries a ReturnDoor +
			 ReturnSpawn back out. Open it (or any interior duplicated from it) directly in the editor
			 to see/resize the room — nothing about its layout is generated at runtime anymore.
			 Duplicate the whole scene per distinct building, resize/reposition its panels to the new
			 room's shape, and swap in real wall/furniture assets later. house_1_interior.tscn is a
			 worked example of that duplication, for house_chesburg_1 — wired to a Door + DoorSpawn
			 (both children of that house node in chesburg.tscn, spawn_id `house_1_entrance`) placed
			 just outside its front wall; nudge their position in the editor if they don't line up with
			 the model's actual doorway, since the placement here is an estimate — the house's door
			 isn't a separate node in its .glb. Door.target_level and ReturnDoor's own target_level are
			 a .tscn PATH (@export_file), not a PackedScene export, and deliberately so: an interior's
			 return door normally points right back at the very level that placed the entrance Door
			 leading to it, so the two scenes reference each other, and a PackedScene export bakes that
			 into a real circular ext_resource dependency Godot's loader can deadlock on ("Parse Error:
			 Busy"). A path string carries no such edge — Door._interact() loads it lazily, only once
			 actually used. WorldEnemy (pops in
			 when near, wanders, touch = fight), Spawnpoint, WorldChunk (distance-based
			 visibility culling for a region), WorldGate (blocks a path until a story flag is set),
			 EnvironmentConfig (sun/sky/tonemap/glow/color-grading tunables), chesburg.tscn (the default
			 first area — a small plaza built from plain Godot nodes: boxes, cylinders, prisms, no
			 Blender or terrain plugin needed; open it in the editor and drag things around like any
			 other scene), TestLevel (a code-built mechanics-testing blockout, not a designed place —
			 still there if you want it, see main.gd's `level_scene` default),
			 WorldDissolver + world_dissolve.gdshader (world-space noise dissolve used by encounters),
			 water/ (water.tscn — a plain PlaneMesh/MeshInstance3D with water.gdshader already
			 assigned: toon-stepped shallow/deep color blend, layered sine-wave vertex motion, and
			 a fresnel rim; resize/instance it like any other prop, no script or extra setup needed.
			 No shoreline foam or real depth-based shading yet — the color banding is driven by the
			 wave height itself as a stand-in)
- ui/        Hud, menus (inventory / shop / travel), hotbar, ScreenTransition + dissolve.gdshader (screen-space
			 fade utility, not currently wired up — kept in case a UI-level transition is wanted
			 later), LoadingScreen (a real cartoon iris wipe — iris_mask.gdshader draws solid black
			 outside a circular hole and fully transparent inside it, and the script just animates that
			 hole's radius down to a point and back out, rather than a decorative shape floating on an
			 already-opaque screen — built by UiRoot and driven entirely by Main's Door-swap handler, see
			 world/door.gd). It also loads: doors and gates send Main the next level's path, which
			 LoadingScreen loads on a thread while the iris closes, and while it's shut and loading a
			 spinner turns in the bottom-right corner (its picture is LoadingScreen's `spinner_texture`;
			 without one it draws a plain ring). Static layout for all
			 of these lives in their matching .tscn (hud.tscn,
			 main_menu.tscn, menu_base.tscn + travel_menu.tscn/pause_menu.tscn inheriting it,
			 screen_transition.tscn, loading_screen.tscn) — open any of them in the editor to move/resize things;
			 the .gd scripts just hold behavior now (refresh logic, tweens, signals). The two
			 exceptions are deliberate: PortraitSlot is a single custom-drawn Control with
			 nothing to lay out, and PortraitViewport builds its private mini 3D scene (lights,
			 camera, the live player model) in code because that camera rig is positioned from
			 runtime constants (Player.STAND_HEIGHT), not fixed numbers a scene could hold.

## Extending
- New move: add a `states/xxx_state.gd` extending PlayerState, register it in Player._ready.
- New/changed character animation: re-export assets/player/Krits.glb from Blender (one glTF with every
  action as a separate Action/NLA strip — see PlayerVisual's ANIM_* constants for the clip names each
  state expects), then call `player.visual.play(&"clip_name")` from whichever state should use it.
- New bullet pattern: extend BulletPattern, implement fire().
- New enemy: add a static builder in EnemyLibrary (or save an EnemyData .tres).
- Story: use Game.set_flag / Game.flag; WorldEnemy ids save as `cleared_<id>` flags.
- Encounters: place a WorldEnemy (enemy_id + EnemyData). Enemies within 14m of the touched one join the fight and enlarge the stage.
- Large map performance: wrap a region's geometry in a WorldChunk (see "Building your own map" below).
- Progression blockers: a WorldGate with `required_flag` set opens itself once that story flag is set.
- Lighting / color grading: duplicate world/environment_config.gd's defaults as a `.tres`, tweak it, and
  assign it to Main's `env_config` in main.tscn — see "Lighting and color grading" below.

Not tested in-engine (no Godot binary was available while writing): expect to tune
PlayerConfig values and fix any small typing errors on first run.

## Building your own map
`world/test_level.gd` is just a blockout for trying the mechanics — it's not special,
and nothing requires levels to be built in code. To build a real level visually:

1. Create a new scene (`Scene > New Scene`), root node type `Node3D`. Save it
   somewhere under `world/` (or wherever you like), e.g. `world/chesburg.tscn`.
2. Build your geometry normally — meshes, `CSGShape3D`, imported models, whatever
   you like. Godot has no built-in sculptable terrain tool (unlike Unity); for
   basic-shapes environments, `CSGShape3D` primitives, a `GridMap` (tile-based,
   paint a `MeshLibrary` in the editor), or plain `StaticBody3D`+`MeshInstance3D`
   nodes (what `world/chesburg.tscn` uses) all cover this without Blender — see
   `chesburg.tscn` for a whole zone built from nothing but boxes, cylinders
   and prisms, editable like any other scene. For organic rolling terrain, add
   a heightmap plugin (Terrain3D,
   HTerrain, both free via AssetLib) or sculpt a mesh externally and import it.
   Anything that should be solid ground/walls needs a collision shape on
   **collision layer 1** (the "World" layer; `StaticBody3D` with its
   `collision_layer` set to just bit 1 checked). `_box()` in `test_level.gd` shows
   the minimal version of this if you want a code reference. Also check bit 8
   (`CameraRig.GROUND_LAYER`) on anything flat enough to walk on — floors,
   platforms, stairs — so the camera's own collision (it ignores ordinary
   walls/props on purpose, see CameraRig) treats it as ground instead of
   clipping straight through it.
3. Add fast-travel points: add child nodes of type `Spawnpoint` (it has a
   `class_name`, so it's searchable in the "Create New Node" dialog like any
   built-in node) and set `spawn_id` / `display_name` in the Inspector.
   `Game.last_spawn` (or `&"start"` on a fresh save) is where the player
   appears, so make sure one Spawnpoint has `spawn_id = "start"`.
4. Add overworld enemies: add child nodes of type `WorldEnemy`, and in the
   Inspector set `enemy_id` (unique per enemy, used for the `cleared_<id>` save
   flag) and `data` to an `EnemyData` resource — either one of `EnemyLibrary`'s
   builders saved as a `.tres`, or a new one you make.
5. Open `main.tscn`, select the "Main" node, and in the Inspector set its new
   **Level Scene** field to your new scene. That's the only code-side wiring
   needed — `main.gd` instantiates whatever you put there instead of TestLevel.

### One big interconnected map, with culling and progression gates

If most of the game is meant to be one continuous map rather than separate
zones you travel between, build it all as one scene (step 1 above still
applies — one `.tscn`) and use these two to keep it fast and gated:

- **WorldChunk** — wrap each region's geometry/props (a town, a cave, a hill)
  in a `WorldChunk` node (reparent that region's content underneath it) and
  position the WorldChunk itself near the region's center. It shows/hides
  that whole subtree based on distance to the player (`view_distance`,
  default 80m) so distant parts of the map simply aren't rendered. It
  doesn't touch collision or enemy logic — `WorldEnemy` already does its own
  closer-range spawn/despawn, which is the right granularity for actors;
  WorldChunk is for the geometry and set-dressing around them.
- **WorldGate** — a `StaticBody3D` you build like any solid obstacle (give it
  a `CollisionShape3D` and a visual — rubble, a sealed door, a magic wall),
  set its `required_flag` in the Inspector to a story flag name, and it
  blocks the path until `Game.set_flag(that_flag)` is called somewhere
  (a quest trigger, an NPC conversation, a boss defeat), at which point it
  opens itself live — no reload needed. Hook its `opened` signal if you want
  a custom animation or sound when it falls away instead of just vanishing.

Spawnpoints work the same as before for fast travel within one map — `M`
just teleports the player to whichever unlocked Spawnpoint you pick. The game
now also uses separate scenes per region (Chesburg, the Outskirts, the Desert
Town; see "The world map" below): fast travel to a checkpoint in another
region loads that region first.

## Lighting and color grading
All of this lived as a handful of hardcoded lines in `main.gd` before (one flat
sun, default sky colors, no tonemapping or color correction) — it's now a single
tunable resource, `world/environment_config.gd` (`EnvironmentConfig`), covering:

- **Sun**: color, brightness, angle, shadows on/off.
- **Sky**: top/horizon/ground colors (a `ProceduralSkyMaterial` under the hood —
  swap in an HDRI `PanoramaSkyMaterial` yourself later if you want a photo sky
  instead), ambient light strength.
- **Tonemap/exposure**: `tonemap_mode` defaults to Filmic (rolls off highlights
  instead of clipping them white) — ACES is the other common pick if Filmic
  looks too flat; exposure and white point adjust overall brightness/contrast
  of that curve.
- **Glow**: a soft bloom on bright areas — intensity/bloom/threshold.
- **Ambient occlusion (SSAO)**: contact shadows in corners/crevices, mostly
  what makes geometry stop looking flat.
- **Color grading**: brightness/contrast/saturation sliders for a quick grade,
  or drop in a LUT texture (`color_correction_lut`) for anyone using a real
  color-grading tool (e.g. exported from DaVinci Resolve/Photoshop as a
  256x16 PNG) for a fully custom look.

To use it: duplicate an `EnvironmentConfig` resource (`Resource > New Resource`
in the editor, search "EnvironmentConfig", save as a `.tres`), tweak its fields
in the Inspector, then open `main.tscn`, select "Main", and set its `env_config`
field to that `.tres`. Leaving it unset uses the defaults in the script, which
are reasonable but generic — the whole point of pulling this into a resource is
so you can iterate on the look without touching code, and keep a few different
presets (day/night, a moodier dungeon area, etc.) as separate `.tres` files if
you want per-region lighting later.

This only covers the one global `WorldEnvironment` — EncounterManager swaps a
couple of its fields (background/ambient) temporarily during a fight and
restores them after, so whatever look you set here carries into combat too.

## Dialogue system
Speakers pop while they talk: on every word the dialogue box asks the speaker for `talk_pop()` (via `DialogueStage`), and an NPC squashes and stretches its model with its feet planted. Tune per NPC under "Talking" (`talk_pop_strength`, 0 = off; stretch, squash, minimum gap).

- **Authoring:** write each NPC's conversation as one plain-text `.dlg` file (`dialogue/npcs/*.dlg`, format documented at the top of `dialogue/dialogue_parser.gd`) and point the NPC's `dialogue_file` at it — sections, lines, choices with `[set flag]` / `[if flag]` / `[item x]` / `[give x N]` tags, and `@when flag -> section` for flag-switched lines. `DialogueParser` builds the same node graph the `.tres` route does (both still work; parse errors are logged as `file:line: message`). Godot exports `.dlg` only if Export > Resources > "Filters to export non-resource files" includes `*.dlg`.
- **Data:** `DialogueNode` / `DialogueChoice` resources (`dialogue/`). Code helpers: `DialogueNode.say(speaker, text)` and `DialogueNode.chain([[speaker, text], ...])`.
- **UI:** `ui/dialogue_box.tscn` (hand-drawn plates, editable in the editor) driven by `ui/dialogue_box.gd`. Create with `DialogueBox.create()`; start with `DialogueBox.instance.start(node, speaker_node3d)`.
- **Typewriter:** `ui/dialogue/typewriter.gd`. Text uses RichTextLabel BBCode (`[shake]`, `[wave]`, `[rainbow]`, `[color=...]`, `[b]`...) plus `[pause=0.5]`. Interact finishes a line, then advances; Settings > Accessibility has text speed.
- **Speaker focus:** `dialogue/dialogue_stage.gd` freezes the player, eases `CameraRig` toward the speaker (`begin_focus/end_focus`) and calls `get_focus_point()`, `face_toward()`, `restore_facing()` on the speaker if it has them (`NPC` does). No player/speaker (main menu name prompt) = just the box.

## Sword combat feel

- Airborne orb hits only **bank** damage (combo scaling still applies) and bounce you up; the whole combo is dealt when you **touch the ground** (`Arena._land_sword_combo`), with a hitstop (`core/hit_stop.gd`), enemy squash (`Enemy.punch`), cartoony damage number + confetti (`combat/hit_burst.gd`) and a screen kick.
- The combo counter is a small hand-drawn plate in the HUD next to the bars (`ComboPlate` in `ui/hud.tscn`, driven by `Events.combo_changed` / `combo_landed`): pops on each hit, heats up in colour every few steps, slams to the damage total on landing. Hitstop/shake constants are at the top of `arena.gd`.
- Bow and Staff are unchanged.

## Arena look

- **Barrier:** chalk-and-hatch wall shader (`combat/arena_wall.gdshader`, world-space so segments join up, pausable clock) + a dashed ground ring + chunky outlined posts every 4th segment (`Arena._build_barrier/_build_post`; tune `POST_*`, `DASH_FRACTION`, `RING_WIDTH`).
- **Intro/outro:** ring dashes and posts pop in (elastic), walls thump up with a camera kick; `Arena.play_outro()` sinks the walls and pops the ring/posts away with puffs (replaces the old dissolve for arenas).
- **Orbs:** bolder outline, ground blob shadow, squash on landing and pop-in on respawn.

## Enemy physics

`Enemy` is a `CharacterBody3D` (layer 3 "enemy"; collides with world, arena walls and other enemies, not the player): gravity, slopes, bumping into rocks, and knockback from hits (`Enemy.knockback`, stronger for longer sword combos; they stagger until they land). They give up on a destination if stuck. Spawns use `Arena.is_spot_clear()` so nothing starts inside walls/props (falls back near the arena centre if no clear spot is found).

## Combat feedback & audio

- **Telegraphs** (`combat/telegraph.gd`): a "!" over the attacker, a filling landing circle for the slime's leap, an aim line for its burst shot.
- **Burst shots** come out of the body's centre (`Enemy.center_point()`), aim at the player's chest, fly at `shoot_speed`, and are spaced just past `Player.HIT_INVULN` so a landing ball always finds the i-frames over. Hits splash (`combat/splash_fx.gd`).
- **Player hit reaction** (`Player.hit(amount, pierces, from)` -> `_react_to_hit`): hurt sound, flicker for the whole i-frame window, squash, camera kick, shove + hop away from `from`. Each hit also takes one step off the combo (`Events.player_hurt` -> `Arena._on_player_hurt`).
- **Hit-Stop** slider in Settings > Accessibility scales `HitStop.freeze` (0 = off).
- **SFX:** weapon damage sounds (`PlayerAudio.play_damage_hit`), `player_hurt_*`, slime footsteps/shoot/leap (data-driven on `EnemyData`: `sfx_*`), UI focus/click (`core/ui_sfx.gd`, hooked into `FocusPop`).
- Boss finisher (slow-mo kill-cam) is intentionally not built yet — reserved for when bosses exist.

## Inventory

- **Data** (`inventory/`): `ItemData` (consumable / material / key, stack size, buy+sell price, heal effect), `ItemLibrary` (code catalog + backpacks; icons auto-load from `assets/items/<id>.png`), `Inventory` (limited stack slots, `Game.inventory`, saved per slot), `BackpackData`, `ItemDrop`. Equipment is *not* in the bag (see `PlayerStats` owned/equipped).
- **Slots:** 10 with no backpack; buy a Small (+6) / Medium (+12) / Large (+20) backpack at a shop — they replace each other, not stack.
- **Menu:** `ui/inventory_menu.tscn` (hotkey **I**, rebindable): Items tab = grid of hand-drawn slots + details/Use/Drop; Gear tab = equip any owned armor/shield/weapon anywhere.
- **Getting items:** enemy `drops` (rolled per defeat, added on victory; slime drops goo/potions), shop "Supplies", and dialogue (`DialogueNode.gives_item`/`gives_count`). `DialogueChoice.required_item` gates a choice on holding an item. Overflow is left behind with a "Bag full" toast; pickups show as HUD toasts.
- **Shop:** now also sells backpacks and supplies, and buys materials/consumables (`sell_price`).
- To add an item: add a builder + list entry in `ItemLibrary`.

**Sword pound bonus:** finish an airborne combo with a ground pound (`crouch_pound` in the air, landing from the slam) and the banked damage is ×1.25 (`Arena.POUND_BONUS`). Success cue: a golden "POUND x1.25!" plate under the combo plate (`PoundPlate` in hud.tscn), golden damage numbers/confetti, its own hit sound (`attack_orb_sword_hit_pound.wav`, replaces the normal sword hit), a bigger kick and longer hitstop.

## Quests
`KeyItemPickup.show_when` hides a pickup (and its collision) until the listed story flags are set; Yule's ball and Henry's backpack use their quests' accepted flags, so they only appear during the quest.
Biscuit (both the hilltop cat and the one at Mrs. Vael's) now uses `assets/npcs/cat_biscuit.glb`. A QuestProp with a real `model` keeps its look-here marker; the model's head faces +Z, hence `facing_offset = PI`.
- The inventory has a **Quests** tab next to Abilities (active quests, main first, then finished ones, with objective checklists).
- `quests/`: `QuestData` (title, objectives, rewards, `is_main`), `QuestObjective` (FLAG / DEFEAT / REACH / COLLECT), `QuestLibrary` (the catalog; texts in `data/descriptions.cfg` under `[quests]`), `QuestLog` (`Game.quests`, saves only the completed ids).
- Progress is derived, never stored: every objective except COLLECT is a story flag (dialogue `sets_flag`, `cleared_<enemy_id>`, `reached_<place_id>`), COLLECT reads the bag. `QuestLog.evaluate()` re-checks on every flag/item change, pays rewards and sets `quest_done_<id>`.
- Main quest part one (`water_for_the_desert`): Mayor Arse (inside house 3, `world/house_3_interior.tscn`; his lines are `dialogue/npcs/mayor_arse.dlg`, switched by `@when` flags) sends you down the well (`WellEntrance`, an `Area3D` inside the hollow) into `world/well.tscn`, where `KeyItemPickup` holds the water spirits at the end. The desert town part waits on a desert level: `dialogue/npcs/desert_mayor.dlg` is ready for its NPC, and the `desert_town` `QuestTrigger` is still to place.
- Fishing visuals: `FishingSession` puts the rod (`FishingRod`, `player/fishing_rod.gd`, glb in `assets/equipments/`) in the right hand and plays the player's clips: `fishing_waiting` (cast, waiting, bite) → `fishing_reeling` (reel minigame) → `fishing_reeled_successful` / `_failed` / `_empty` as it ends (the player is held for the clip's length, see `OUTRO_LENGTH`). The line leaves the rod's tip. Where the rod sits in the hand is `rod_offset` / `rod_rotation_deg` / `rod_scale` in `player/hand_grips.tres`.
- Fish models: `FishModel.build(id, color)` (`fishing/fish_model.gd`) draws every species from primitives with the project toon shader and outline; each species is an entry in `SPECS` (body shape, belly/fin colours, one pattern, extras like whiskers, snout, lantern, spikes). A new fish just needs a `SPECS` entry (or it gets the default fish).
- Fish sizes: every catch rolls a size multiplier (`FishCatalog.roll_size()`; mostly ~1x, rarely Tiny to Colossal) that the bag remembers per fish (`"sizes"` on the stack, `ItemData.sized`). Fish are `holdable`: the bag's "Hold up" button runs `HeldItem` (`core/held_item.gd`), which plays the item-get pose with a `FishModel` over the head; moving, jumping, getting hit or fighting puts it back.
- Side quests so far: Yule's Ball, Goo for Marta, The Overgrown Ledges, Fenn's Fish Stew (fishing: 3 perch for Fenn by the lake, `dialogue/npcs/fenn.dlg`), and The Missing Cat (Mrs. Vael, `dialogue/npcs/vael.dlg`). The cat quest is clue-hunting built from `QuestProp` (`world/quest_prop.gd`): an NPC that only exists while its `show_when` flags are set, hides on `hide_when`, drops to the ground and gets a placeholder look per `kind` (`world/quest_prop_visuals.gd`) until it has a model. Three clues found in order (`cat_clue_1..3`: paw prints, fur, bun; each appears once the previous is found) reveal Biscuit on the hilltop; picking him up sets `cat_found`, and Mrs. Vael completes the quest.
- A quest starts when its `start_flag` is set (empty = from the start of the game) and its `requires_quest` is done. `QuestTrigger` (`world/`) sets `reached_<place_id>` when the player walks in. Active quests are listed in the inventory's Quests tab, main first (there is no on-screen tracker).

## Hotbar and abilities
- `abilities/`: `AbilityData` (effect, cooldown, stamina cost, price), `AbilityLibrary` (catalog: Heal, Air Step, Guard Up, Shockwave, Orb Stack, Dash, Slam, Lantern Pulse; each spends stamina, see `PlayerStats`), `AbilityRunner.activate()` does the effect.
  - Dash: an instant horizontal speed burst in whatever direction is held (facing, if none is) — usable on the ground or in the air, decays back to normal speed on its own through the existing ground/air friction, no new state needed.
  - Slam: airborne-only; drops the player into the same `PoundState` fall as a manual ground-pound (`crouch_pound`), but the touchdown also hits everything within its radius. `Player.pound_landed` (emitted the instant `PoundState`'s fall connects with the floor) is what lets `AbilityRunner` land the AoE exactly on impact without `PoundState` needing to know abilities exist — it connects to the signal one-shot when the ability activates, and only a slam-triggered pound ever does; a manual ground-pound never fires it.
  - Lantern Pulse: a wide, no-damage stagger (same `Arena`/radius pattern as Shockwave) — opens a fight up before a real hit, doesn't need the lantern to be lit.
- `inventory/hotbar.gd` (`Game.hotbar`, saved per slot): 6 slots — keys **1-3 abilities, 4-6 consumables** (fixed keys, not rebindable). Assign from the inventory (**Tab**) Items/Abilities tabs; abilities are earned through quests and the story, not sold in shops (an ability with a `price` above 0 would show up in shops again).
- `ui/widgets/hotbar_bar.tscn`: the HUD strip (cooldown wipe, item counts); a display-only copy sits at the bottom of the inventory screen.

## Gore and death
When the killer fish catches the player, the body bursts (`Player.gore_death()` → `world/gore_burst.gd`): blood spray and mist, flying chunks of meat, bone and outfit scraps that bounce and leave splats, a stain spreading on the water, a red flash. The fish lingers 1.8 s over the remains (`KillerFish.FEAST_TIME`). Tune counts and colors via the constants at the top of `GoreBurst`. Other deaths are unchanged.
Enemies burst the same way when defeated (`Enemy._burst_on_death()`), scaled by their `size` and with scraps in their own color; this replaces their death animation. Tune with `Enemy.GORE_SIZE_PER_UNIT`.
Every player death now gores too (`Player._begin_death`). **Settings > Accessibility > Gore** (`accessibility/gore`, default off) switches all gore on; off keeps the plain death animations for the player, enemies and killer fish.
Gore color is per enemy: `EnemyData.gore_color` (transparent = red). The green slime bursts into green goo, with green chunks instead of meat and bone.
After the player dies the music distorts and its pitch lurches between random values until respawn (`Music.warped`, tuned by the "Death Warp" exports in `core/music_player.gd`).
Fish sell for more the bigger they are (`FishCatalog.price_mult`, size^1.5; shop and inventory show the real totals). The killer fish rumbles (a synthesized low hum plus a camera shake) when you're within `rumble_radius`, building up as it hunts you.

## Assets and textures
The 47 furniture models in `assets/blender_stuff/Cute_Furniture_Free_glb/Separate_Assets_glb/` no longer each embed their own copy of the (identical, 1024x1024) texture: they point at the one shared `Cute_Furniture_Free_Textures_4.png`, so it imports and ships once. After pulling, let Godot re-import the folder.
Textures that several models used to embed separately (houses, windows, doors, trees, rocks, grass, characters) now live once in `assets/shared_textures/` (the furniture one stays next to its models) and the `.glb` files reference them. Re-export a model from Blender as usual; Godot re-imports. Names there include a short content hash.

## Water splash and effects
Fall speed streaks start later (`FallEffects.streak_start_drop`, 14 m; the stretch still starts at 7 m) and are wiped away from top to bottom when the fall ends (`wipe_time`, `wipe_height`).
Redesigned (`player/water_splash_fx.gd`): a crown of pointed water petals that shoots up and slumps, a white foam flash, two crisp ripple rings, round droplets in arcs, and a central jet for big falls. Sizes are `PlayerEffects.WATER_SPLASH_EXIT/ENTER/BIG`; colors are the constants at the top of `WaterSplashFx`. Footstep splashes are unchanged.

## Foliage
Chesburg has a `LevelAmbience` (the grassland bed, daytime only via `day_only`; `sounds/Ambience/grassland.ogg`). Bushes rustle with four randomly picked takes (`sounds/SFX/others/bush_rustle_*.wav`) when you walk into them and, quieter and not too often, when a breeze (`WindGusts`) sweeps across the ones near you; see `FoliageWind`'s `RUSTLE_*` and `BREEZE_*` constants.
The sway and the gusts are worked out in `shading/foliage_wind.gdshader` itself (its `gust_field()` mirrors `WindGusts`; keep them in sync), so only bushes run a script each frame, and only near the camera. Grass and flowers flatten and lean away from your feet, bushes shake, and all three kick up blades, petals or leaves (`player/foliage_steps.gd` + the `step_bend`/`rustle` parts of `shading/foliage_wind.gdshader`). Props with a `FoliageWind` child opt in automatically by name (grass / flower / bush / berry; trees and terrain don't). The player's position reaches the shader through the `foliage_pusher_pos` / `foliage_pusher_radius` global shader parameters (in `project.godot`).

## Fantasy interiors

`world/fantasy_interior.gd` (a `@tool` node, `FantasyInterior`) dresses a room as a cosy fantasy home from its `room_size`: hearth with a stew pot and flickering fire, bookshelves, pantry shelf, dining table, wardrobe, window, pictures, plants, a candle ring and drifting dust motes. Pieces are built in `world/interior_parts.gd` (`InteriorParts`, shared helpers in `HouseParts`); `skip` leaves parts out. It shows in the editor but is never saved into the scene. `layout` picks CAT_LADY / BAKERY / KIDS_HOME (Mrs. Vael's, Marta's and Yule's houses: `house_2_interior.tscn`, `house_4_interior.tscn`, `house_5_interior.tscn`; Vael, Marta and Biscuit's bed live inside now, while Yule stays outside and her house is empty), SHOP (the shopkeeper's store, `house_6_interior.tscn`: counter, goods shelves, barrels, crates), HOME (the player's cottage, `house_1_interior.tscn`) or HALL (the mayor's study with side shelves, banners, a shield, candelabras and a runner, `house_3_interior.tscn`; its desk, chair and mayor stay hand-placed in the scene).

## Fire

Every fire shares one look (`world/fire_fx.gd`, `FireFx`): hand-painted, stylised flame cards (`shading/flame.gdshader`: a wobbling teardrop in hard colour bands with brush-streak edges and a dry-brush tip, upright billboards) plus rising ember flecks like the staff's burn (yellow -> orange -> red). Used by the hearth and candles (`world/interior_parts.gd`) and by the burn status on enemies (`combat/status_fx.gd`). Palettes (`PALETTE_FIRE`, `PALETTE_CANDLE`) and the shader's `fatness`, `speed` and `wobble` tune the look.

## The living world

Everything that makes Chesburg and the well feel alive is a small, separate piece: add, remove or retune each on its own.

### The world map: Chesburg → Outskirts → Desert Town

Three open-air levels, each its own scene, joined by walk-through `RegionGate`s (the same
iris wipe as a door):

- **`world/chesburg.tscn`** — the town. Its west gate (`FieldGate`) leads to the Outskirts (into the Gatewood).
- **`world/outskirts.tscn`** — the countryside round the town gate: a valley about 500 x 520 m
  with an uneven outline (bays hold the mountains), built from the same terrain blocks as
  Chesburg in tiers. It is ringed by a range of tall block peaks (70-145 m: broad front walls
  with higher parts set back behind them, strata of grass along the cliffs, snow on top; rock in
  the north and west, sandstone round the basin) with foothills, a far higher range behind it for
  the skyline and an invisible wall behind that. Leaving Chesburg you don't see any of it yet:
  you come out inside Chesburg's hill, in **the Gatewood** (`tools/level_gen/gatewood.py`), a
  walled-in wood under cliffs of 40-70 m with the range above them: a forest maze of hedge walls
  too tall to get over (a pound jump tops out at 6.25 m; they're 8.6 m and more), three slimes,
  a chest at its far dead end; then the Hollow, a 7 m pit crossed on pillars (hops, a long jump
  and a pound jump with `TutorialHint`s, loose rock, a plank bridge, a mushroom up to a perch
  with a chest; a ladder back up if you fall, a checkpoint where you start it), and down off a
  ledge to the old gate (a `TownGate` with `open_both_ways`), which opens onto the valley. The
  old road beside the maze runs straight from Chesburg's gate to the old gate, but its plank
  `BarredGate` (`world/barred_gate.gd`) is barred from the old gate's side: lift the bar once
  and it stays open (story flag `gatewood_shortcut_open`), the quick way in and out from then
  on. Chesburg's gate at the top of the Gatewood is a real `TownGate` standing where its vista
  would draw Chesburg's (its `FieldGateArch` is in `no_vista`). North (y 0): the meadow by the
  old gate, the NW woods (shelves up the west side of Chesburg's
  hill to an alcove) and the NE mushroom forest (giant bounce mushrooms up to a treetop walk of
  rock stumps and plank bridges). Up a ramp, the plateau (y 4) with a fenced farm. The river
  gorge (water 7 m down; banks, ladders, stepping stones, fishing `river`) runs out from under
  Grey Peak and is crossed by the road's stone bridge, a rope bridge upstream and a broken bridge
  downstream whose old piers you hop across; it flows east into a lake whose far shore is the
  range's cliffs (beaches, stairs and ladders down, Heron Isle, a ferry to Tower Isle and its
  19 m ruin, a path of stone pillars, fishing `lake`). South of it the hills (y 4: camp, crag),
  then the dry plains (y 0): a ruined watchtower, a rock arch over the road, an old fort (walk
  the walls, ladders up the corner towers) and two mesas joined by a plank bridge. Down into
  the sand basin (y -3), walled off from the plains by a sandstone rim too tall to get over
  from either side, so the road down the Sandgate's ramp is the only way in or out (the canyon
  to the desert is beyond it): dunes, cacti, an oasis pool with palms, a third mesa with a lift, the
  hoodoo forest (hop up twelve pillars to the Needle) and the great arch over the road (ledges
  up its west leg), ending at a canyon pass into the desert.
  Between the landmarks the way is enclosed (`tools/level_gen/passages.py`): banks of rock and
  overgrown hedge, trees on top, line the paths and the road, so each landmark opens up at the
  end of a lane, a cutting or a canyon: **Twinwood Lane** and **Toadstool Glen** from the gate's
  meadow to the Twins and Toadstool Peak, the **Grey Cut** across the plateau, the **Narrows**
  down off the hills to the arch, the **Sandgate** (a sandstone slot) down off the plains, the
  **Dry Wash** on to the great arch, and the **Boulder Gully** up to the West Ridge. Paths that
  join one get a gap in its banks; set pieces and climbing routes keep their ground.
  Four mountains have a platforming route up them, each move checked against the player's
  reach and played through with the real player (see tools/level_gen/route.py). Each is a
  cluster of rock columns, each turned and set off its own way: sheer cliffs from foot to top on
  some sides, terraces at all heights on others, side towers, an arch, needles, buttresses,
  jutting roofs and strata; the climb goes up the faces on ledges and ribs and over the
  terraces between them. **Grey Peak** (126 m, the long one: ledge pillars, a vine to the
  first terrace, sheer steps for a pound jump, the *Grey Peak Shoulder* checkpoint, a long jump,
  loose blocks, a vine across a gap, the *Grey Peak Eyrie* checkpoint, an updraft up a 27 m
  cliff, a knife-edge, more loose rock, a last sheer step); **the West Ridge** (95 m, long north
  to south: a long jump, a vine and two updrafts up to terraces, loose rock, sheer steps, the
  *West Ridge Saddle* checkpoint, the crest); **the Twins** (up the west spire, 74 m, on
  giant mushrooms and vines, across a plank bridge in the sky to *The Sky Bridge* checkpoint on
  the east spire and up that, 92 m); **Toadstool Peak** (82 m, bounced up from terrace to
  terrace by giant mushrooms).
  A dirt path leads from the road to each one's foot. Sixteen chests, one at the end of each
  climb. Slimes in the north, spinners and piercers further south. Checkpoints: *Gorge Camp*,
  *Grey Peak Foot*, *Lakeside*, *Old Fort*, *Dune Oasis* and the four on the mountains.
  Arrivals: `from_chesburg`, `from_desert`.
- **`world/desert_town.tscn`** — the main quest's destination, a town on terraces. You come out
  of the canyon high up (y 8) onto a lookout over the town (the `TownArrival` QuestTrigger sets
  `reached_desert_town`) and walk down a long causeway ramp to the plaza (y 0): adobe houses
  ring the town's dry spring, the market runs along the east (stalls, crates, bunting, Tarek in
  the shade). A grand stair climbs to Mayor Cox's domed house on the south terrace (y 8). The
  west terrace (y 4) has more houses and is reached by a stair, or from the flat roofs of the
  two houses below it (outside stairs up, plank bridges across). A watchtower by the plaza has a
  ladder to its roof; cliff dwellings with doorways and ladders climb the east wall to 15 m.
  Chests: the tower roof, the top dwelling, the far corner of the mayor's terrace. Delivering
  the water spirits (`delivered_water_spirits`) swaps the spring's cracked bed for water
  (`FlagVisibility`). Its own lighting: `LevelEnvironment` with `world/desert_lighting.tres`
  (warmer sun, sandy haze). Checkpoint: *Desert Town*. The three villagers (Mayor Cox, Ama,
  Tarek) are capsule stand-ins until they have models; their talk is in
  `dialogue/npcs/desert_mayor.dlg`, `ama.dlg`, `tarek.dlg` and their barks in `data/barks.cfg`.

**Climbing pieces** (both `@tool`, rebuilt live):
- `Ladder` (`world/ladder.gd`) — a wooden ladder on the climbable layer (like the vine walls):
  walk into it to climb, and you pop over the top. Stands on y = 0, back against -Z, climbed
  from +Z; make it reach a little past the ledge.
- `PlankBridge` (`world/plank_bridge.gd`) — a rope-and-plank footbridge from its origin along
  +Z (`length`, `width`, `rise` for a gentle slope, rope rails).
- `MovingPlatform` (`world/moving_platform.gd`) — a stone slab that glides `travel` away and
  back (a ferry sideways, a lift upwards) over `period` seconds, resting `pause` at each end;
  `phase` puts neighbours out of step. Its top is at its origin, and it carries the player.
- Giant mushrooms: a `PlayProp` set to MUSHROOM, scaled up, with a higher `mushroom_bounce`
  (the Outskirts' are 2.2-2.8x with 1.9: about 10 m of bounce).
- `CrumblingLedge` (`world/crumbling_ledge.gd`) — a loose block of rock (`size`, its top at the
  origin): a terrain cube like the cliff's, but bare and a shade paler. Stand on it and it
  shudders for `delay`, then drops (not solid) and grows back after `respawn`. `reset()` puts it
  back at once.
- `Updraft` (`world/updraft.gd`) — a column of rising wind (`radius`, `height` from its foot):
  while you're in the air in it, it carries you up at `lift_speed`, and pulls you back to its
  middle while you aren't steering. Streaks and leaves rise in it.
For reference when placing climbs (player/player_config.gd): a jump is about 2.25 m high and
clears about 4.8 m across, steps up to 0.6 m are climbed automatically, slopes steeper than
30° make you slide; a pound jump (jump, pound, jump as you land) rises about 6 m, a side flip
about 5 m, a long jump (roll, then jump) clears about 10 m and can't be cut short much, a
jump off a vine kicks you 1.6 m up and 7 m/s away. tools/level_gen/route.py holds these.

**Desert pieces** (all `@tool`, rebuilt live from their exports):
- Terrain: `sand_terrain.glb`, `sandstone_terrain.glb`, `dry_grass_terrain.glb` (with
  collision) and `nocol_sand_`, `nocol_dark_sand_`, `nocol_sandstone_`, `nocol_dry_grass_`,
  `nocol_mud_terrain.glb` (decals), in `assets/world/terrain/`. Same unit cubes as the grass and
  rock pieces; their textures are the original hand-drawn ones recoloured
  (`tools/level_gen/make_terrain.py`), as are the snow caps for high rock (`snow_terrain.glb`,
  `nocol_snow_terrain.glb`).
- `DesertHouse` (`world/desert_house.gd`) — an adobe house: size, an optional upper storey,
  parapet / dome / plain roof, colours, a striped awning, an outside stair to the roof (you can
  climb it), roof clutter, and `house_seed` to reshuffle windows and shutters. Door on +Z.
- `DesertPlant` (`world/desert_plant.gd`) — palm, saguaro, barrel cactus, prickly pear or dry
  scrub; `plant_seed` varies the shape. Looks in `DesertProps` (`world/desert_props.gd`).

**Checkpoints across levels** — every `Spawnpoint` records which level it is in
(`Game.spawn_info`, saved). Loading a save starts in the level of your last checkpoint, dying
takes you back there even from another level, and fast travel lists every checkpoint you've
reached in any level (the ones elsewhere load their level first).

The two new levels were laid out by the scripts in `tools/level_gen/` (see its README);
re-running one overwrites its scene, so if you hand-edit one in Godot, treat the scene as the
source from then on.

### Chesburg

- **Time of day** — `core/world_clock.gd` (autoload `WorldClock`) is the one clock (`day_length` real seconds per 24h; `WorldClock.set_hour(21)` to jump while testing). `world/time_of_day.gd` (drop into an outdoor level) re-tunes Main's sun and sky from keyframe tables: dawn, day, dusk, a moonlit night with stars and a moon (`sky_painted.gdshader`). Walking into a house hands lighting back to the interior grade; the clock keeps running.
- **Lanterns** — `NightLamp` (`world/night_lamp.gd`) makes emissive glass and lights glow after dusk; `HouseExtras` (`world/house_extras.gd`) hangs a lantern, bunting, laundry, a market stall, crates, a wood pile, wind chimes, a notice board, bird perches, and chickens on the houses. **What each house gets is the `PLAN` table at the top of that file.** Each prop is a `PropSlot` node under an `Extras_N` node beside its house: in the editor click it in the 3D view (or the scene tree), move/rotate/delete/duplicate it and save the scene (HouseExtras then leaves that house alone; its "Reset extras" button lays everything out again from `PLAN`). The builders are in `world/house_props.gd`, shared plumbing in `world/house_mount.gd`.
- **Notice board** — its notes follow story flags (`FlagVisibility`): "LOST CAT" until `cat_found`, then "BISCUIT IS HOME!".
- **Shop hours** — `Door.open_from` / `open_to` (WorldClock hours). Closed, the prompt says so and the door shows when it opens.
- **NPC routines** — add `NpcSchedule` as a child of an NPC with `ScheduleStop` entries (from hour → stand / wander / go indoors, at a Marker3D or a door's spawn point). NPCs walk there, wander their yard, head home at dusk, stop and look at you when you come near, and are placed straight at the right spot when a level reloads. `quest_flag` / `quest_done_flag` keep a quest giver outside while their quest is open.
- **Barks** — `NpcBarks` child + `data/barks.cfg`: a line floats above the character when you walk past, by time of day or story flag.
- **Stomp** — `NpcStomp` (`world/npc_stomp.gd`, built on the reusable `StompZone`), auto-attached to every `NPC` and `ShopKeeper`: land on a character's head to bounce off (`Player.bounce_off_head`), with a squeak (`toy_squeak.wav`, random pitch), a squash pop, and a random line over their head. Lines: the `stomp` key in the character's `data/barks.cfg` section, else the shared `[Stomp]` section.
- **Interactive props** (all placed under `Props/Interactives` in `chesburg.tscn`; `PlayProps` holds the looks):
  - `Smashable` (`world/smashable.gd`) — anything that bursts on a ground-pound from above or a dive / long jump / roll from the side (a roll needs less speed). `PlayProp` extends it (POT / CRATE / BARREL); every existing crate and barrel (market clusters, the well's crates, shop interiors) is retrofitted with `Smashable.make()`, so all of them break into physical rubble (`Debris`: planks or shards that fly, tumble, settle and shrink away; they never collide with the player). Drops `data/drops.cfg` lists under `[prop_pot]`, `[prop_crate]`, `[prop_barrel]` (`gold` is a valid key, and likely: 80–85%). Gold spills out as coins (`GoldBurst`, `world/gold_burst.gd`) that scatter over the ground, then all fly to the player in a stream, each chiming `pickupCoin.wav` a step higher in pitch as it's collected. `GoldBurst.spawn(node, position, amount)` works for any other source of gold too: quest rewards use `GoldBurst.give_to_player(amount)` (coins burst from just above the player and fly back in), and selling in the shop plays `GoldBurst.chime(node, amount)`, the rising chimes on their own. Coins still out when the burst leaves the tree (a level change) are counted anyway. MUSHROOM is a big bounce pad (a `StompZone`).
  - `KickableProp` — a ball and buckets on their own physics layer; run into them and they fly (the player is never blocked).
  - `Pettable` — cat, hen, bird and koi (`CritterVisuals`): press interact for a heart, a noise and a little word.
  - `Seat` — bench or log: sit to rest (time runs faster via `WorldClock.rest_scale`, health comes back); stand with Jump or when hurt. A log with `requires_fire` only works while its `Campfire` is lit.
  - `TownBell` — ring the bell in the square; it goes through `BellCall` (so it is muffled indoors), sends a shockwave and startles nearby NPCs. Doesn't touch the story-bell flags.
  - `Gatherable` — moss, glow shards, old coins and spider silk in the well (the four materials that had no source); they grow back after `respawn_hours` of game time.
- **Bestiary** — press **B** (rebindable) for the `Bestiary` screen (`ui/bestiary.gd`), in two tabs (arrow keys or click to switch). *Creatures*: every enemy listed in `data/bestiary.cfg` (name, habitat, blurb, tip: edit that file to add one). An unmet creature shows as ???; seeing one (it appears in the field, or you enter a fight with it) reveals its name, home and blurb, and defeating one reveals its health, drops and tip. `BestiaryLog` (`bestiary/bestiary_log.gd`, on `Game.bestiary`, saved with the game) counts seen and defeated; health and drops are read from `EnemyLibrary` and `data/drops.cfg`, so they can't go stale. *Fish*: `FishLog` (`fishing/fish_log.gd`, on `Game.fish_log`) records every catch (count, biggest / smallest per species); uncaught fish show as ??? with a hint of their water. The catch message adds *New species!*, *New record!* or *Smallest yet!*.
- **Economy** — deliberately low numbers: a coin is 1 gold. Typical income: a smashed pot ~1.4, crate ~1.5, barrel ~2; an enemy 4–12 (plus drops worth ~2); an average fish ~4 (a fish's price is its base `sell_price` times a size multiplier, capped at 6x); quests 15–50 (all six pay 157). Typical prices: bread 2, potion 8, greater potion 20, spirit elixir 50, armor/shields/weapons 6–40, backpacks 15 / 45 / 100. Each lives where its thing is defined: `data/drops.cfg` (props and enemies, `gold = [chance, min, max]`), `ItemLibrary` (item buy/sell prices, bags), `EquipmentLibrary` (gear), `QuestLibrary` (`reward_gold`), `FishCatalog.PRICE_MULT_MAX`. To rescale everything, keep those in step (income and prices were scaled together).
- **Enemy coins** — an enemy's `gold = [chance, min, max]` line in `data/drops.cfg` makes its gold spill out where it falls as coins that scatter and fly to the player (`GoldBurst`, see Interactive props), even while the fight ends.
- **Fishing variety** — each `FishCatalog` entry can list `areas` (the `fish_area` set on a `WaterVolume`: `river`, `lake`, `well`) and `times` (`WorldClock.period()`). Lake and river hold different fish, some only bite at night or in the morning, and the well has three of its own (blind cavefish, glow guppy, spirit koi).
- **Animals** — `Birds` (flock on the `bird_perch` points, flee when you approach) and `Chickens`; all built from `CritterParts`. Chickens have a looping clucking bed (two layered loops, quiet, only by day) and squawk when they scatter (`chicken_clucking_*`, `chicken_scatter_*`); the flock gives one wing-clatter (`bird_flock.ogg`) when you startle it off a roof. Played through `SpatialSfx` (`world/spatial_sfx.gd`).
- **Wind** — cloth (`cloth_wind.gdshader` + `ClothSway`) and `WindChimes` follow the shared gust field (`WindGusts`), like the grass and signs.
- **Sound** — `AmbienceLayers` fades in crickets at night (the day bed, birds included, is the level's grassland ambience); `SpatialOneShots` plays a hammer or an axe from a place during working hours. The audio is synthesised: `sounds/Ambience/crickets_loop.ogg`, `sounds/SFX/others/hammer_tink.ogg`, `wood_chop.ogg`, `chime_1-4.ogg`.
- **Night extras** — `NightOnly` (fireflies only after dark, dust motes only by day), `Campfire` (lit after dark; Henry sits by it in the evening).
- **Chimney smoke** — `SmokeSchedule` (`world/smoke_schedule.gd`, built into every smoking chimney): cold while the house sleeps, a thin wisp when it wakes, thicker at meal times; each house's hours are the `PROFILES` table at the top of that file (the baker rises early).
- **Shop life** — `ShopLife` (`world/shop_life.gd`, under `Buildings`): an OPEN / CLOSED board hangs from the shop's name sign (its own pendulum, door-mounted fallback if there is no sign) and flips with the door's hours, and the stall, crates and barrels outside are carried out in the morning and taken in at dusk (`goods_from` / `goods_to`; their collision is off while away).
- **NPC poses** — an `NPC` can have `walk_animation`, `sit_animation` and `look_animation` clips next to `idle_animation`; a `ScheduleStop`'s `rest_pose` (IDLE, SIT, LOOK) picks what the NPC does while standing at it, and walking switches to the walk clip (no code bob then). Talking and noticing the player use idle. Henry: wanders staring at his pack by day, sits by the fire from 18:30.
- **Neighbour chats** — `NpcChat` (`world/npc_chat.gd`): two NPCs walk to either side of a meeting spot, face each other and trade lines (`data/chats.cfg`) in a window of the day, once both quests are done (`require_flags`). Henry and Fenn meet at `NPCs/Routes/ChatSpot_HenryFenn` from 15:00 to 17:30; move that marker if a path is blocked (the output says so). `NpcSchedule` has `begin_chat` / `end_chat` for this; `NpcBarks.say()` shows the lines.
- **Jumping fish** — `FishJumps` (`world/fish_jumps.gd`, `Props/LakeFish`): fish leap out of the lake with ripple rings, spray and a soft plip, mostly at dawn and dusk. Point `volume_path` at another lake's WaterVolume to add more.

### Merged prop meshes (performance)
Procedural props are built from many little `HouseParts` / `PlayProps` meshes, and each one is a draw call (plus one per sun shadow split). `MeshMerge.merge(root)` (`world/mesh_merge.gd`) folds the static toon parts under a node into one mesh, with each part's colour baked into its vertices (the toon shader's `use_vertex_color` + `vertex_color_is_srgb`). It is opt-in per builder: the town gate (and each door leaf), prop slots (except notice boards and chickens), swinging signs, smashables, kickables, seats and gatherables call it. Don't call it over plain `Node3D` pivots a script turns later (a bell, a critter's head); a subtree can opt out with the meta `no_merge`. Cloud shadows bake each cloud into one shadow-only mesh the same way.

### Draw distance and shadow budget
`DrawDistance.apply(level)` (`world/draw_distance.gd`) runs on every level Main loads. Small things stop drawing past a distance that grows with their size (under 0.5 m: 35 m, under 1.5 m: 60 m, under 4 m: 110 m, bigger: always), and parts under 0.25 m cast no sun shadow. An instanced scene (a house model, an NPC) is sized as one object, so its pieces never vanish separately. Placed props (instanced scenes: trees, carts) also stop at 180 m under 12 m (`PROP_TIERS`), except terrain under a `TerrainBatch` root. Opt a node out with the meta `always_draw`, or give it its own visibility range. The KillerFish's body hides and stops posing beyond 45 m (`EldritchBody.AWAKE_DISTANCE`). Smashables and stomp zones only run their per-frame check while the player is inside their area. Graphics settings have a Shadow Quality option (Low: 2 cascades, Medium: 4 unblended, High: 4 blended, the default). Procedural spheres, capsules and tori set low segment counts (`HouseParts.sphere_mesh()`); Godot's defaults are thousands of triangles each.

### Loading a level without freezing
Main swaps a level in over several frames, behind the loading screen, so its spinner keeps
turning: the old level is freed a frame on its own; the new one is added with `BuildQueue.active`
on, so the code-built props (`DesertPlant`s, `TownGate`s, `PlayProp`s, `FoliageWind` setup) queue
their builds instead of making them on the spot, and `BuildQueue.drain()` runs them a slice of
milliseconds a frame; then the passes over the whole level (DrawDistance, the toon swap,
TerrainBatch, Occluders) get a frame each. Desert plants also share their shapes: 8 per kind,
built once and copied at each plant's own size (in the game, not the editor). A new code-built
prop that's slow to build should hand its `_ready` build to `BuildQueue.defer_or_run()`.

### Occlusion culling
`Occluders.apply(level)` (`world/occluders.gd`, run by Main after TerrainBatch) turns every solid
terrain cube big enough to hide something (2 m thick and 4 m across or more: cliffs, ridges, the
Gatewood's walls, floor slabs) into a box in an `ArrayOccluder3D`, one per 128 m patch, so
anything wholly behind rock isn't drawn (project setting
`rendering/occlusion_culling/use_occlusion_culling` is on). Cubes under a script or a physics body
(they may move) are left out, as is anything with the meta `no_occlude`. In the Gatewood's arrival
yard it takes the frame from about 1,100 objects / 1.35 M triangles to about 90 / 70 k. Grass and
flower tufts (FoliageWind) don't cast sun shadows: the shadow pass would draw every one of them
again for a smudge nobody sees.

### Batched terrain
Generated levels are built from hundreds of copies of the same few terrain cubes. `TerrainBatch.apply(level)` (`world/terrain_batch.gd`, run by Main on every level after the toon materials) turns the copies of one cube under a node in the `batch_terrain` group into one `MultiMeshInstance3D` per 128 m patch: same look, same collision (the originals stay, hidden), far fewer draw calls (the Outskirts' Terrain node is in the group). Pieces with their own draw distance and lone copies are left alone. A mesh that moves on its own opts out with the meta `no_batch` (a `CrumblingLedge`'s cube does). Don't put anything else that moves or toggles its visibility under such a node (`Updraft`s and `MovingPlatform`s are fine: they're not cubes).

The same goes for wind-swayed foliage: `FoliageBatch.apply(level)` (`world/foliage_batch.gd`, run by Main right after TerrainBatch) turns every copy of one grass, flower or tree model (anything with a `FoliageWind`, bushes aside) into one `MultiMeshInstance3D` per patch (40 m for tufts, 96 m for trees) with one shared wind material. Each copy's own height and tint ride in its per-instance custom data (the shader's `batched`), so it sways, gets trampled and keeps its TreeVariation tint as before; the originals stay, hidden, so FoliageSteps still finds them. Grass and flower patches stop drawing 80 m from their middle (`TUFT_RANGE`). Bushes stay as they are (their rustle is set per bush). A mesh opts out with the meta `no_batch`.

### Vistas: each zone seen from the others
Chesburg, the Outskirts and the Desert Town are three separate scenes (see "The world map" above), so without help, standing at a town's wall and looking past it shows nothing — the next zone simply isn't loaded there. Vistas (`world/vista/`, baked offline by `tools/vista/bake_vistas.gd`) fix that where one zone's gate faces another's (today only Chesburg's: the Desert Town's canyon is a closed corridor on both sides, which hides the change of level better and costs nothing to draw): a flattened, unwalkable copy of the far zone's real geometry, carried into the near zone's space so it lines up with where that place actually is, and loaded as a normal part of the scene.

- **`VistaLink`** (`world/vista/vista_link.gd`) marks the shared point between two levels — the same physical spot in both, +Z pointing out of its own level toward the other (reuse the real gate's own transform where one exists, as `chesburg.tscn`'s `OutskirtsLink` does with `FieldGate`). `VistaLink.carry(from_xf, to_xf)` gives the `Transform3D` that carries geometry from one level's space into the other's.
- **`VistaBounds`** (`world/vista/vista_bounds.gd`) marks a level's own ground as an x/z polygon, so a vista baked into that level knows not to draw under it. Keep these roughly matched to the real building footprint (`outskirts.py`'s `CHESBURG_FLOOR`, also used to keep the Outskirts' own range and far-ground from generating on Chesburg's floor in the first place) — a bounds polygon smaller than the real footprint risks a vista chunk poking through a real building at the seam.
- **`VistaSlot`** (`world/vista/vista_slot.gd`) loads a baked `.scn` as a child at `_ready()` and marks itself `always_draw` so `DrawDistance` leaves the whole baked chunk alone rather than trying to cull it like a prop; nodes that shouldn't appear in anyone's vista (critters, cloud-shadow planes, anything that moves or depends on its own local origin) go in the `no_vista` group and the baker skips them.
- **`tools/vista/bake_vistas.gd`** (run headlessly via `tools/vista/bake_vistas.tscn`) does the actual work for each `VistaLink` pair: loads the source level for real, walks its static `GeometryInstance3D`s, drops anything too small to matter at its distance from the link (stricter for vertex-heavy "busy" meshes like grass clumps, so foliage doesn't dominate the vertex budget), drops or clips anything that falls inside the target's `VistaBounds` (a big flat slab like a far-ground plane or a lake is cut to the target's outline instead of dropped outright, so there's no gap at the seam), swaps wind-swayed shader materials for a plain static equivalent (merging destroys the per-mesh local origin wind sway depends on, and a vista that far away shouldn't visibly rustle anyway), and merges what's left by look (materials that draw the same count as one, even as separate copies) into a handful of large chunks per 96 m grid cell (a bake can set its own `chunk`: Chesburg's, only ever seen from far off, is one big one) so ordinary frustum culling does the rest. `VERBOSE=1` prints a per-subpath vertex tally for tuning; `ONLY=<substring>` filters which pairs bake.

Running the baker writes to `world/vista/baked/` (`chesburg_from_outskirts.scn`, `outskirts_from_chesburg.scn`); a level only needs re-baking if the *source* zone's geometry near the link point changed, not every time anything anywhere changes. It's a one-way, point-to-point system by design — it makes the view through a specific gate/pass believable, not a 360° horizon everywhere in a level. That's enough in practice because Chesburg is otherwise walled in by its own real cliffs; the only place a vista is needed is the one gap where the wall doesn't close.

### Stepped (choppy) animation

All the ambient animation (chickens, birds, NPC walk bob, signs, lanterns, chimes, weathervanes, flames, cloth, star twinkle, particles) is shown in held poses, like Blender's stepped interpolation: a new pose every 2 frames at 24 fps (12 poses a second, "on 2s"). Movement stays smooth; only poses are held.
The one setting is `STEP_FRAMES` / `FRAME_RATE` in `core/choppy.gd`. Shaders keep a copy of `STEP_SECONDS` (`flame`, `cloth_wind`, `sky_painted`, `foliage_wind`, `water`); update them if you change it.

Every model animation (player, enemies, NPCs, chests, water spirits, menu hero and portraits) plays in held poses too: call `SteppedAnimator.attach(animation_player)` (`core/stepped_animator.gd`) on any new `AnimationPlayer`. Squash and stretch (`SquashModifier`, `talk_pop`) is deliberately left smooth.

### Night windows

`WindowGlow` (next to `HouseDressing` in `chesburg.tscn`) drives the houses' window-pane material: dim glass by day, warm glow from dusk, and each house goes dark at its own bedtime (`bedtime` range, hours past midnight count on from 24). Each lit window also throws a small warm light onto the wall and ground in front of it (`spill_*` exports; no shadows, and only within `active_distance` of the player). It finds the pane material by name (`Material.003`).

### The well

`world/well.tscn` has `WellLights` (crystals breathe in a slow wave and hum softly up close, torches flicker), `CaveGlimmers` (cyan motes orbiting each crystal) and `WaterLife` (ripples, rising bubbles and a few fish in the pool). They find their targets by node name/path (`AccentLights`, `Water`) and are all held in stepped poses via `Choppy`. Dressing props are plain `PropSlot` nodes (`LandingBucket`, `PathBones`, `PathBucket`, `ChestCrates`, `ChestBones`, `LandingRope`, `PathLantern`, `PathPots`, `ChestPots`, `ChestRope`, `ChestLantern`: kinds `BUCKET`, `BONE_PILE`, `ROPE_AND_PLANKS`, `BROKEN_POTS` and `DROPPED_LANTERN` from `world/house_props.gd`) standing on real floor, so move them in the editor like any node.

### Editor-visible dressing
Chesburg's houses are told apart without recolouring (`world/house_dressing.gd`, a node under `Buildings`; per-house choices are the arrays at its top): each house's scale gives a different size and height, chimneys vary in count and style (plain, tapered, round, potted; some smoke), some roofs get a dormer window or a swinging weathervane, and some doors a canopy, porch or step. Parts are built in `world/house_parts.gd` and placed on the roof / wall found by `world/roof_probe.gd`. It runs in the editor too, but the parts are never saved into the scene.

Chimney smoke has a looping crackle (`sounds/SFX/others/chimney.ogg`) and the interior hearth a fire loop (`fireplace.ogg`): 3D sounds that only get loud when you are near, via `HouseParts.add_loop_sound` (silent in the editor).


Shop signs swing (`world/swinging_sign.gd`): the board and chains are a damped pendulum on the rod, pushed out by the shared wind gusts (`WindGusts`), stopped by the wall, and rocked a little by a player running past. Tune `WIND_PUSH`, `DAMPING` and `GRAVITY_OVER_LENGTH` there.

Scripts that the editor-visible dressing (`HouseDressing`, `FantasyInterior`) calls are marked `@tool` too (`HouseParts`, `RoofProbe`, `InteriorParts`, `FireFx`, `SwingingSign`, `ModelUtil`) — Godot only runs a script in the editor if it is `@tool`, so a helper missing it makes the parts silently not appear there.
