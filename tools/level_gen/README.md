# Level generators

Python scripts that wrote the first versions of the open-world levels built from Chesburg's
terrain blocks (scaled `assets/world/terrain/*.glb` cubes, trees, rocks, flowers):

- `outskirts.py` → `world/outskirts.tscn` (the countryside round Chesburg's gate: woods,
  mountains, a gorge, a lake, plains, a sand basin and the canyon to the desert; its docstring
  has a map)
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
- `landforms.py` — bigger shapes from Kit pieces: `peak` (a terraced mountain whose way up
  spirals round it: a ledge stair, ladder or vine wall per terrace), `boundary` (the unclimbable
  ranges round a level), `spiral_tower`, `stairs`, `pillar`. Tuned to the player's reach (a
  ~2.2 m jump, 0.6 m auto step, slopes over 30 degrees slide).

**Running a level script overwrites its .tscn**, including anything moved or added in the
editor since. Once you start hand-editing a level in Godot, treat the scene as the source and
these scripts as a reference for how it was laid out. Everything is seeded, so a run without
code changes gives the same level. Run with `python3 tools/level_gen/outskirts.py` (needs numpy).
