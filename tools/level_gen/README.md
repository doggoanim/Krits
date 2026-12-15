# Level generators

Python scripts that wrote the first versions of the open-world levels built from Chesburg's
terrain blocks (scaled `assets/world/terrain/*.glb` cubes, trees, rocks, flowers):

- `outskirts.py` → `world/outskirts.tscn` (the countryside round Chesburg's gate: a valley
  ringed by a tall range, four mountains with platforming routes up them, woods, a gorge, a
  lake, plains, a sand basin and the canyon to the desert; its docstring has a map)
- `desert_town.py` → `world/desert_town.tscn`
- `make_terrain.py` → the desert terrain pieces (`sand_terrain.glb`, `sandstone_terrain.glb`,
  `dry_grass_terrain.glb`, their `nocol_` decal versions and `nocol_mud_terrain.glb`) and their
  textures, recoloured from the hand-drawn grass / rock / dirt ones so the doodles match.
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
- `rock.py` — natural rock, written as `RockMass` nodes (`world/rock_mass.gd`: stacked rings of
  outline points, the top ring its top surface). Wobbly outlines (`outline`, `flatten` for a
  straight side a vine can hang on), `Massif` (a mountain from a (height, radius) profile: one
  smooth wobble all the way up, crags per ring, a lean, every flank kept too steep to walk up),
  `Mountain` (a main massif plus spurs grown on where they keep clear of a climbing route),
  `ledge_rings` / `pillar_rings` (a ledge jutting out of a cliff like a bracket, a pillar from
  the ground), and the edge of a level: `stations` along the outline, `range_peak`,
  `offset_loop`, `invisible_wall`. Every rock is stamped into the Field (its flanks reserved).
- `route.py` — `Route`, a platforming route up a Mountain: `hop`(s), `crumbles` (loose ledges,
  `CrumblingLedge`), `ridge` (a knife-edge), `rest` (a big ledge for a checkpoint), `long` (a
  long-jump gap), `high` (a sheer step for a pound jump), `vine` (walk into it, or `leap=True`
  across a gap), `mushroom` (a giant one bouncing you up to a ledge), `updraft` (an `Updraft`
  column beside a rib of rock), `perch` (start partway up, off a bridge), `summit_rib`. Each
  piece is placed round the flank by the gap you ask for and checked as it goes: the gap and
  rise against what the move can do (`MOVES`, from the player's real numbers), the way across
  against the mountain and everything already built, no two pieces in each other; a piece
  that doesn't fit is tried again a little differently. Each link is kept as a test: run a
  level script with `ROUTE_TESTS=<file.json>` set and it writes them all out, for a harness
  to play with the real player (take off where it says, do the move, see where you land).

**Running a level script overwrites its .tscn**, including anything moved or added in the
editor since. Once you start hand-editing a level in Godot, treat the scene as the source and
these scripts as a reference for how it was laid out. Everything is seeded, so a run without
code changes gives the same level. Run with `python3 tools/level_gen/outskirts.py` (needs numpy).
