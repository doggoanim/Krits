@tool
class_name MovingPlatform
extends AnimatableBody3D
## A stone slab with a grassy top that glides back and forth between where it is placed and
## `travel` metres away (any direction: sideways ferries, up-and-down lifts), resting for
## `pause` seconds at each end. The player rides it (AnimatableBody3D with sync_to_physics).
## It moves smoothly, not in held steps like the rest of the animation, because standing on
## something that jerks along is no fun. It stays still in the editor.

@export var size := Vector3(3.0, 0.6, 3.0):
	set(v): size = v; _queue_rebuild()
@export var travel := Vector3(0, 0, 10)
@export var period := 8.0      ## seconds for a full there-and-back
@export var pause := 1.2       ## seconds resting at each end
@export_range(0.0, 1.0) var phase := 0.0   ## where in its cycle it starts, so neighbours can be out of step
@export var stone_color := Color(0.82, 0.8, 0.76):
	set(v): stone_color = v; _queue_rebuild()
@export var top_color := Color(0.42, 0.7, 0.26):
	set(v): top_color = v; _queue_rebuild()

var _origin := Vector3.ZERO
var _t := 0.0
var _built: Node3D
var _shape: CollisionShape3D
var _rebuild_queued := false

func _ready() -> void:
	sync_to_physics = true
	_origin = position
	_t = phase * period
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
	HouseParts.box(_built, Vector3(size.x, size.y - 0.12, size.z), stone_color, Vector3(0, -size.y * 0.5 - 0.06, 0))
	HouseParts.box(_built, Vector3(size.x + 0.1, 0.12, size.z + 0.1), top_color, Vector3(0, -0.06, 0))
	for sx: float in [-1.0, 1.0]:   # a couple of rough bumps underneath, so it reads as rock
		HouseParts.box(_built, Vector3(size.x * 0.45, size.y * 0.5, size.z * 0.5), stone_color.darkened(0.08),
				Vector3(sx * size.x * 0.2, -size.y - size.y * 0.2, sx * size.z * 0.12))
	MeshMerge.merge(_built)
	_shape = CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	_shape.shape = box
	_shape.position = Vector3(0, -size.y * 0.5, 0)   # the top surface is at the node's origin
	add_child(_shape)

func _physics_process(delta: float) -> void:
	if Engine.is_editor_hint() or period <= 0.0:
		return
	_t = fmod(_t + delta, period)
	position = _origin + travel * _progress(_t)

## 0 at the start, 1 at the far end, easing in and out, resting `pause` at each.
func _progress(t: float) -> float:
	var half := period * 0.5
	var move := maxf(half - pause, 0.01)
	var local := t if t < half else t - half
	var f := clampf(local / move, 0.0, 1.0)
	f = f * f * (3.0 - 2.0 * f)
	return f if t < half else 1.0 - f
