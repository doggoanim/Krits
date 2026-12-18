extends RefCounted
## Draws a level's wind-swayed foliage (grass and flower tufts, trees) in batches instead of one
## by one. An outdoor level is scattered with hundreds of copies of the same few models, and each
## copy is its own draw call (and, for trees, more for its shadow), with its own copy of the wind
## material (FoliageWind gives every prop one, and TreeVariation a tint of its own). Here every
## copy of one model in the same patch of ground becomes one MultiMeshInstance3D with one shared
## wind material: the same look, the same sway (the shader works from each copy's own transform),
## the same trampling and tint (each copy's height and tint ride in its per-instance custom data,
## see the shader's `batched`), a fraction of the draw calls.
##
## Bushes keep their own materials: a bush's rustle is set on its material, per bush. The original
## meshes stay where they are, hidden, and their FoliageWind nodes stay as they were, so stepping
## through grass (FoliageSteps) is unchanged. A mesh with the meta `no_batch` is left alone.
##
## Main calls apply() on every level it loads, after DrawDistance (whose ranges it carries over)
## and TerrainBatch.

const TUFT_CHUNK := 40.0     ## side of a batch's patch of ground (m) for grass and flowers: culling still works per patch
const CHUNK := 96.0          ## ...and for everything else (trees are fewer, and drawn much farther)
const MIN_COPIES := 2        ## a lone copy isn't worth a batch
const TUFT_RANGE := 80.0     ## a patch of grass or flowers stops drawing past this (m, from its middle):
                             ## a tuft is a few thousand triangles, and a few pixels by then
const NO_BATCH_META := &"no_batch"
const TUFTS := [FoliageWind.Kind.GRASS, FoliageWind.Kind.FLOWER]
## Shader parameters that differ per prop and so don't split batches: height and tint go into
## each copy's custom data; rustle is a bush thing.
const PER_COPY_PARAMS := [&"prop_height", &"green_tint", &"rustle", &"batched"]

static func apply(level: Node) -> void:
	var groups := {}       # key -> Array of [MeshInstance3D, custom data]
	var materials := {}    # look key -> shared batched ShaderMaterial
	var seen := {}         # a prop can carry two FoliageWinds (a tree's sway and its tint)
	for node in level.find_children("*", "", true, false):
		var wind := node as FoliageWind
		if wind == null or wind.kind == FoliageWind.Kind.BUSH:
			continue
		var tuft := wind.kind in TUFTS
		for n in wind.get_parent().find_children("*", "MeshInstance3D", true, false):
			var mi := n as MeshInstance3D
			if seen.has(mi):
				continue
			seen[mi] = true
			var mat := _wind_material(mi)
			if mat == null:
				continue
			var look := _look(mat)
			if not materials.has(look):
				var shared := mat.duplicate() as ShaderMaterial
				shared.set_shader_parameter(&"batched", true)
				materials[look] = shared
			var p := mi.global_position
			var side := TUFT_CHUNK if tuft else CHUNK
			var key := "%d|%s|%d|%d|%d|%d" % [mi.mesh.get_instance_id(), look, mi.cast_shadow, int(tuft),
					floori(p.x / side), floori(p.z / side)]
			if not groups.has(key):
				groups[key] = []
			(groups[key] as Array).append([mi, _custom(mat)])
	for key: String in groups:
		var list: Array = groups[key]
		if list.size() >= MIN_COPIES:
			_build(level, list, materials[key.get_slice("|", 1)], key.get_slice("|", 3) == "1")

## The wind material on a plain one-surface mesh that's still drawn, or null.
static func _wind_material(mi: MeshInstance3D) -> ShaderMaterial:
	if mi.mesh == null or mi.mesh.get_surface_count() != 1 or not mi.is_visible_in_tree() or mi.has_meta(NO_BATCH_META):
		return null
	if mi.material_override != null:
		return null
	var mat := mi.get_surface_override_material(0) as ShaderMaterial
	return mat if mat != null and mat.shader == FoliageWind.SHADER else null

## What the material looks like: every shader parameter but the per-copy ones.
static func _look(mat: ShaderMaterial) -> String:
	var parts := PackedStringArray()
	for u in mat.shader.get_shader_uniform_list():
		var pname := StringName(u["name"])
		if pname in PER_COPY_PARAMS:
			continue
		var v: Variant = mat.get_shader_parameter(pname)
		parts.append("%s=%s" % [pname, (v as Resource).get_instance_id() if v is Resource else v])
	return ",".join(parts)

## A copy's own values for the shader: r = its height, gba = its tint (in linear colour, as the
## renderer would have made of the green_tint uniform).
static func _custom(mat: ShaderMaterial) -> Color:
	var h: Variant = mat.get_shader_parameter(&"prop_height")
	var t: Variant = mat.get_shader_parameter(&"green_tint")
	var tint := Color.WHITE
	if t is Color:
		tint = t
	elif t is Vector3:
		tint = Color(t.x, t.y, t.z)
	tint = tint.srgb_to_linear()
	return Color(float(h) if h != null else 1.0, tint.r, tint.g, tint.b)

static func _build(level: Node, list: Array, material: ShaderMaterial, tuft: bool) -> void:
	var first := list[0][0] as MeshInstance3D
	var center := Vector3.ZERO
	var range_end := 0.0     # the farthest any copy is drawn
	var unlimited := false   # ...or some copy has no limit
	for item: Array in list:
		var mi := item[0] as MeshInstance3D
		center += mi.global_position
		unlimited = unlimited or mi.visibility_range_end <= 0.0
		range_end = maxf(range_end, mi.visibility_range_end)
	center /= list.size()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true   # set before the count
	mm.mesh = first.mesh
	mm.instance_count = list.size()
	var to_local := Transform3D(Basis.IDENTITY, -center)
	for i in list.size():
		var mi := list[i][0] as MeshInstance3D
		mm.set_instance_transform(i, to_local * mi.global_transform)
		mm.set_instance_custom_data(i, list[i][1])
		mi.visible = false   # the batch draws it now; the node (and its FoliageWind) stays
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "FoliageBatch"
	mmi.multimesh = mm
	mmi.material_override = material
	mmi.cast_shadow = first.cast_shadow
	mmi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	# the range is measured from the patch's middle, so the copies at its edges keep theirs
	var reach := 0.0 if unlimited else range_end + (TUFT_CHUNK if tuft else CHUNK) * 0.5
	if tuft:
		reach = TUFT_RANGE if reach <= 0.0 else minf(reach, TUFT_RANGE)
	if reach > 0.0:
		mmi.visibility_range_end = reach
		mmi.visibility_range_end_margin = first.visibility_range_end_margin
	level.add_child(mmi)
	mmi.global_position = center
