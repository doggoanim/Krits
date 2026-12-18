extends Node
## Bakes Vistas: a view-only copy of one level, placed in another level's space, so standing in
## the Outskirts you see Chesburg where it really is, and from Chesburg's gate you see the
## Outskirts beyond it instead of empty sky and void. (The Desert Town has none: its canyon is
## closed on both sides, so the walk through it hides the change of level.)
##
## Run it after any of the levels below change (it overwrites the .scn files in BAKED_DIR):
##     godot --headless --path . res://tools/vista/bake_vistas.tscn
##     ONLY=<part of a bake's out path> ... bakes just the matching ones
##
## For each bake: the source level is loaded and left to build itself (houses, gates and the
## like make their meshes in _ready); the pair of VistaLinks named `link` gives the transform
## from the source's space into the target's; then every visible mesh is
##   - left out if it's gameplay (under an Area3D or a body: NPCs, triggers, spawnpoints...),
##     in the `no_vista` group, or too small to see from that far (DETAIL),
##   - left out if it would stand on the target's own ground (its VistaBounds) — the target
##     builds that part itself; big thin slabs (far ground, water) are cut round it instead,
##   - otherwise merged with the rest by look (materials that draw the same, even as separate
##     copies, count as one), chunk by chunk (CHUNK, or the bake's own "chunk"), into a few meshes.
## Wind-swayed foliage and cloth get plain materials: their sway works from each mesh's own
## origin, which merging takes away, and nobody sees leaves move half a mile off.

const BAKED_DIR := "res://world/vista/baked/"
const BAKES := [
	# Chesburg is only ever seen from far off across the Outskirts, so one chunk: a draw call per look
	{"source": "res://world/chesburg.tscn", "target": "res://world/outskirts.tscn", "link": &"chesburg_gate", "out": "chesburg_from_outskirts.scn", "chunk": 1000.0},
	{"source": "res://world/outskirts.tscn", "target": "res://world/chesburg.tscn", "link": &"chesburg_gate", "out": "outskirts_from_chesburg.scn"},
]
const NO_VISTA_GROUP := &"no_vista"   ## put a node (or a parent) in this group to keep it out of every vista
const CHUNK := 96.0          ## merged meshes are cut on a grid this size (m), so the camera can cull them
const DETAIL := 0.01         ## kept if the longest side >= DETAIL x its distance from the link (1 m at 100 m)
const NEAR := 40.0           ## ...but everything this close to the link is kept
const BUSY_VERTS := 1500     ## a piece with more vertices than this (a grass clump) is kept only
const BUSY_DETAIL := 0.05    ## while its longest side >= BUSY_DETAIL x its distance (5 m at 100 m)
const OVERLAP_DROP := 0.15   ## left out if more than this share of its footprint is on the target's ground
const SLAB_THICK := 6.0      ## flatter than this (m) and wider than SLAB_AREA (m²): cut round the
const SLAB_AREA := 3000.0    ## target's ground instead of left out
const SLAB_CELL := 48.0
const WIND_SHADERS := ["foliage_wind.gdshader", "cloth_wind.gdshader"]

var _chunk := CHUNK      # this bake's chunk size
var _looks := {}         # look key -> the first material seen with that look, which all of them use
var _plain_cache := {}   # key string -> StandardMaterial3D standing in for a wind material
var _verts := {}         # Mesh -> its vertex count
var _by_cat := {}        # VERBOSE=1: vertices kept per part of the source, to see what a vista costs


func _ready() -> void:
	VistaSlot.disabled = true
	var only := OS.get_environment("ONLY")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(BAKED_DIR))
	for b in BAKES:
		if only.is_empty() or (b["out"] as String).contains(only):
			await _bake(b)
	get_tree().quit()


func _bake(b: Dictionary) -> void:
	var t0 := Time.get_ticks_msec()
	_chunk = float(b.get("chunk", CHUNK))
	_looks.clear()
	# the target: just its link and its ground, read without adding it to the tree
	var target: Node = (load(b["target"]) as PackedScene).instantiate()
	var t_link := VistaLink.find(target, b["link"])
	assert(t_link != null, "%s has no VistaLink '%s'" % [b["target"], b["link"]])
	var t_xf := VistaLink.in_level(t_link, target)
	var bounds := VistaBounds.polygons_in(target)
	target.free()
	# the source, built for real
	var src: Node = (load(b["source"]) as PackedScene).instantiate()
	add_child(src)
	for i in 12:
		await get_tree().process_frame
	var s_link := VistaLink.find(src, b["link"])
	assert(s_link != null, "%s has no VistaLink '%s'" % [b["source"], b["link"]])
	var carry := VistaLink.carry(VistaLink.in_level(s_link, src), t_xf)
	var anchor := Vector2(t_xf.origin.x, t_xf.origin.z)

	var chunks := {}   # Vector2i -> {material -> Surface}
	var stats := {"kept": 0, "small": 0, "inside": 0, "cut": 0, "skipped": 0}
	for g in src.find_children("*", "GeometryInstance3D", true, false):
		var gi := g as GeometryInstance3D
		if not (gi is MeshInstance3D or gi is MultiMeshInstance3D) or _skip(gi, src):
			stats["skipped"] += 1
			continue
		var xf := carry * VistaLink.in_level(gi, src)
		if gi is MeshInstance3D:
			_add_piece(gi, (gi as MeshInstance3D).mesh, xf, chunks, bounds, anchor, stats)
		else:
			var mm := (gi as MultiMeshInstance3D).multimesh
			if mm != null and mm.transform_format == MultiMesh.TRANSFORM_3D:
				var n := mm.visible_instance_count if mm.visible_instance_count >= 0 else mm.instance_count
				for i in n:
					_add_piece(gi, mm.mesh, xf * mm.get_instance_transform(i), chunks, bounds, anchor, stats)
	src.queue_free()
	await get_tree().process_frame

	var path: String = BAKED_DIR + b["out"]
	var verts := _save(chunks, path, b)
	if not _by_cat.is_empty():
		var cats := _by_cat.keys()
		cats.sort_custom(func(x, y): return _by_cat[x] > _by_cat[y])
		for c in cats.slice(0, 14):
			print("    %8d  %s" % [_by_cat[c], c])
		_by_cat.clear()
	print("VISTA %s: %d pieces kept, %d cut round, %d too small, %d on own ground, %d skipped; %d chunks, %d vertices (%d ms)" % [
		b["out"], stats["kept"], stats["cut"], stats["small"], stats["inside"], stats["skipped"], chunks.size(), verts, Time.get_ticks_msec() - t0])


func _vertex_count(mesh: Mesh) -> int:
	if not _verts.has(mesh):
		var n := 0
		for s in mesh.get_surface_count():
			var a := mesh.surface_get_arrays(s)
			if not a.is_empty():
				n += (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		_verts[mesh] = n
	return _verts[mesh]


## Gameplay, hidden, shadow-only or opted-out meshes stay home.
func _skip(gi: GeometryInstance3D, root: Node) -> bool:
	if not gi.is_visible_in_tree() or gi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		return true
	var cur: Node = gi
	while cur != null and cur != root:
		if cur.is_in_group(NO_VISTA_GROUP) or cur.is_in_group(VistaSlot.GROUP):
			return true
		if cur is Area3D or cur is CharacterBody3D or cur is RigidBody3D or cur is Camera3D:
			return true
		cur = cur.get_parent()
	return false


func _add_piece(gi: GeometryInstance3D, mesh: Mesh, xf: Transform3D, chunks: Dictionary, bounds: Array[PackedVector2Array],
		anchor: Vector2, stats: Dictionary) -> void:
	if mesh == null or mesh.get_surface_count() == 0:
		return
	var box := xf * mesh.get_aabb()
	var size := maxf(box.size.x, maxf(box.size.y, box.size.z))
	var centre := Vector2(box.get_center().x, box.get_center().z)
	var dist := centre.distance_to(anchor)
	if dist > NEAR and size < (BUSY_DETAIL if _vertex_count(mesh) > BUSY_VERTS else DETAIL) * dist:
		stats["small"] += 1
		return
	var foot := _footprint(mesh.get_aabb(), xf)
	var area := absf(_area(foot))
	var on := _overlap(foot, bounds)
	if on > 0.0:
		if box.size.y < SLAB_THICK and area > SLAB_AREA:
			_add_slab(gi, mesh, xf, foot, bounds, chunks)
			stats["cut"] += 1
			return
		if area <= 0.0 or on / area > OVERLAP_DROP or _inside_any(centre, bounds):
			stats["inside"] += 1
			return
	var key := Vector2i(floori(centre.x / _chunk), floori(centre.y / _chunk))
	for s in mesh.get_surface_count():
		if mesh is ArrayMesh and (mesh as ArrayMesh).surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var arrays := mesh.surface_get_arrays(s)
		if arrays.is_empty() or arrays[Mesh.ARRAY_BONES] != null:
			continue
		_surface(chunks, key, _material(gi, mesh, s)).append(arrays, xf)
		if not OS.get_environment("VERBOSE").is_empty():
			var path := str(gi.get_path()).split("/")
			var cat := "/".join(path.slice(4, 6)) if path.size() > 5 else str(gi.get_path())
			_by_cat[cat] = int(_by_cat.get(cat, 0)) + (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	stats["kept"] += 1


## A big flat piece (far ground, a lake) that runs under the target's ground: its top, cut on a
## grid, minus the target's bounds. Its UVs follow the original top face's.
func _add_slab(gi: GeometryInstance3D, mesh: Mesh, xf: Transform3D, foot: PackedVector2Array,
		bounds: Array[PackedVector2Array], chunks: Dictionary) -> void:
	var top := _top_face(mesh)
	if top.is_empty():
		return
	var s: int = top["surface"]
	var mat := _material(gi, mesh, s)
	var inv := xf.affine_inverse()
	var y: float = (xf * Vector3(0.0, top["y"], 0.0)).y
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for p in foot:
		lo = lo.min(p)
		hi = hi.max(p)
	var cx := floorf(lo.x / SLAB_CELL) * SLAB_CELL
	while cx < hi.x:
		var cz := floorf(lo.y / SLAB_CELL) * SLAB_CELL
		while cz < hi.y:
			var cell := PackedVector2Array([Vector2(cx, cz), Vector2(cx + SLAB_CELL, cz), Vector2(cx + SLAB_CELL, cz + SLAB_CELL), Vector2(cx, cz + SLAB_CELL)])
			for piece in Geometry2D.intersect_polygons(cell, foot):
				var parts: Array = [piece]
				for poly in bounds:
					var next: Array = []
					for part in parts:
						next.append_array(Geometry2D.clip_polygons(part, poly))
					parts = next
				for part in parts:
					if Geometry2D.is_polygon_clockwise(part) != Geometry2D.is_polygon_clockwise(piece):
						continue   # a hole: only when a bound sits wholly inside one cell, which they don't
					_surface(chunks, Vector2i(floori((cx + SLAB_CELL * 0.5) / _chunk), floori((cz + SLAB_CELL * 0.5) / _chunk)), mat) \
							.append_flat(part, y, top, inv)
			cz += SLAB_CELL
		cx += SLAB_CELL


## The mesh's upward face at its top: which surface, its height, and how its UVs map from
## local x/z (an affine fit through one of its triangles).
func _top_face(mesh: Mesh) -> Dictionary:
	var top_y := mesh.get_aabb().end.y
	for s in mesh.get_surface_count():
		var a := mesh.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var uv = a[Mesh.ARRAY_TEX_UV]
		var idx = a[Mesh.ARRAY_INDEX]
		var count: int = idx.size() if idx != null else v.size()
		for t in range(0, count, 3):
			var i0: int = idx[t] if idx != null else t
			var i1: int = idx[t + 1] if idx != null else t + 1
			var i2: int = idx[t + 2] if idx != null else t + 2
			var p0 := v[i0]
			var p1 := v[i1]
			var p2 := v[i2]
			if absf(p0.y - top_y) > 0.01 or absf(p1.y - top_y) > 0.01 or absf(p2.y - top_y) > 0.01:
				continue
			var e1 := Vector2(p1.x - p0.x, p1.z - p0.z)
			var e2 := Vector2(p2.x - p0.x, p2.z - p0.z)
			var det := e1.x * e2.y - e1.y * e2.x
			if absf(det) < 1e-6:
				continue
			var face := {"surface": s, "y": top_y, "o": Vector2(p0.x, p0.z), "uv0": Vector2.ZERO,
				"turn": signf((p1 - p0).cross(p2 - p0).y)}   # the winding a face turned up has in this mesh
			if uv != null:
				var t0: Vector2 = uv[i0]
				var d1: Vector2 = uv[i1] - t0
				var d2: Vector2 = uv[i2] - t0
				# uv = t0 + a*d1 + b*d2 where (x, z) - p0 = a*e1 + b*e2
				face["uv0"] = t0
				face["e"] = [e1, e2, det, d1, d2]
			return face
	return {}


## The material a surface draws with, made merge-friendly.
func _material(gi: GeometryInstance3D, mesh: Mesh, s: int) -> Material:
	var m: Material = gi.material_override
	if m == null and gi is MeshInstance3D:
		m = (gi as MeshInstance3D).get_surface_override_material(s)
	if m == null:
		m = mesh.surface_get_material(s)
	if m is ShaderMaterial and (m as ShaderMaterial).shader != null:
		var sh := (m as ShaderMaterial).shader.resource_path
		for w in WIND_SHADERS:
			if sh.ends_with(w):
				return _plain(m as ShaderMaterial)
	return m


## A still StandardMaterial3D for a wind-swayed one (shared between all that look the same).
func _plain(sm: ShaderMaterial) -> StandardMaterial3D:
	var col = sm.get_shader_parameter("albedo_color")
	var tint = sm.get_shader_parameter("green_tint")
	var tex = sm.get_shader_parameter("albedo_texture")
	var cut = sm.get_shader_parameter("alpha_scissor_threshold")
	var vcol = sm.get_shader_parameter("use_vertex_color")
	var c: Color = col if col is Color else Color.WHITE
	if tint is Vector3:
		c *= Color(tint.x, tint.y, tint.z)
	elif tint is Color:
		c *= tint
	var key := "%s|%s|%s|%s" % [c, (tex as Texture2D).resource_path if tex is Texture2D else "", cut, vcol]
	if not _plain_cache.has(key):
		var st := StandardMaterial3D.new()
		st.albedo_color = c
		if tex is Texture2D:
			st.albedo_texture = tex
		if cut is float and cut > 0.0:
			st.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			st.alpha_scissor_threshold = cut
		st.vertex_color_use_as_albedo = vcol == true
		st.cull_mode = BaseMaterial3D.CULL_DISABLED
		st.roughness = 1.0
		_plain_cache[key] = st
	return _plain_cache[key]


func _surface(chunks: Dictionary, key: Vector2i, mat: Material) -> Surface:
	if not chunks.has(key):
		chunks[key] = {}
	var by_mat: Dictionary = chunks[key]
	var k: Variant = &"none"
	if mat != null:
		var look := _look(mat)
		if not _looks.has(look):
			_looks[look] = mat
		mat = _looks[look]
		k = mat
	if not by_mat.has(k):
		by_mat[k] = Surface.new(mat)
	return by_mat[k]


## What a material draws like: its class, and every stored property but its name and path
## (resources by identity). Two copies of one look (each house instance has its own) match.
func _look(mat: Material) -> String:
	var parts := PackedStringArray([mat.get_class()])
	for p in mat.get_property_list():
		if not (p["usage"] & PROPERTY_USAGE_STORAGE) or p["name"] in ["resource_name", "resource_path", "resource_local_to_scene", "script"]:
			continue
		var v: Variant = mat.get(p["name"])
		parts.append("%s=%s" % [p["name"], (v as Resource).get_instance_id() if v is Resource else v])
	return "|".join(parts)


## Writes the chunks as one MeshInstance3D each (a surface per material) under a Node3D and
## saves it. Returns the vertex count.
func _save(chunks: Dictionary, path: String, b: Dictionary) -> int:
	var root := Node3D.new()
	root.name = "Vista"
	root.set_meta(&"source_level", b["source"])
	var total := 0
	var keys := chunks.keys()
	keys.sort()
	for key in keys:
		var am := ArrayMesh.new()
		for surf in (chunks[key] as Dictionary).values():
			var sf := surf as Surface
			if sf.verts.is_empty():
				continue
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sf.arrays())
			am.surface_set_material(am.get_surface_count() - 1, sf.material)
			total += sf.verts.size()
		if am.get_surface_count() == 0:
			continue
		var mi := MeshInstance3D.new()
		mi.name = "Chunk_%d_%d" % [key.x, key.y]
		mi.mesh = am
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		root.add_child(mi)
		mi.owner = root
	var packed := PackedScene.new()
	packed.pack(root)
	var err := ResourceSaver.save(packed, path, ResourceSaver.FLAG_COMPRESS)
	assert(err == OK, "couldn't save %s (%d)" % [path, err])
	root.free()
	return total


# ---------------------------------------------------------------- footprints
func _footprint(aabb: AABB, xf: Transform3D) -> PackedVector2Array:
	var p := aabb.position
	var e := aabb.end
	var out := PackedVector2Array()
	for c: Vector3 in [Vector3(p.x, p.y, p.z), Vector3(e.x, p.y, p.z), Vector3(e.x, p.y, e.z), Vector3(p.x, p.y, e.z)]:
		var w: Vector3 = xf * c
		out.append(Vector2(w.x, w.z))
	return out


func _area(poly: PackedVector2Array) -> float:
	var a := 0.0
	for i in poly.size():
		var p := poly[i]
		var q := poly[(i + 1) % poly.size()]
		a += p.x * q.y - q.x * p.y
	return a * 0.5


func _overlap(foot: PackedVector2Array, bounds: Array[PackedVector2Array]) -> float:
	var total := 0.0
	for poly in bounds:
		for part in Geometry2D.intersect_polygons(foot, poly):
			total += absf(_area(part))
	return total


func _inside_any(p: Vector2, bounds: Array[PackedVector2Array]) -> bool:
	for poly in bounds:
		if Geometry2D.is_point_in_polygon(p, poly):
			return true
	return false


## One material's worth of merged triangles in one chunk.
class Surface:
	var material: Material
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var has_tangents := false
	var has_colors := false

	func _init(mat: Material) -> void:
		material = mat

	## A mesh surface's arrays, moved into place by `xf`.
	func append(a: Array, xf: Transform3D) -> void:
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n = a[Mesh.ARRAY_NORMAL]
		var t = a[Mesh.ARRAY_TANGENT]
		var c = a[Mesh.ARRAY_COLOR]
		var uv = a[Mesh.ARRAY_TEX_UV]
		var idx = a[Mesh.ARRAY_INDEX]
		var base := verts.size()
		var count := v.size()
		var nb := xf.basis.inverse().transposed()
		var flip := xf.basis.determinant() < 0.0
		verts.append_array(xf * v)
		for i in count:
			normals.append((nb * n[i]).normalized() if n != null else Vector3.UP)
		if t != null and not has_tangents:
			_pad_tangents(base)
			has_tangents = true
		if has_tangents:
			for i in count:
				if t != null:
					var tv := (xf.basis * Vector3(t[i * 4], t[i * 4 + 1], t[i * 4 + 2])).normalized()
					tangents.append_array([tv.x, tv.y, tv.z, t[i * 4 + 3] * (-1.0 if flip else 1.0)])
				else:
					tangents.append_array([1.0, 0.0, 0.0, 1.0])
		if c != null and not has_colors:
			for i in base:
				colors.append(Color.WHITE)
			has_colors = true
		if has_colors:
			if c != null:
				colors.append_array(c)
			else:
				for i in count:
					colors.append(Color.WHITE)
		if uv != null:
			uvs.append_array(uv)
		else:
			for i in count:
				uvs.append(Vector2.ZERO)
		if idx != null:
			for k in (idx as PackedInt32Array).size():
				var i0: int = idx[k]
				indices.append(base + i0)
		else:
			for i in count:
				indices.append(base + i)
		if flip:   # a mirrored piece: keep its faces' winding outward
			var start: int = indices.size() - (idx.size() if idx != null else count)
			for k in range(start, indices.size(), 3):
				var tmp := indices[k + 1]
				indices[k + 1] = indices[k + 2]
				indices[k + 2] = tmp

	## A flat polygon at height y (target space), facing up, its UVs from the slab's top face.
	func append_flat(poly: PackedVector2Array, y: float, face: Dictionary, inv: Transform3D) -> void:
		var tris := Geometry2D.triangulate_polygon(poly)
		if tris.is_empty():
			return
		var base := verts.size()
		for p in poly:
			verts.append(Vector3(p.x, y, p.y))
			normals.append(Vector3.UP)
			var l := inv * Vector3(p.x, y, p.y)
			uvs.append(_uv(face, Vector2(l.x, l.z)))
			if has_tangents:
				tangents.append_array([1.0, 0.0, 0.0, 1.0])
			if has_colors:
				colors.append(Color.WHITE)
		# wound the same way as the slab's own top face, so they face up too
		for k in range(0, tris.size(), 3):
			var q0 := verts[base + tris[k]]
			var q1 := verts[base + tris[k + 1]]
			var q2 := verts[base + tris[k + 2]]
			if signf((q1 - q0).cross(q2 - q0).y) == float(face["turn"]):
				indices.append_array([base + tris[k], base + tris[k + 1], base + tris[k + 2]])
			else:
				indices.append_array([base + tris[k], base + tris[k + 2], base + tris[k + 1]])

	static func _uv(face: Dictionary, l: Vector2) -> Vector2:
		if not face.has("e"):
			return Vector2.ZERO
		var e: Array = face["e"]
		var e1: Vector2 = e[0]
		var e2: Vector2 = e[1]
		var det: float = e[2]
		var d := l - (face["o"] as Vector2)
		var a := (d.x * e2.y - d.y * e2.x) / det
		var b := (e1.x * d.y - e1.y * d.x) / det
		return (face["uv0"] as Vector2) + (e[3] as Vector2) * a + (e[4] as Vector2) * b

	func _pad_tangents(upto: int) -> void:
		for i in upto:
			tangents.append_array([1.0, 0.0, 0.0, 1.0])

	func arrays() -> Array:
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = verts
		a[Mesh.ARRAY_NORMAL] = normals
		if has_tangents:
			a[Mesh.ARRAY_TANGENT] = tangents
		if has_colors:
			a[Mesh.ARRAY_COLOR] = colors
		a[Mesh.ARRAY_TEX_UV] = uvs
		a[Mesh.ARRAY_INDEX] = indices
		return a
