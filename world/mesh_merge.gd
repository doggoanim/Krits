class_name MeshMerge
extends RefCounted
## Folds a pile of little static toon parts (HouseParts.box / cylinder / PlayProps._ball …)
## into ONE MeshInstance3D. Procedural props are built from dozens or hundreds of separate
## meshes, and each one costs its own draw call, plus one more per sun shadow split it falls
## in. Each part's colour is baked into its vertices (the toon shader's use_vertex_color), so
## parts that differ only in colour share a single surface: a whole gatehouse becomes a mesh
## of one or two surfaces.
##
## Only parts that can't move on their own are taken: a MeshInstance3D with a toon
## material_override that casts shadows, no script, no children, and only plain, script-less
## Node3D between it and `root`. Anything else (bodies, scripted pivots, cloth, particles,
## lights, see-through parts) is left alone, and a subtree can opt out with the meta `no_merge`.
## It is opt-in per builder: plain Node3D pivots that a script turns later (a bell, a
## critter's head) would be flattened, so don't call it over those.
##
##     MeshMerge.merge(_root)   # call once the build is done

## Merges what it can under `root`; returns the merged MeshInstance3D (null if under 2 parts).
static func merge(root: Node3D, name := "Merged") -> MeshInstance3D:
	var parts := _eligible(root)
	if parts.size() < 2:
		return null
	var groups := {}   # material key -> _Group
	for mi in parts:
		var key := _key(mi)
		if not groups.has(key):
			groups[key] = _Group.new(_shared_material(mi))
		(groups[key] as _Group).add(mi, _relative(root, mi))
	var out := ArrayMesh.new()
	for g: _Group in groups.values():
		g.commit(out)
	for mi in parts:
		mi.get_parent().remove_child(mi)
		mi.free()
	var merged := MeshInstance3D.new()
	merged.name = name
	merged.mesh = out
	root.add_child(merged)
	return merged

## One surface in the making: the parts' triangles, moved into `root` space and coloured.
class _Group:
	var material: Material
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()

	func _init(mat: Material) -> void:
		material = mat

	func add(mi: MeshInstance3D, xf: Transform3D) -> void:
		var tint := _vertex_tint(mi)
		var nbasis := xf.basis.inverse().transposed()   # keeps normals right under squashed scales
		for s in mi.mesh.get_surface_count():
			var arr := mi.mesh.surface_get_arrays(s)
			var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var n: PackedVector3Array = arr[Mesh.ARRAY_NORMAL] if arr[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
			var uv: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV] if arr[Mesh.ARRAY_TEX_UV] != null else PackedVector2Array()
			var base := verts.size()
			for i in v.size():
				verts.append(xf * v[i])
				normals.append((nbasis * n[i]).normalized() if i < n.size() else Vector3.UP)
				uvs.append(uv[i] if i < uv.size() else Vector2.ZERO)
				colors.append(tint)
			if arr[Mesh.ARRAY_INDEX] != null:
				for idx in (arr[Mesh.ARRAY_INDEX] as PackedInt32Array):
					indices.append(base + idx)
			else:
				for i in v.size():
					indices.append(base + i)

	func commit(mesh: ArrayMesh) -> void:
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = verts
		arr[Mesh.ARRAY_NORMAL] = normals
		arr[Mesh.ARRAY_TEX_UV] = uvs
		arr[Mesh.ARRAY_COLOR] = colors
		arr[Mesh.ARRAY_INDEX] = indices
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		mesh.surface_set_material(mesh.get_surface_count() - 1, material)

	## The part's albedo as a vertex colour, kept in sRGB like the uniform it came from (the
	## shared material sets vertex_color_is_srgb so the shader converts it the same way).
	static func _vertex_tint(mi: MeshInstance3D) -> Color:
		var mat := mi.material_override as ShaderMaterial
		var c: Variant = mat.get_shader_parameter(&"albedo_color")
		return Color(1, 1, 1) if c == null else Color((c as Color).r, (c as Color).g, (c as Color).b)

static func _eligible(root: Node3D) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	_walk(root, out)
	return out

static func _walk(node: Node, out: Array[MeshInstance3D]) -> void:
	for child in node.get_children():
		if child.has_meta(&"no_merge") or child.get_script() != null:
			continue
		if child is MeshInstance3D:
			if _mergeable(child):
				out.append(child)
		elif child.get_class() == "Node3D" and (child as Node3D).visible:
			_walk(child, out)

static func _mergeable(mi: MeshInstance3D) -> bool:
	if not mi.visible or mi.mesh == null or mi.get_child_count() > 0:
		return false
	if mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
		return false
	var mat := mi.material_override as ShaderMaterial
	if mat == null or mat.shader != HouseParts.TOON or mat.get_shader_parameter(&"use_vertex_color"):
		return false
	var c: Variant = mat.get_shader_parameter(&"albedo_color")
	return c == null or (c as Color).a >= 1.0   # see-through parts keep their own draw order

## Parts whose shader parameters match, apart from the colour (which goes into the
## vertices), share a surface.
static func _key(mi: MeshInstance3D) -> String:
	var mat := mi.material_override as ShaderMaterial
	var parts := PackedStringArray()
	for u in mat.shader.get_shader_uniform_list():
		if u["name"] == "albedo_color":
			continue
		var v: Variant = mat.get_shader_parameter(u["name"])
		parts.append(str(v.get_instance_id()) if v is Object else var_to_str(v))
	return "|".join(parts)

static func _shared_material(mi: MeshInstance3D) -> ShaderMaterial:
	var mat := (mi.material_override as ShaderMaterial).duplicate() as ShaderMaterial
	mat.set_shader_parameter(&"albedo_color", Color.WHITE)
	mat.set_shader_parameter(&"use_vertex_color", true)
	mat.set_shader_parameter(&"vertex_color_is_srgb", true)
	return mat

## Transform of `mi` relative to `root` (works before the tree is entered, too).
static func _relative(root: Node3D, mi: Node3D) -> Transform3D:
	var xf := mi.transform
	var n := mi.get_parent() as Node3D
	while n != null and n != root:
		xf = n.transform * xf
		n = n.get_parent() as Node3D
	return xf
