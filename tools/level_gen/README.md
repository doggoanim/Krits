# Level generators

Python scripts that wrote the first versions of the open-world levels built from Chesburg's
terrain blocks (scaled `assets/world/terrain/*.glb` cubes, trees, rocks, flowers):

- `outskirts.py` → `world/outskirts.tscn` (the countryside round Chesburg's gate: a valley
  ringed by a tall range, four mountains with platforming routes up them, woods, a gorge, a
  lake, plains, a sand basin and the canyon to the desert; its docstring has a map)
- `desert_town.py` → `world/desert_town.tscn`
- `make_terrain.py` → recoloured terrain pieces and their textures, from the hand-drawn grass /
  rock / dirt ones so the doodles match: the desert set (`sand_terrain.glb`,
  `sandstone_terrain.glb`, `dry_grass_terrain.glb`, their `nocol_` decal versions and
  `nocol_mud_terrain.glb`) and snow caps (`snow_terrain.glb`, `nocol_snow_terrain.glb`). Run
  it with the set to remake (`python3 make_terrain.py snow`): remaking clones fresh glbs.
- `tscn.py` — the small .tscn writer they share.
- `field.py` — `Field`, a 1 m top-down map of everything solid a script has placed (its top
  height and what it's made of: grass, sand, rock...), plus reserved spots (roads, set pieces)
  and water. Scattering asks it for flat, free ground anywhere: a tier, a mountain terrace, an
  island.
- `kit.py` — `Kit`, the building blocks on top of a Scene and a Field: terrain cubes (`box`,
  `layer` = rock body + walkable cap, `tiles` in 50 m pieces, decal `slab`s), ladders, vine
  walls, plank bridges, moving platforms, bounce mushrooms and chests. Everything solid it
  places is stamped into the Field.
- `landforms.py` — built shapes from Kit pieces: `spiral_tower` (a core with a spiral of
  ledges), `stairs`, `pillar`.
- `rock.py` — mountains and the range in the block style: `Block` (one stretched terrain cube,
  turned, from y0 up to y1), `Group`, `put` (writes a block as a rock body with a grass / dry
  grass / sand cap, snow above the snow line). A `Mountain` is a cluster of columns round a
  point, its spine (`massif`: tiers from a broad foot to the spires, each column sized, turned
  and set off its own way, the spine always inside). A column's height isn't chosen up front:
  the climbing route settles it when it steps onto its top, so every terrace is one the climb
  uses; `finalize` gives the rest heights in their tier's share. Because each column holds the
  spine, the columns still standing make a star-shaped outline round it, so the route can
  follow the flank round. `extras` are pieces grown on afterwards where they keep clear of every
  route: side towers (one joined back by an arch), needles, buttresses, roofs jutting out under
  a column's top, strata (thin grass-topped bands along the cliffs) and fallen blocks. The edge
  of a level: `stations` along the outline, `range_peak` (a broad front wall with higher parts
  set back behind it, several ways), `hill`, `offset_loop`, `invisible_wall`.
- `route.py` — `Route`, a platforming route up a Mountain: `hop`(s), `crumbles` (loose blocks,
  `CrumblingLedge`), `ridge` (a knife-edge), `rest` (a big ledge), `long` (a long-jump gap),
  `high` (a sheer step for a pound jump), `vine` (walk into it, or `leap=True` across a gap),
  `mushroom` (a giant one bouncing you up), `updraft` (an `Updraft` column beside a rib of rock),
  `onto` (up onto the top of the column you're climbing by any of those moves, settling its
  height; a walk across the terrace to the next face if it's far), `perch` (start partway up,
  off a bridge), `top_out` (on to the summit). Ledges and ribs are blocks jutting out of the
  face, built back into the rock however far that is, and standing on whatever's below when
  it's close. Each piece is placed round the flank by the gap you ask for and checked as it
  goes: the gap and rise against what the move can do (`MOVES`, from the player's real
  numbers), the way across against the mountain and everything already built, no new piece in
  the way of a jump already made or the headroom over a ledge; a piece that doesn't fit is
  tried again a little differently, and a mountain whose climb doesn't work out is laid out
  again. Nothing is written until the route `commit`s. Each link is kept as a test: run a
  level script with `ROUTE_TESTS=<file.json>` set and it writes them all out, for a harness
  to play with the real player (take off where it says, do the move, see where you land).

**Running a level script overwrites its .tscn**, including anything moved or added in the
editor since. Once you start hand-editing a level in Godot, treat the scene as the source and
these scripts as a reference for how it was laid out. Everything is seeded, so a run without
code changes gives the same level. Run with `python3 tools/level_gen/outskirts.py` (needs numpy).

The Outskirts keeps its hand edits: `outskirts_edits.py` lists nodes removed or moved in the
editor (found by parent and original position, so renumbering doesn't matter) and
`outskirts.py` applies them as it writes the scene, reporting any it can no longer find. Add an
edit there to keep it across reruns.

## The Gatewood

`gatewood.py` builds the walled-in wood between Chesburg's gate and the valley, inside
Chesburg's hill (x -48..48, z 118..256); `outskirts.py` calls `Gatewood.build()` where the hill
used to be a solid block, then `enemies()` and `ambience()` once the `Enemies` and `Scatter`
nodes exist. Its maze is carved depth first (re-seeded until the way through is at least 22 of
its 48 cells), then opened up a little; the Hollow's jumps are checked against `route.py`'s
reach as they're placed (an assert fails the run). With `GATEWOOD_TESTS=<file>` the script
also writes every jump (the Hollow's, and the stumps up the maze's raised cell) as JSON, for a
harness to play with the real player, as `ROUTE_TESTS` does for the valley's climbs.

## The well

`well.py` → `world/well.tscn`, the first dungeon (it replaced the hand-built Cyclops version).
Its docstring walks the route room by room: three acts that teach one move at a time (a safe
place to try it, then a room that needs it), the sword, cracked stone to break, a gauntlet that
chains every move, the Water Spirits and a barred gate back to the landing. Rooms are sealed
stone shells (`Well.room`) with doorways cut through both walls of neighbouring rooms
(`Well.door`); the script asserts that no two rooms overlap and checks every jump against
`route.py`'s reach. With `WELL_TESTS=<file>` it writes the jumps out as JSON for a harness to
play with the real player, like the others. The blocks use world-triplanar materials that the
toon pass converts too (`world/world_toon.gd`'s `toon_triplanar` meta), so any size of block
keeps the stone's scale. It has no hand-edit list yet: rerunning it overwrites editor changes.

## Passages

`passages.py` encloses the way between the Outskirts' landmarks: `outskirts.py` makes one
`Passages`, tells it which roads and paths to keep clear (`avoid_lines`), and calls `build(name,
points, half_width, style)` for each stretch of road or path to line, after the range and before
the scatter (so trees, grass and rocks fill in round the banks, and some grow on them). Each
station along the line gets a main block for the corridor's wall, a lower shoulder behind it and
sometimes a knob on top, lower and wider at the ends. A block is left out unless the ground under
it (as it was before any passage) is open valley floor with nothing reserved within a metre, it
stays out of the corridor, the other roads and paths and the passage's `keep` discs, and it keeps
clear of every climbing route; a block that doesn't fit is tried again nudged out, squarer and
shorter. Styles (`STYLES`): `lane` (6-10 m, rock and grass hedges, trees on top, bushes at the
foot), `cut` (9-15 m rock), `slot` (14-22 m sandstone) and `wash` (8-14 m sandstone). The run
prints how many stations of each passage got a bank.

## Vistas

Where a generated level's gate faces another zone (only the Outskirts' Chesburg gate; the desert
canyon stays a closed corridor on both sides), `outskirts.py` also writes a `Vistas` node: a `VistaLink` at the shared gate point (see `world/vista/` and `tools/vista/
bake_vistas.gd` for how that's baked into a believable view of the neighboring zone), a
`VistaBounds` polygon marking the level's own ground so a baked vista doesn't draw under it, and
a `VistaSlot` that loads the baked result at runtime. `outskirts.py`'s `CHESBURG_LINK` and
`CHESBURG_FLOOR` constants are both the link placement and the rectangle `on_town_floor()` uses
to keep the range, foothills and far-ground from generating on Chesburg's floor — keep its
`VistaBounds` polygon matched to that same rectangle (and to its real building footprint) if either changes, or the bake can leave a
seam or let a vista chunk show through a real building. `world/chesburg.tscn` has no generator
(it's hand-authored), so its `Vistas` node is hand-edited directly in the scene instead, reusing
its real gate's own transform for the `VistaLink` so the two stay in sync.

## The way to the Desert Town

Two things lead the player along the main quest's road without a marker, and both are placed
by these generators (and by hand in `world/chesburg.tscn`, which has no generator):

- **`SpiritTrail`** (`world/spirit_trail.gd`): a line of points through a level, from where you
  come in to where you leave toward the Desert Town. While the player carries the water
  spirits, `SpiritGuide` (`player/spirit_guide.gd`) floats them out ahead along it. `outskirts.py`
  writes two under `Trails`: the long way (Gatewood maze, straight from entrance to exit, then
  the Hollow course from `Gatewood.hollow_way`, then the `ROAD` points) and the old road's lane
  (`requires_flag` = the shortcut's flag, which wins once set). `desert_town.py` writes one from
  the lookout to Mayor Cox. Chesburg's runs from the well to the west gate. The trail's line is
  drawn in the editor.
- **`DustPlume`** (`world/dust_plume.gd`): the column of dust over the Desert Town, one per level
  where the town really stands. The Desert Town's sits at its spring, `(0, 20, 0)`; the
  Outskirts' at `(5, 9, -335.5)` (the town's space is the Outskirts' shifted by `(5, -11,
  -335.5)`, its gate meeting the canyon gate); Chesburg's is the Outskirts' one carried through
  the `chesburg_gate` VistaLink pair, at `(-657.5, 11.95, -4.45)` and turned to match. All are in
  `no_vista`, so a baked vista never draws a second one.
