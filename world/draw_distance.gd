class_name DrawDistance
extends RefCounted
## Level-wide drawing budget, applied by Main to every level as it loads (so new levels and
## props get it without doing anything):
##
## - Small things stop drawing past a distance that grows with their size (a coin at 35 m, a
##   crate at 60 m, a cart at 110 m, a tree at 180 m; big things always draw). Past that they're a few pixels
##   anyway, and skipping them saves their draw call and their shadow draws.
## - Tiny parts (beaks, coins, rivets) don't cast sun shadows: each caster is drawn again into
##   every shadow split, and a shadow that small is invisible at the toon scale.
##
## Sizes are world-space bounds (the longest side). An instanced scene (a house model, an NPC,
## a tree) counts as ONE object: all its meshes share the range of its overall size, so a house
## never loses its window frames at a distance. Loose meshes are sized one by one. A node (and
## everything under it) can opt out with the meta `always_draw`; anything that already sets its
## own visibility range keeps it.

## Longest side (m) -> how far (m) it's still drawn. Checked in order; bigger than the last
## entry means no limit.
const TIERS := [
	[0.5, 35.0],
	[1.5, 60.0],
	[4.0, 110.0],
]
## Placed props (instanced scenes: trees, carts, stalls) also get this extra tier on top, so a
## big outdoor level doesn't draw every tree out to the horizon. Terrain under a
## TerrainBatch root keeps the plain tiers: hills and rocks popping out far away would show.
const PROP_TIERS := [
	[12.0, 180.0],
]
const RANGE_MARGIN := 4.0          ## hysteresis, so things don't flicker right at the edge
const NO_SHADOW_BELOW := 0.25      ## parts smaller than this cast no sun shadow

static func apply(root: Node) -> void:
	for child in root.get_children():
		_walk(child, false)

static func _walk(node: Node, in_terrain: bool) -> void:
	if node.has_meta(&"always_draw"):
		return
	in_terrain = in_terrain or node.is_in_group(TerrainBatch.GROUP)
	if node is Node3D and not node.scene_file_path.is_empty():
		_tune_object(node as Node3D, not in_terrain)
		return
	if node is MeshInstance3D or node is MultiMeshInstance3D:
		_tune(node as GeometryInstance3D, _size(node as GeometryInstance3D))
	for child in node.get_children():
		_walk(child, in_terrain)

## An instanced scene: one range for all of it, from its overall bounds.
static func _tune_object(obj: Node3D, is_prop: bool) -> void:
	var parts: Array[GeometryInstance3D] = []
	_collect(obj, parts)
	if parts.is_empty():
		return
	var box := AABB()
	for i in parts.size():
		var b := parts[i].global_transform * parts[i].get_aabb()
		box = b if i == 0 else box.merge(b)
	var size := maxf(box.size.x, maxf(box.size.y, box.size.z))
	for gi in parts:
		_tune(gi, size, _size(gi), is_prop)

static func _collect(node: Node, out: Array[GeometryInstance3D]) -> void:
	if node.has_meta(&"always_draw"):
		return
	if node is MeshInstance3D or node is MultiMeshInstance3D:
		out.append(node)
	for child in node.get_children():
		_collect(child, out)

## `size` picks the draw range; `part_size` (the mesh on its own) decides its shadow.
static func _tune(gi: GeometryInstance3D, size: float, part_size := -1.0, is_prop := false) -> void:
	if not gi.is_inside_tree() or size <= 0.0:
		return
	if part_size < 0.0:
		part_size = size
	if part_size < NO_SHADOW_BELOW and gi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
		gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if gi.visibility_range_end > 0.0 or gi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		return   # set by hand, or a shadow-only caster (cloud shadows) whose shadow lands far away
	for tier: Array in (TIERS + PROP_TIERS if is_prop else TIERS):
		if size < float(tier[0]):
			gi.visibility_range_end = float(tier[1])
			gi.visibility_range_end_margin = RANGE_MARGIN
			return

static func _size(gi: GeometryInstance3D) -> float:
	var box := gi.global_transform * gi.get_aabb()
	return maxf(box.size.x, maxf(box.size.y, box.size.z))
