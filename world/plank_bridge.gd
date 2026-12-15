@tool
class_name PlankBridge
extends StaticBody3D
## A rope-and-plank footbridge, for crossing between rooftops, ledges and cliffs. Its walking
## surface runs from the origin along +Z for `length` metres, `width` wide, with its top at
## y = 0 at the start and y = `rise` at the far end (keep the slope gentle: under ~25° you can
## walk it, steeper and you slide). Posts at both ends carry two rope rails that sag a little.
## Rebuilt live in the editor.

@export var length := 5.0:
	set(v): length = v; _queue_rebuild()
@export var width := 1.6:
	set(v): width = v; _queue_rebuild()
@export var rise := 0.0:
	set(v): rise = v; _queue_rebuild()
@export var rails := true:
	set(v): rails = v; _queue_rebuild()
@export var wood_color := Color(0.62, 0.45, 0.28):
	set(v): wood_color = v; _queue_rebuild()

const PLANK_GAP := 0.06
const PLANK_DEPTH := 0.3
const ROPE := Color(0.62, 0.52, 0.36)
var _built: Node3D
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
	if _built != null:
		_built.queue_free()
	if _shape != null:
		_shape.queue_free()
	_built = Node3D.new()
	_built.name = "Built"
	add_child(_built)   # no owner: rebuilt from the exports, never saved into the scene
	var span := sqrt(length * length + rise * rise)
	var tilt := -atan2(rise, length)   # about X: a positive rise lifts the far (+Z) end
	var deck := Node3D.new()
	deck.rotation.x = tilt
	_built.add_child(deck)
	var count := maxi(2, int(span / (PLANK_DEPTH + PLANK_GAP)))
	var step := span / count
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(int(length * 100.0) * 31 + int(width * 100.0))
	for i in count:
		var plank := HouseParts.box(deck, Vector3(width * rng.randf_range(0.92, 1.0), 0.08, step - PLANK_GAP),
				wood_color.darkened(rng.randf_range(0.0, 0.15)), Vector3(rng.randf_range(-0.04, 0.04), -0.04, step * (i + 0.5)))
		plank.rotation.y = rng.randf_range(-0.03, 0.03)
	for sx: float in [-1.0, 1.0]:   # stringers under the planks
		HouseParts.box(deck, Vector3(0.1, 0.1, span), wood_color.darkened(0.3), Vector3(sx * width * 0.38, -0.12, span * 0.5))
	if rails:
		for sx: float in [-1.0, 1.0]:
			var x := sx * (width * 0.5 + 0.05)
			for end: float in [0.0, 1.0]:
				HouseParts.box(_built, Vector3(0.1, 1.1, 0.1), wood_color.darkened(0.2), Vector3(x, rise * end + 0.45, length * end))
			# the rope: a few straight pieces sagging between the posts
			var pieces := 6
			for k in pieces:
				var t0 := float(k) / pieces
				var t1 := float(k + 1) / pieces
				var a := Vector3(x, rise * t0 + 0.95 - sin(t0 * PI) * 0.25, length * t0)
				var b := Vector3(x, rise * t1 + 0.95 - sin(t1 * PI) * 0.25, length * t1)
				HouseProps._rope(_built, a, b, ROPE, 0.04)
	MeshMerge.merge(_built)
	_shape = CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(width, 0.16, span)
	_shape.shape = box
	_shape.rotation.x = tilt
	_shape.position = Vector3(0, rise * 0.5, length * 0.5) + Basis(Vector3.RIGHT, tilt) * Vector3(0, -0.08, 0)
	add_child(_shape)
