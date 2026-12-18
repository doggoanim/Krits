class_name Occluders
extends RefCounted
## Occlusion culling for a level built from terrain cubes (see tools/level_gen): every solid
## cube big enough to hide something (a cliff, a ridge, a maze wall, a floor slab) becomes a
## box in an ArrayOccluder3D, so whatever stands wholly behind it - the maze behind a wall, the
## valley behind the range - isn't drawn at all. Frustum culling alone draws everything in
## front of the camera, hidden or not.
##
## The boxes are the cubes' own transforms (cubes are 2 x 2 x 2, stretched and turned), pulled
## in a little so an occluder never pokes out of the rock it stands for. Cubes that move (under
## a script or a physics body) are left out. One occluder per patch of ground, like
## TerrainBatch's batches. Needs rendering/occlusion_culling/use_occlusion_culling on.
##
## Main calls apply() on every level it loads.

const TERRAIN_DIR := "res://assets/world/terrain/"
const CHUNK := 128.0
const MIN_THICK := 2.0   ## a cube thinner than this (decals, slabs, planks) hides nothing worth it
const MIN_SPAN := 4.0    ## ...and it must be at least this big across its other sides
const INSET := 0.15      ## pulled in from each face (m)
const NO_OCCLUDE_META := &"no_occlude"

static func apply(level: Node3D) -> void:
	var to_level := level.global_transform.affine_inverse()
	var chunks := {}   # Vector2i -> [PackedVector3Array, PackedInt32Array]
	for n in level.find_children("*", "Node3D", true, false):
		var cube := n as Node3D
		if not cube.scene_file_path.begins_with(TERRAIN_DIR) or cube.scene_file_path.get_file().begins_with("nocol"):
			continue
		if not _static(cube, level):
			continue
		var xf := to_level * cube.global_transform
		var half := Vector3(xf.basis.x.length(), xf.basis.y.length(), xf.basis.z.length())
		var dims := [half.x * 2.0, half.y * 2.0, half.z * 2.0]
		dims.sort()
		if dims[0] < MIN_THICK or dims[1] < MIN_SPAN:
			continue
		var key := Vector2i(floori(xf.origin.x / CHUNK), floori(xf.origin.z / CHUNK))
		if not chunks.has(key):
			chunks[key] = [PackedVector3Array(), PackedInt32Array()]
		_add_box(chunks[key], xf, half)
	for key: Vector2i in chunks:
		var occ := ArrayOccluder3D.new()
		occ.set_arrays(chunks[key][0], chunks[key][1])
		var inst := OccluderInstance3D.new()
		inst.name = "Occluders_%d_%d" % [key.x, key.y]
		inst.occluder = occ
		level.add_child(inst)

## Only cubes that never move: nothing between them and the level is a body or has a script.
static func _static(cube: Node3D, level: Node) -> bool:
	var p := cube.get_parent()
	while p != null and p != level:
		if p.get_script() != null or p is PhysicsBody3D or p is Area3D or p.has_meta(NO_OCCLUDE_META):
			return false
		p = p.get_parent()
	return not cube.has_meta(NO_OCCLUDE_META)

const _FACES := [   # the 12 triangles of a box over corners indexed by bits (x, y, z)
	0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1,
	2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]

static func _add_box(arrays: Array, xf: Transform3D, half: Vector3) -> void:
	var verts: PackedVector3Array = arrays[0]
	var idx: PackedInt32Array = arrays[1]
	var base := verts.size()
	# inset in metres along each axis, whatever the cube's stretch
	var k := Vector3(maxf(half.x - INSET, 0.05) / half.x, maxf(half.y - INSET, 0.05) / half.y, maxf(half.z - INSET, 0.05) / half.z)
	for i in 8:
		var c := Vector3(1.0 if i & 4 else -1.0, 1.0 if i & 2 else -1.0, 1.0 if i & 1 else -1.0) * k
		verts.append(xf * c)
	for f: int in _FACES:
		idx.append(base + f)
	arrays[0] = verts
	arrays[1] = idx
