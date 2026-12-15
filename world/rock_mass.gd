@tool
class_name RockMass
extends StaticBody3D
## Natural rock: a mountain, a crag, a ledge on a cliff, a pillar. Built from stacked rings of
## outline points instead of a stretched cube, so it has slanting, faceted sides and an uneven
## outline, and nothing about it lines up with the world axes.
##
## `points` holds the rings from the bottom up, `ring_size` points each, going round the same
## way in every ring: point i of one ring joins point i of the next. The top ring is the top
## surface (keep it level if it's meant to be stood on). The bottom is closed too, so a ledge
## jutting out of a cliff reads as solid from below.
##
## Faces use the terrain cubes' own materials (so they sit right next to them and share their
## toon material and batches): the rock or sandstone texture on the sides, and the cap (grass,
## dry grass or sand) on anything flat enough to stand on and on gentle slopes. Above
## `snow_above` (a world height) the flat and gentle faces are snow. Like the cubes, each face
## shows one tile of its texture stretched over it.
##
## Generated levels write these (tools/level_gen/rock.py); the mesh and its collision are built
## when the level loads, and live in the editor. TerrainBatch merges the meshes of all the
## rocks in one patch of ground into one per material (see MERGE_META), so a mountain range
## costs a handful of draw calls, not one per rock.

enum Body { ROCK, SANDSTONE }
enum Cap { NONE, GRASS, DRY, SAND }

const GENTLE := 0.72        ## faces pointing up more than this (about 44 degrees or flatter) get the cap
const SNOW_FLAT := 0.35     ## above the snow line, faces pointing up more than this are snow
const SNOW_COLOR := Color(0.93, 0.95, 1.0)
const MERGE_META := &"merge_static"   ## TerrainBatch merges meshes carrying this meta
const TERRAIN_DIR := "res://assets/world/terrain/"
## The tiles of the cubes' cross-shaped texture layout a side and a top show.
const SIDE_TILE := Rect2(0.375, 0.0, 0.25, 0.25)
const TOP_TILE := Rect2(0.625, 0.25, 0.25, 0.25)
const MIN_TILE_SPAN := 0.5  ## metres: a sliver of a face doesn't blow one texel up to fill it

@export var ring_size := 8:
	set(v):
		ring_size = v
		_queue_rebuild()
## The rings, bottom first, local to this node.
@export var points := PackedVector3Array():
	set(v):
		points = v
		_queue_rebuild()
@export var body := Body.ROCK:
	set(v):
		body = v
		_queue_rebuild()
@export var cap := Cap.GRASS:
	set(v):
		cap = v
		_queue_rebuild()
## World height (m) above which flat and gentle faces are snow.
@export var snow_above := 10000.0:
	set(v):
		snow_above = v
		_queue_rebuild()
## Off for rock nobody can reach (a far backdrop range): no collision to build or test.
@export var collide := true:
	set(v):
		collide = v
		_queue_rebuild()

static var _materials := {}   ## key -> Material, shared by every rock

var _mesh_instance: MeshInstance3D
var _shape: CollisionShape3D
var _rebuild_queued := false

func _ready() -> void:
	_rebuild()

func _queue_rebuild() -> void:
	if _rebuild_queued or not is_inside_tree():
		return
	_rebuild_queued = true
	_rebuild.call_deferred()

func _rebuild() -> void:
	_rebuild_queued = false
	if not is_inside_tree():
		return
	if _mesh_instance != null:
		_mesh_instance.queue_free()
		_mesh_instance = null
	if _shape != null:
		_shape.queue_free()
		_shape = null
	var mats: Array[Material] = [body_material(body), cap_material(cap, body), material(&"snow")]
	var built := build(points, ring_size, mats, global_position.y, snow_above)
	if built.is_empty():
		return
	_mesh_instance = MeshInstance3D.new()
	_mesh_instance.name = "Mesh"
	_mesh_instance.mesh = built.mesh
	_mesh_instance.set_meta(MERGE_META, true)
	add_child(_mesh_instance)   # no owner: rebuilt from the exports, never saved into the scene
	if collide:
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(built.faces)
		_shape = CollisionShape3D.new()
		_shape.name = "Shape"
		_shape.shape = shape
		add_child(_shape)

# ---------------------------------------------------------------- materials
static func body_material(b: Body) -> Material:
	return material(&"sandstone_terrain" if b == Body.SANDSTONE else &"rock_terrain")

## The material flat faces get: the cap's, or the body's own when there's no cap.
static func cap_material(c: Cap, b: Body) -> Material:
	match c:
		Cap.GRASS: return material(&"grass_terrain")
		Cap.DRY: return material(&"dry_grass_terrain")
		Cap.SAND: return material(&"sand_terrain")
	return body_material(b)

## A terrain cube's material by its file name (rock_terrain, grass_terrain...), or &"snow".
## The very same Material the cubes use, so the toon swap and batching treat both as one.
static func material(key: StringName) -> Material:
	if _materials.has(key):
		return _materials[key]
	var mat: Material = null
	if key == &"snow":
		var snow := StandardMaterial3D.new()
		snow.albedo_color = SNOW_COLOR
		snow.cull_mode = BaseMaterial3D.CULL_DISABLED   # drawn like the terrain cubes (theirs are double-sided)
		mat = snow
	else:
		var scene := load(TERRAIN_DIR + String(key) + ".glb") as PackedScene
		if scene != null:
			var inst := scene.instantiate()
			for n in inst.find_children("*", "MeshInstance3D", true, false):
				var mesh := (n as MeshInstance3D).mesh
				if mesh != null and mesh.get_surface_count() > 0:
					mat = mesh.surface_get_material(0)
					break
			inst.free()
	_materials[key] = mat
	return mat

# ---------------------------------------------------------------- the mesh
## Builds {mesh: ArrayMesh (a surface per material used), faces: PackedVector3Array (every
## triangle, for a ConcavePolygonShape3D)} from rings of `n` points. `mats` is [side, cap,
## snow]; `base_y` is the node's world height, for the snow line. Empty if the rings don't add up.
static func build(pts: PackedVector3Array, n: int, mats: Array[Material], base_y: float, snow_y: float) -> Dictionary:
	if n < 3 or pts.size() < n * 2 or pts.size() % n != 0:
		return {}
	var rings := pts.size() / n
	var centres: Array[Vector3] = []
	for k in rings:
		var c := Vector3.ZERO
		for i in n:
			c += pts[k * n + i]
		centres.append(c / n)
	var parts := {}   # Material -> _Part
	var faces := PackedVector3Array()
	# the sides, ring to ring
	for k in rings - 1:
		var axis := (centres[k] + centres[k + 1]) * 0.5
		for i in n:
			var j := (i + 1) % n
			var quad: Array[Vector3] = [pts[k * n + i], pts[k * n + j], pts[(k + 1) * n + j], pts[(k + 1) * n + i]]
			var mid := (quad[0] + quad[1] + quad[2] + quad[3]) * 0.25
			_add_quad(parts, faces, quad, mid - axis, mats, base_y, snow_y)
	# the top and the bottom
	_add_lid(parts, faces, pts, (rings - 1) * n, n, true, mats, base_y, snow_y)
	_add_lid(parts, faces, pts, 0, n, false, mats, base_y, snow_y)
	var mesh := ArrayMesh.new()
	for mat: Material in parts:
		var p: _Part = parts[mat]
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = p.verts
		arrays[Mesh.ARRAY_NORMAL] = p.normals
		arrays[Mesh.ARRAY_TEX_UV] = p.uvs
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_material(mesh.get_surface_count() - 1, mat)
	if mesh.get_surface_count() == 0:
		return {}
	return {"mesh": mesh, "faces": faces}

## One side face (two triangles) between two rings; `out` points away from the rock's middle.
static func _add_quad(parts: Dictionary, faces: PackedVector3Array, q: Array[Vector3], out: Vector3,
		mats: Array[Material], base_y: float, snow_y: float) -> void:
	var tris: Array = [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
	var normal := Vector3.ZERO
	for t: Array in tris:
		var g: Vector3 = (t[1] - t[0]).cross(t[2] - t[0])
		if g.length_squared() > 1e-10:
			normal += g.normalized() * (1.0 if g.dot(out) >= 0.0 else -1.0)
	if normal.length_squared() < 1e-8:
		return   # a degenerate face (points on top of each other)
	normal = normal.normalized()
	# one tile of the texture over the face, square texels: a frame in the face's own plane
	var flat := absf(normal.y) > GENTLE
	var u_axis := Vector3.RIGHT if flat else Vector3(-normal.z, 0.0, normal.x).normalized()
	var v_axis := Vector3.BACK if flat else Vector3.DOWN
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for p: Vector3 in q:
		var s := Vector2(p.dot(u_axis), p.dot(v_axis))
		lo = lo.min(s)
		hi = hi.max(s)
	var span := maxf(maxf(hi.x - lo.x, hi.y - lo.y), MIN_TILE_SPAN)
	for t: Array in tris:
		var a: Vector3 = t[0]
		var b: Vector3 = t[1]
		var c: Vector3 = t[2]
		var g := (b - a).cross(c - a)
		if g.length_squared() < 1e-10:
			continue
		var n := g.normalized()
		if n.dot(out) < 0.0:
			n = -n
		# Godot draws clockwise triangles as the front: seen from outside, a b c must turn clockwise
		if g.dot(n) > 0.0:
			var tmp := b
			b = c
			c = tmp
		var y := base_y + (a.y + b.y + c.y) / 3.0
		var kind := 0
		if n.y > GENTLE:
			kind = 2 if y > snow_y else 1
		elif n.y > SNOW_FLAT and y > snow_y:
			kind = 2
		var tile := TOP_TILE if kind > 0 else SIDE_TILE
		var part := _part(parts, mats[kind])
		for p: Vector3 in [a, b, c]:
			var s := (Vector2(p.dot(u_axis), p.dot(v_axis)) - lo) / span
			part.add(p, n, tile.position + s * tile.size)
			faces.append(p)

## The top (or bottom) ring closed over, as one face with one tile.
static func _add_lid(parts: Dictionary, faces: PackedVector3Array, pts: PackedVector3Array, start: int, n: int,
		top: bool, mats: Array[Material], base_y: float, snow_y: float) -> void:
	var outline := PackedVector2Array()
	var y := 0.0
	for i in n:
		var p := pts[start + i]
		outline.append(Vector2(p.x, p.z))
		y += p.y
	y /= n
	var idx := Geometry2D.triangulate_polygon(outline)
	if idx.is_empty():
		return
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for v in outline:
		lo = lo.min(v)
		hi = hi.max(v)
	var span := maxf(maxf(hi.x - lo.x, hi.y - lo.y), MIN_TILE_SPAN)
	var normal := Vector3.UP if top else Vector3.DOWN
	var kind := (2 if base_y + y > snow_y else 1) if top else 0
	var tile := TOP_TILE if top else SIDE_TILE
	var part := _part(parts, mats[kind])
	for t in range(0, idx.size(), 3):
		var a := pts[start + idx[t]]
		var b := pts[start + idx[t + 1]]
		var c := pts[start + idx[t + 2]]
		var g := (b - a).cross(c - a)
		if g.length_squared() < 1e-10:
			continue
		if g.dot(normal) > 0.0:
			var tmp := b
			b = c
			c = tmp
		for p: Vector3 in [a, b, c]:
			var s := (Vector2(p.x, p.z) - lo) / span
			part.add(p, normal, tile.position + s * tile.size)
			faces.append(p)

static func _part(parts: Dictionary, mat: Material) -> _Part:
	if not parts.has(mat):
		parts[mat] = _Part.new()
	return parts[mat]

## The vertices of one surface (one material).
class _Part:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()

	func add(p: Vector3, n: Vector3, uv: Vector2) -> void:
		verts.append(p)
		normals.append(n)
		uvs.append(uv)
