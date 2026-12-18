@tool
class_name SpiritTrail
extends Node3D
## The way the water spirits lead through a level while you carry them to the Desert Town
## (see SpiritGuide): a line of points, in this node's own space, from where you come in to
## where you leave for the next level (or, in the Desert Town, to Mayor Cox). Where the way
## isn't a plain walk (a maze) one straight stretch is enough: the spirits point the way to
## go, they don't solve it for you.
##
## A level can have several: an open one with `requires_flag` set (a shortcut that opens
## later) wins over one without (the long way, always open).
## In the editor the line is drawn so the points can be checked and moved.

const GROUP := &"spirit_trail"

@export var points := PackedVector3Array():
	set(v):
		points = v
		_draw_preview()
## Only used once this story flag is set (e.g. a shortcut that opens later). Empty = always.
@export var requires_flag: StringName = &""

var _preview: MeshInstance3D

func _ready() -> void:
	add_to_group(GROUP)
	_draw_preview()

func is_open() -> bool:
	return requires_flag == &"" or Game.flag(requires_flag)

## The trail's points in world space.
func world_points() -> PackedVector3Array:
	var out := PackedVector3Array()
	for p in points:
		out.append(global_transform * p)
	return out

## The trail SpiritGuide should follow right now, or null when the level has none.
static func active(tree: SceneTree) -> SpiritTrail:
	var best: SpiritTrail = null
	for n in tree.get_nodes_in_group(GROUP):
		var t := n as SpiritTrail
		if t == null or t.points.size() < 2 or not t.is_open():
			continue
		if best == null or (t.requires_flag != &"" and best.requires_flag == &""):
			best = t
	return best

func _draw_preview() -> void:
	if not Engine.is_editor_hint() or not is_inside_tree():
		return
	if _preview == null:
		_preview = MeshInstance3D.new()
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = Color(0.45, 0.8, 1.0)
		mat.no_depth_test = true
		_preview.material_override = mat
		add_child(_preview)   # no owner: editor only, never saved
	var mesh := ImmediateMesh.new()
	if points.size() >= 2:
		mesh.surface_begin(Mesh.PRIMITIVE_LINE_STRIP)
		for p in points:
			mesh.surface_add_vertex(p + Vector3.UP * 0.5)
		mesh.surface_end()
	_preview.mesh = mesh
