class_name BarredGate
extends Interactable
## A plank gate in a gap in a palisade or between rocks, barred with a beam on one side: a
## shortcut that opens from the far end of the long way round. On the barred side (local +Z)
## the player lifts the beam off (interact) and the leaves swing open, for good (story flag
## `gate_flag`). From the other side it can't be opened, and says so.
##
## Local space: the gap runs along X (`width` wide, `height` tall), centred on x = 0, ground
## at y = 0; the beam and the leaves' battens are on the +Z side, and the leaves swing open
## towards -Z. While shut, a box the size of the gap blocks it.

const WOOD := Color(0.5, 0.36, 0.24)
const WOOD_DARK := Color(0.36, 0.25, 0.17)
const IRON := Color(0.2, 0.2, 0.23)
const CREAK := preload("res://sounds/SFX/chest_opening.wav")
const THUD := preload("res://sounds/SFX/others/wood_chop.ogg")
const PLANK := 0.3            ## plank width
const OPEN_ANGLE := 100.0     ## degrees each leaf swings
const OPEN_TIME := 1.1
const NOTICE_COOLDOWN := 4.0

@export var gate_flag: StringName = &""          ## saved once it's open (empty: shut again each visit)
@export var width := 6.0
@export var height := 3.6
@export var locked_text := "It's barred from the other side."

var _leaves: Array[Node3D] = []
var _beam: Node3D
var _blocker: CollisionShape3D
var _open_t := 0.0          ## 0 shut, 1 fully open
var _opening := false
var _last_step := -1
var _notice_left := 0.0

func _ready() -> void:
	prompt_text = "Press E to lift the bar"
	prompt_height = 1.8
	super()
	_build()
	if not Engine.is_editor_hint() and gate_flag != &"" and Game.flag(gate_flag):
		_open_t = 1.0
		_beam.visible = false
		_blocker.disabled = true
	_pose()

func _build() -> void:
	var half := width * 0.5
	for side: float in [-1.0, 1.0]:   # posts either side
		HouseParts.box(self, Vector3(0.45, height + 0.6, 0.45), WOOD_DARK, Vector3(side * (half + 0.22), (height + 0.6) * 0.5, 0))
		var hinge := Node3D.new()
		hinge.position = Vector3(side * half, 0, 0)
		hinge.set_meta(&"side", side)
		add_child(hinge)
		var leaf := Node3D.new()
		hinge.add_child(leaf)
		var leaf_w := half - 0.05
		var n := int(leaf_w / PLANK)
		for i in n:   # planks, a little uneven at the top
			var x := -side * (PLANK * 0.5 + i * leaf_w / n)
			var h := height - 0.15 * float((i * 7) % 3)
			HouseParts.box(leaf, Vector3(PLANK - 0.03, h, 0.12), WOOD if i % 2 == 0 else WOOD.darkened(0.08), Vector3(x, h * 0.5 + 0.05, 0))
		for y: float in [0.7, height - 0.8]:   # battens and the beam's brackets on the barred side
			HouseParts.box(leaf, Vector3(leaf_w - 0.1, 0.22, 0.08), WOOD_DARK, Vector3(-side * leaf_w * 0.5, y, 0.1))
		HouseParts.box(leaf, Vector3(0.12, 0.5, 0.34), IRON, Vector3(-side * leaf_w * 0.75, height * 0.5, 0.2))
		MeshMerge.merge(leaf)
		_leaves.append(hinge)
	_beam = Node3D.new()
	_beam.position = Vector3(0, height * 0.5 + 0.12, 0.3)
	add_child(_beam)
	HouseParts.box(_beam, Vector3(width + 0.3, 0.26, 0.26), WOOD_DARK, Vector3.ZERO)
	var shape := CollisionShape3D.new()   # the whole gap, while it's shut
	var box := BoxShape3D.new()
	box.size = Vector3(width, height + 0.6, 0.5)
	shape.shape = box
	shape.position = Vector3(0, (height + 0.6) * 0.5, 0)
	add_child(shape)
	_blocker = shape
	for side: float in [-1.0, 1.0]:   # the posts stay solid
		var post := CollisionShape3D.new()
		var pb := BoxShape3D.new()
		pb.size = Vector3(0.45, height + 0.6, 0.45)
		post.shape = pb
		post.position = Vector3(side * (half + 0.22), (height + 0.6) * 0.5, 0)
		add_child(post)

func _on_barred_side(p: Node3D) -> bool:
	return (p.global_position - global_position).dot(global_basis.z) > 0.0

func _can_interact() -> bool:
	return not _opening and _open_t == 0.0 and player != null and _on_barred_side(player)

func _interact() -> void:
	_opening = true
	if gate_flag != &"":
		Game.set_flag(gate_flag)
	_blocker.set_deferred(&"disabled", true)
	PropSfx.play_at(self, THUD, global_transform * Vector3(0, height * 0.5, 0.4), Vector2(0.8, 0.9), -2.0)
	PropSfx.play_at(self, CREAK, global_transform * Vector3(0, 1.5, 0), Vector2(0.45, 0.55), -2.0)

func _process(delta: float) -> void:
	super(delta)
	if Engine.is_editor_hint():
		return
	_notice_left = maxf(_notice_left - delta, 0.0)
	if _in_range and player != null and _open_t == 0.0 and not _opening and not _on_barred_side(player) and _notice_left <= 0.0:
		_notice_left = NOTICE_COOLDOWN
		Events.notice.emit(locked_text)
	if not _opening:
		return
	_open_t = move_toward(_open_t, 1.0, delta / OPEN_TIME)
	if _open_t >= 1.0:
		_opening = false
	var step := Choppy.index()
	if step != _last_step or not _opening:   # held poses, like every other animated thing (see Choppy)
		_last_step = step
		_pose()

func _pose() -> void:
	var t := _open_t * _open_t * (3.0 - 2.0 * _open_t)
	for hinge in _leaves:
		hinge.rotation.y = -float(hinge.get_meta(&"side")) * deg_to_rad(OPEN_ANGLE) * t   # away from the beam
	if _beam != null:   # lifted up and off, then gone
		_beam.position.y = height * 0.5 + 0.12 + minf(_open_t * 4.0, 1.0) * 0.8
		_beam.visible = _open_t < 0.3
