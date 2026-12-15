@tool
class_name Ladder
extends StaticBody3D
## A wooden ladder you can climb: it is on the climbable layer (Player.CLIMBABLE_MASK, the same
## as the vine walls), so walking into it starts a wall climb (player/states/wall_climb_state.gd)
## and you pop over the top onto whatever it leans against.
##
## Local space: the ladder stands on y = 0 and rises `height` metres; its back is against
## whatever is at -Z, and you climb it from the +Z side. Make it reach a little past the ledge
## (or the top of a parapet) so the climb tops out cleanly. Rebuilt live in the editor.

const CLIMB_LAYER := 1 | (1 << 8)   ## world + climbable (layer 9), like the vine walls

@export var height := 4.0:
	set(v): height = v; _queue_rebuild()
@export var width := 0.9:
	set(v): width = v; _queue_rebuild()
@export var wood_color := Color(0.55, 0.38, 0.24):
	set(v): wood_color = v; _queue_rebuild()

const RUNG_GAP := 0.34
var _built: Node3D
var _shape: CollisionShape3D
var _rebuild_queued := false

func _ready() -> void:
	collision_layer = CLIMB_LAYER
	collision_mask = CLIMB_LAYER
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
	if _built != null:
		_built.queue_free()
	if _shape != null:
		_shape.queue_free()
	_built = Node3D.new()
	_built.name = "Built"
	add_child(_built)   # no owner: rebuilt from the exports, never saved into the scene
	for sx: float in [-1.0, 1.0]:
		HouseParts.box(_built, Vector3(0.08, height, 0.08), wood_color.darkened(0.15), Vector3(sx * width * 0.5, height * 0.5, 0.06))
	var rungs := int(height / RUNG_GAP)
	for i in rungs:
		HouseParts.box(_built, Vector3(width, 0.05, 0.06), wood_color, Vector3(0, RUNG_GAP * (i + 0.6), 0.06))
	MeshMerge.merge(_built)
	_shape = CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(width, height, 0.12)
	_shape.shape = box
	_shape.position = Vector3(0, height * 0.5, 0.06)
	add_child(_shape)
