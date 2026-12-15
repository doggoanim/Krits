class_name TerrainBatch
extends RefCounted
## Draws a level's terrain cubes in batches instead of one by one. A generated outdoor level
## (see tools/level_gen) is built from hundreds of copies of the same few terrain models
## (rock, grass, sand... cubes stretched to size), and each copy costs its own draw call,
## plus more for its shadow. Here all the copies of one model that sit in the same patch of
## ground become a single MultiMeshInstance3D: same look (each copy keeps its own transform,
## so the textures stretch exactly as before), a fraction of the draw calls.
##
## Opt-in: only meshes under a node in the `batch_terrain` group are batched, and only the
## plain static ones (no draw-distance limit of their own, one surface, not moving; a mesh
## that moves on its own opts out with the meta `no_batch`). The originals stay where they
## are, hidden, so their collision is untouched.
##
## Main calls apply() on every level it loads, after the toon materials are swapped in.

const GROUP := &"batch_terrain"
const CHUNK := 128.0   ## side of a batch's patch of ground (m): frustum culling still works per patch
const MIN_COPIES := 2  ## a lone copy isn't worth a batch
const NO_BATCH_META := &"no_batch"   ## a mesh carrying this meta is never batched

static func apply(level: Node) -> void:
	for root in level.get_tree().get_nodes_in_group(GROUP):
		if root == level or level.is_ancestor_of(root):
			_batch(root as Node3D)

static func _batch(root: Node3D) -> void:
	var groups := {}   # key -> Array of MeshInstance3D
	var first := {}    # key -> [mesh, material, cast_shadow]
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if not _batchable(mi):
			continue
		var mat := _material(mi)
		var p := mi.global_position
		var key := "%d|%d|%d|%d|%d" % [mi.mesh.get_instance_id(), mat.get_instance_id() if mat else 0, mi.cast_shadow,
				floori(p.x / CHUNK), floori(p.z / CHUNK)]
		if not groups.has(key):
			groups[key] = []
			first[key] = [mi.mesh, mat, mi.cast_shadow]
		(groups[key] as Array).append(mi)
	for key: String in groups:
		var list: Array = groups[key]
		if list.size() < MIN_COPIES:
			continue
		var spec: Array = first[key]
		var center := Vector3.ZERO
		for mi: MeshInstance3D in list:
			center += mi.global_position
		center /= list.size()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = spec[0]
		mm.instance_count = list.size()
		var to_local := Transform3D(Basis.IDENTITY, -center)
		for i in list.size():
			mm.set_instance_transform(i, to_local * (list[i] as MeshInstance3D).global_transform)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "TerrainBatch"
		mmi.multimesh = mm
		if spec[1] != null:
			mmi.material_override = spec[1]
		mmi.cast_shadow = spec[2]
		mmi.top_level = true
		root.add_child(mmi)
		mmi.global_transform = Transform3D(Basis.IDENTITY, center)
		for mi: MeshInstance3D in list:
			mi.visible = false

static func _batchable(mi: MeshInstance3D) -> bool:
	if mi.mesh == null or mi.mesh.get_surface_count() != 1 or not mi.is_visible_in_tree():
		return false
	if mi.has_meta(NO_BATCH_META):   # moves on its own (a CrumblingLedge's cube)
		return false
	if mi.visibility_range_end > 0.0 or mi.skin != null:
		return false
	return mi.material_override == null or mi.get_surface_override_material(0) == null

## What the mesh is drawn with: its override if it has one (the toon swap sets the surface
## override), else the mesh's own material.
static func _material(mi: MeshInstance3D) -> Material:
	if mi.material_override != null:
		return mi.material_override
	if mi.get_surface_override_material(0) != null:
		return mi.get_surface_override_material(0)
	return mi.mesh.surface_get_material(0)
