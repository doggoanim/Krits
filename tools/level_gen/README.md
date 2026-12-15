# Level generators

Python scripts that wrote the first versions of the open-world levels built from Chesburg's
terrain blocks (scaled `assets/world/terrain/*.glb` cubes, trees, rocks, flowers):

- `outskirts.py` → `world/outskirts.tscn` (Chesburg's gate south to the desert canyon)
- `desert_town.py` → `world/desert_town.tscn`
- `make_terrain.py` → the desert terrain pieces (`sand_terrain.glb`, `sandstone_terrain.glb`,
  `dry_grass_terrain.glb`, their `nocol_` decal versions and `nocol_mud_terrain.glb`) and their
  textures, recoloured from the hand-drawn grass / rock / dirt ones so the doodles match.
- `tscn.py` — the small .tscn writer they share.

**Running a level script overwrites its .tscn**, including anything moved or added in the
editor since. Once you start hand-editing a level in Godot, treat the scene as the source and
these scripts as a reference for how it was laid out. Everything is seeded, so a run without
code changes gives the same level. Run with `python3 tools/level_gen/outskirts.py` (needs numpy).
