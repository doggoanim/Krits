@tool
class_name TownGate
extends Node3D
const Builds := preload("res://world/build_queue.gd")   ## loaded by path, not by class name: works before the editor has scanned it
## A big stone town gate: two round towers with red cone roofs and pennants, a gatehouse with a
## round arch, open oak doors, a raised portcullis, battlements, banners, lanterns, a crest over
## the arch, plus a stretch of curtain wall off each tower. Colours, banners and sizes are all
## exports (Colors / Banners / Size groups in the Inspector).
##
## Local space: you walk through the passage along Z. -Z is the OUTSIDE (the road in), +Z is
## the INSIDE (the town). The ground is y = 0 and the passage is centred on x = 0. Put a
## RegionGate (or nothing) in the passage yourself; this node only builds the stonework and
## its collision. Every look is set from the exports below and rebuilds live in the editor.

const MIST_SHADER := preload("res://shading/gate_mist.gdshader")
const CREAK := preload("res://sounds/SFX/chest_opening.wav")
const THUD := preload("res://sounds/SFX/others/wood_chop.ogg")
const RATTLE := preload("res://sounds/SFX/others/hammer_tink.ogg")
const PLAYER_LAYER := 1 << 1
const NOTICE_COOLDOWN := 4.0
const DARKEN := 0.22   ## plinths, footings and the arch lining are the main colour this much darker
const CHEESE := Color(0.98, 0.82, 0.3)
const SLIT := Color(0.12, 0.1, 0.12)

@export_group("Size")
@export var passage_width := 7.0:
	set(v): passage_width = v; _queue_rebuild()
@export var arch_spring := 4.5:          ## height where the arch starts to curve
	set(v): arch_spring = v; _queue_rebuild()
@export var gatehouse_height := 11.0:
	set(v): gatehouse_height = v; _queue_rebuild()
@export var depth := 4.0:                ## thickness of the gatehouse (length of the passage)
	set(v): depth = v; _queue_rebuild()
@export var pier_width := 2.5:           ## solid stone either side of the arch
	set(v): pier_width = v; _queue_rebuild()
@export var tower_radius := 3.0:
	set(v): tower_radius = v; _queue_rebuild()
@export var tower_height := 14.0:
	set(v): tower_height = v; _queue_rebuild()
@export var wall_length_left := 8.0:     ## curtain wall running off the -X tower (0 = none)
	set(v): wall_length_left = v; _queue_rebuild()
@export var wall_length_right := 8.0:    ## curtain wall running off the +X tower (0 = none)
	set(v): wall_length_right = v; _queue_rebuild()
@export var wall_height := 6.0:
	set(v): wall_height = v; _queue_rebuild()
@export var foundation_depth := 0.0:     ## how far the stonework carries on below y = 0 (into water, down a slope)
	set(v): foundation_depth = v; _queue_rebuild()

@export_group("Colors")
@export var gate_color := Color(0.8, 0.76, 0.68):         ## gatehouse and towers
	set(v): gate_color = v; _queue_rebuild()
@export var gate_trim_color := Color(0.7, 0.66, 0.58):    ## arch stones, bands, parapets on the gatehouse and towers
	set(v): gate_trim_color = v; _queue_rebuild()
@export var wall_color := Color(0.8, 0.76, 0.68):         ## the curtain walls
	set(v): wall_color = v; _queue_rebuild()
@export var wall_trim_color := Color(0.7, 0.66, 0.58):    ## the curtain walls' parapets
	set(v): wall_trim_color = v; _queue_rebuild()
@export var roof_color := Color(0.745, 0.2, 0.12):
	set(v): roof_color = v; _queue_rebuild()
@export var door_color := Color(0.5, 0.33, 0.2):
	set(v): door_color = v; _queue_rebuild()
@export var metal_color := Color(0.2, 0.2, 0.23):         ## portcullis, door bands and studs
	set(v): metal_color = v; _queue_rebuild()
@export var gold_color := Color(0.92, 0.74, 0.28):        ## banner rods, crest rim, finials
	set(v): gold_color = v; _queue_rebuild()

@export_group("Banners")
@export var show_banners := true:
	set(v): show_banners = v; _queue_rebuild()
@export var banner_color := Color(0.745, 0.2, 0.12):
	set(v): banner_color = v; _queue_rebuild()
@export var banner_top := 8.7:            ## height of the banner rod above the ground
	set(v): banner_top = v; _queue_rebuild()
@export var banner_size := Vector2(1.5, 4.2):
	set(v): banner_size = v; _queue_rebuild()
@export var banner_offset := 0.0:         ## sideways shift from the middle of each pier (+ = away from the arch)
	set(v): banner_offset = v; _queue_rebuild()

@export_group("Gate")
## On: the doors swing open as the player walks up from the inside, and close again behind
## them. Off: the gate is locked; the doors stay shut and solid, and say so.
@export var can_open := false:
	set(v): can_open = v; _queue_rebuild()
@export var open_distance := 7.0          ## how far in front of the inside face the doors notice you
## Also open for the player walking up from the outside (a gate inside a level, with walkable
## ground on both sides, rather than one leading off it).
@export var open_both_ways := false:
	set(v): open_both_ways = v; _queue_rebuild()
@export var open_time := 1.2              ## seconds for the doors to swing fully open
@export var locked_text := "The gate is locked."

@export_group("Mist")
## A white mist just outside the gate that hides whatever is beyond (the level edge, when the
## gate leads to another level).
@export var show_mist := true:
	set(v): show_mist = v; _queue_rebuild()
@export var mist_color := Color(1, 1, 1, 1):
	set(v): mist_color = v; _queue_rebuild()
@export var mist_depth := 4.0:            ## how far out the layers reach
	set(v): mist_depth = v; _queue_rebuild()

var _root: Node3D
var _rebuild_queued := false
var _leaves: Array[Node3D] = []        ## door hinges; rotation.y swings them (see _door_angle)
var _approach: Area3D
var _open_t := 0.0                     ## 0 = shut, 1 = fully open
var _was_moving := false
var _last_step := -1
var _notice_left := 0.0

func _ready() -> void:
	Builds.defer_or_run(_rebuild)   # spread over frames while a level loads (see BuildQueue)

func _queue_rebuild() -> void:
	if _rebuild_queued or not is_inside_tree():
		return
	_rebuild_queued = true
	_rebuild.call_deferred()

func _rebuild() -> void:
	_rebuild_queued = false
	if not is_inside_tree():
		return
	if _root != null:
		_root.queue_free()
	_root = Node3D.new()
	_root.name = "Built"
	add_child(_root)   # no owner: rebuilt from the exports, never saved into the scene
	_gatehouse()
	_arch()
	_portcullis()
	_doors()
	if show_mist:
		_mist()
	for side: float in [-1.0, 1.0]:
		_tower(side)
		if _wall_length(side) > 0.0:
			_curtain_wall(side)
	if foundation_depth > 0.0:
		_foundations()
	_battlements(Vector3(0, gatehouse_height, 0), _half_span() * 2.0, depth, gate_color, gate_trim_color)
	if show_banners:
		_banners()
	_lanterns()
	_crest(-1.0)
	_crest(1.0)
	var sway := ClothSway.new()
	_root.add_child(sway)
	MeshMerge.merge(_root)   # hundreds of stone/wood/iron parts -> one mesh, a surface per colour
	if not Engine.is_editor_hint():
		_collision()
		_approach_zone()

# ------------------------------------------------------------------ geometry

func _wall_length(side: float) -> float:
	return wall_length_right if side > 0.0 else wall_length_left

func _half_span() -> float:
	return passage_width * 0.5 + pier_width

func _radius() -> float:
	return passage_width * 0.5

func _crown() -> float:
	return arch_spring + _radius()

## The gatehouse block: two piers and the stone above the arch, filled down to the curve.
func _gatehouse() -> void:
	var half := passage_width * 0.5
	for side: float in [-1.0, 1.0]:
		var x := side * (half + pier_width * 0.5)
		_stone(Vector3(pier_width, gatehouse_height, depth), Vector3(x, gatehouse_height * 0.5, 0))
		_plinth(Vector3(pier_width + 0.3, 0.6, depth + 0.3), Vector3(x, 0.3, 0))
	# above the arch: thin vertical strips, each going down to the curve at its x
	var strips := 16
	var w := passage_width / strips
	for i in strips:
		var x0 := -half + w * i
		var xc := x0 + w * 0.5
		var curve_y := arch_spring + sqrt(maxf(0.0, half * half - xc * xc))
		var bottom := curve_y - 0.15
		var h := gatehouse_height - bottom
		_stone(Vector3(w + 0.02, h, depth), Vector3(xc, bottom + h * 0.5, 0))
	# string course (a projecting band) on both faces, and some block texture
	for face: float in [-1.0, 1.0]:
		var z := face * (depth * 0.5 + 0.08)
		HouseParts.box(_root, Vector3(_half_span() * 2.0 + 0.2, 0.3, 0.3), gate_trim_color, Vector3(0, gatehouse_height - 1.6, z))
		_block_texture(face)

## Loose ashlar blocks set a hair proud of each face so the walls read as masonry.
func _block_texture(face: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7 + int(face)
	var half := passage_width * 0.5
	var z := face * (depth * 0.5 + 0.03)
	for row in int(gatehouse_height / 0.8):
		var y := 0.9 + row * 0.8
		if y > gatehouse_height - 2.0:
			break
		for side: float in [-1.0, 1.0]:
			var x := side * (half + rng.randf_range(0.5, pier_width - 0.5))
			if rng.randf() < 0.75:
				HouseParts.box(_root, Vector3(rng.randf_range(0.6, 1.1), 0.62, 0.06), gate_color.darkened(rng.randf_range(0.02, 0.1)), Vector3(x, y, z))

## The arch: wedge stones (voussoirs) on both faces with a keystone, and an underside lined
## with stone segments so the passage ceiling is smooth.
func _arch() -> void:
	var r := _radius()
	var count := 13
	for i in count:
		var a0 := PI * float(i) / count
		var a1 := PI * float(i + 1) / count
		var mid := (a0 + a1) * 0.5
		var chord := 2.0 * (r + 0.4) * sin((a1 - a0) * 0.5) + 0.03
		var key := i == count / 2
		for face: float in [-1.0, 1.0]:
			var ring := r + (0.55 if key else 0.4)
			var pos := Vector3(cos(mid) * ring, arch_spring + sin(mid) * ring, face * (depth * 0.5 + 0.12))
			var stone := HouseParts.box(_root, Vector3(chord, 1.1 if key else 0.8, 0.3), gate_trim_color if i % 2 == 0 else _dark(gate_color), pos)
			stone.rotation.z = mid - PI * 0.5
		var lining := HouseParts.box(_root, Vector3(2.0 * r * sin((a1 - a0) * 0.5) + 0.04, 0.3, depth - 0.02), _dark(gate_color), Vector3(cos(mid) * (r + 0.15), arch_spring + sin(mid) * (r + 0.15), 0))
		lining.rotation.z = mid - PI * 0.5
	for side: float in [-1.0, 1.0]:   # impost blocks where the curve starts
		for face: float in [-1.0, 1.0]:
			HouseParts.box(_root, Vector3(0.7, 0.35, 0.4), gate_trim_color, Vector3(side * (r + 0.15), arch_spring - 0.1, face * (depth * 0.5 + 0.1)))

## A raised iron portcullis showing in the top of the arch, just inside the outer face.
func _portcullis() -> void:
	var r := _radius()
	var z := -depth * 0.5 + 0.7
	var bottom := arch_spring + 0.6
	var x := -r + 0.35
	while x < r - 0.3:
		var top := arch_spring + sqrt(maxf(0.0, r * r - x * x)) - 0.05
		if top > bottom + 0.2:
			HouseParts.box(_root, Vector3(0.1, top - bottom, 0.1), metal_color, Vector3(x, (top + bottom) * 0.5, z))
			var spike := PlayProps._mesh(_root, PlayProps._cone(0.0, 0.08, 0.3), metal_color, Vector3(x, bottom - 0.15, z))
			spike.rotation_degrees.x = 180.0
		x += 0.55
	var y := bottom + 0.5
	while y < _crown() - 0.3:
		var span := sqrt(maxf(0.0, r * r - (y - arch_spring) * (y - arch_spring))) * 2.0 - 0.2
		HouseParts.box(_root, Vector3(span, 0.09, 0.12), metal_color, Vector3(0, y, z))
		y += 0.7

## Two oak leaves hung on the INSIDE face. Shut, they close the passage (and are solid); open,
## they swing outward and lie flat against the passage walls. Each leaf is an AnimatableBody3D
## on a hinge pivot, so it pushes the player properly while it moves.
func _doors() -> void:
	_leaves.clear()
	var half := passage_width * 0.5
	var leaf_w := half - 0.05
	var leaf_h := arch_spring - 0.15
	var hinge_z := depth * 0.5 - 0.35
	for side: float in [-1.0, 1.0]:
		# The body itself sits on the hinge and is the thing that turns (a parent node's rotation
		# does not reach the physics server, so the collision would stay shut).
		var hinge := AnimatableBody3D.new()
		hinge.name = "Hinge"
		hinge.position = Vector3(side * (half - 0.08), 0, hinge_z)
		_root.add_child(hinge)
		var leaf := Node3D.new()
		leaf.name = "Leaf"
		leaf.position = Vector3(-side * leaf_w * 0.5, 0, 0)   # the leaf reaches from the hinge to the middle
		hinge.add_child(leaf)
		# planks follow the arch: each one is as tall as the curve above where it stands when shut,
		# so the closed pair fills the whole opening (an iron cap on each top traces the curve)
		var planks := 10
		var pw := leaf_w / planks
		var hinge_x := side * (half - 0.08)
		for i in planks:
			var px := -leaf_w * 0.5 + (i + 0.5) * pw
			var d := absf(hinge_x - side * leaf_w * 0.5 + px)   # distance from the passage middle, shut
			var top := _arch_height(d, half) - 0.1
			HouseParts.box(leaf, Vector3(pw - 0.02, top, 0.14), door_color.lightened(0.04 * (i % 2)), Vector3(px, top * 0.5, 0))
			HouseParts.box(leaf, Vector3(pw + 0.01, 0.12, 0.2), metal_color, Vector3(px, top - 0.06, 0))
		for by: float in [0.6, leaf_h * 0.5, leaf_h - 0.6]:
			for face: float in [-1.0, 1.0]:
				HouseParts.box(leaf, Vector3(leaf_w, 0.16, 0.05), metal_color, Vector3(0, by, face * 0.09))
				for k in 4:
					PlayProps._ball(leaf, 0.05, metal_color.lightened(0.2), Vector3(-leaf_w * 0.4 + k * leaf_w * 0.27, by, face * 0.12))
		for face: float in [-1.0, 1.0]:
			PlayProps._ball(leaf, 0.14, gold_color.darkened(0.25), Vector3(-side * leaf_w * 0.38, leaf_h * 0.45, face * 0.14), Vector3(1, 1, 0.3))
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		var full_h := _crown() - 0.2
		box.size = Vector3(leaf_w, full_h, 0.2)
		shape.shape = box
		shape.position.y = full_h * 0.5
		leaf.add_child(shape)
		MeshMerge.merge(leaf)   # the leaf's planks, bands and studs swing together: one mesh
		hinge.set_meta(&"side", side)
		_leaves.append(hinge)
	_pose_doors()

## Height of the arch's underside at `d` metres from the middle of an opening of half-width `half`.
func _arch_height(d: float, half: float) -> float:
	return arch_spring + sqrt(maxf(0.0, half * half - d * d))

## Open angle for a leaf: it swings outward (toward -Z) until it lies along its wall.
func _door_angle(side: float) -> float:
	return -side * PI * 0.5 * _ease(_open_t)

static func _ease(t: float) -> float:
	return t * t * (3.0 - 2.0 * t)

func _pose_doors() -> void:
	for hinge in _leaves:
		if is_instance_valid(hinge):
			hinge.rotation.y = _door_angle(float(hinge.get_meta(&"side")))

## Watches for the player in front of the inside face and in the passage.
func _approach_zone() -> void:
	_approach = Area3D.new()
	_approach.name = "Approach"
	_approach.collision_layer = 0
	_approach.collision_mask = PLAYER_LAYER
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	var reach := depth + open_distance * (2.0 if open_both_ways else 1.0)
	box.size = Vector3(passage_width + 2.0, arch_spring + 2.0, reach)
	shape.shape = box
	var middle := 0.0 if open_both_ways else -depth * 0.5 + reach * 0.5
	shape.position = Vector3(0, box.size.y * 0.5, middle)
	_approach.add_child(shape)
	_root.add_child(_approach)
	_approach.body_entered.connect(_on_approach)

func _on_approach(body: Node3D) -> void:
	if body is Player and not can_open and _notice_left <= 0.0:
		_notice_left = NOTICE_COOLDOWN
		Events.notice.emit(locked_text)
		PropSfx.play_at(self, RATTLE, global_transform * Vector3(0, 1.5, depth * 0.5), Vector2(0.45, 0.55), -4.0)

func _player_near() -> bool:
	if _approach == null:
		return false
	var p := get_tree().get_first_node_in_group(&"player") as Node3D
	return p != null and _approach.overlaps_body(p)

func _process(delta: float) -> void:
	if Engine.is_editor_hint() or _leaves.is_empty():
		return
	_notice_left = maxf(_notice_left - delta, 0.0)
	var target := 1.0 if can_open and _player_near() else 0.0
	var before := _open_t
	_open_t = move_toward(_open_t, target, delta / maxf(open_time, 0.05))
	var moving := _open_t != before
	if moving and not _was_moving:
		PropSfx.play_at(self, CREAK, global_transform * Vector3(0, 2.0, depth * 0.5), Vector2(0.5, 0.6) if target > 0.5 else Vector2(0.42, 0.5), -2.0)
	if not moving and _was_moving and _open_t == 0.0:
		PropSfx.play_at(self, THUD, global_transform * Vector3(0, 1.0, depth * 0.5), Vector2(0.45, 0.55), -2.0)
	_was_moving = moving
	var step := Choppy.index()
	if step != _last_step:   # held poses, like every other animated thing (see Choppy)
		_last_step = step
		_pose_doors()

## Stacked mist curtains just outside the outer face: wispy in front, solid at the back.
func _mist() -> void:
	var w := passage_width + 5.0   # wide enough that the soft side edges sit behind the piers
	var h := _crown() + 1.2
	var layers := 4
	for k in layers:
		var f := float(k) / float(layers - 1)
		var quad := QuadMesh.new()
		quad.size = Vector2(w + f * 2.0, h + f * 1.0)
		var mat := ShaderMaterial.new()
		mat.shader = MIST_SHADER
		mat.set_shader_parameter(&"mist_color", mist_color)
		mat.set_shader_parameter(&"density", lerpf(0.35, 1.6, f))
		mat.set_shader_parameter(&"seed", float(k) * 1.7)
		mat.set_shader_parameter(&"drift", 0.04 + 0.02 * k)
		var mi := MeshInstance3D.new()
		mi.mesh = quad
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = Vector3(0, quad.size.y * 0.5 - 0.6, -depth * 0.5 - 0.3 - f * mist_depth)
		mi.sorting_offset = -f * 10.0   # farther layers draw first
		_root.add_child(mi)

## A round tower with arrow slits, a crenellated rim and a red cone roof with a pennant.
func _tower(side: float) -> void:
	var x := side * (_half_span() + tower_radius * 0.55)
	var base := Vector3(x, 0, 0)
	HouseParts.cylinder(_root, tower_radius, tower_height, gate_color, base + Vector3(0, tower_height * 0.5, 0))
	HouseParts.cylinder(_root, tower_radius + 0.25, 0.8, gate_trim_color, base + Vector3(0, 0.4, 0))
	HouseParts.cylinder(_root, tower_radius + 0.15, 0.3, gate_trim_color, base + Vector3(0, gatehouse_height - 1.6, 0))
	HouseParts.cylinder(_root, tower_radius + 0.35, 0.5, gate_trim_color, base + Vector3(0, tower_height - 0.25, 0))
	# merlons around the rim
	var merlons := 12
	for i in merlons:
		var a := TAU * i / merlons
		var m := HouseParts.box(_root, Vector3(0.8, 1.0, 0.5), gate_color, base + Vector3(cos(a) * (tower_radius + 0.1), tower_height + 0.5, sin(a) * (tower_radius + 0.1)))
		m.rotation.y = -a + PI * 0.5
	# cone roof sitting inside the rim, and a pennant
	var roof_h := tower_radius * 2.2
	PlayProps._mesh(_root, PlayProps._cone(0.0, tower_radius + 0.2, roof_h), roof_color, base + Vector3(0, tower_height + 0.3 + roof_h * 0.5, 0))
	var tip := base + Vector3(0, tower_height + 0.3 + roof_h, 0)
	HouseParts.cylinder(_root, 0.06, 2.2, metal_color, tip + Vector3(0, 1.0, 0))
	PlayProps._ball(_root, 0.14, gold_color, tip + Vector3(0, 2.15, 0))
	var flag := HouseProps._cloth_sheet(_root, Vector2(1.6, 0.8), banner_color, tip + Vector3(0, 1.65, 0), randf() * TAU, 0.35)
	flag.rotation_degrees = Vector3(0, 90, 90)   # streams sideways off the pole
	flag.position += Vector3(0, 0, 0.8 * side)
	# arrow slits facing out and in
	for level: float in [3.0, 7.0, 10.5]:
		if level > tower_height - 1.5:
			continue
		for a: float in [-PI * 0.5, PI * 0.5, side * 0.0 + (0.0 if side > 0 else PI)]:
			var dir := Vector3(cos(a), 0, sin(a))
			var s := HouseParts.box(_root, Vector3(0.22, 1.1, 0.12), SLIT, base + dir * (tower_radius - 0.02) + Vector3(0, level, 0))
			s.rotation.y = -a + PI * 0.5

## A crenellated parapet along the top of a wall `length` long (along X) and `thick` deep.
func _battlements(top_center: Vector3, length: float, thick: float, stone: Color, trim: Color) -> void:
	HouseParts.box(_root, Vector3(length + 0.3, 0.4, thick + 0.3), trim, top_center + Vector3(0, 0.2, 0))
	var n := int(length / 1.3)
	for face: float in [-1.0, 1.0]:
		for i in n:
			var x := -length * 0.5 + 0.65 + i * 1.3
			HouseParts.box(_root, Vector3(0.75, 1.0, 0.45), stone, top_center + Vector3(x, 0.9, face * (thick * 0.5 - 0.1)))

## A lower wall stretching away from each tower.
func _curtain_wall(side: float) -> void:
	var wall_length := _wall_length(side)
	var start := _half_span() + tower_radius * 1.3
	var center := Vector3(side * (start + wall_length * 0.5), 0, 0)
	var thick := 1.6
	_stone(Vector3(wall_length, wall_height, thick), center + Vector3(0, wall_height * 0.5, 0), wall_color)
	_plinth(Vector3(wall_length, 0.5, thick + 0.3), center + Vector3(0, 0.25, 0), wall_color)
	_battlements(center + Vector3(0, wall_height, 0), wall_length, thick, wall_color, wall_trim_color)
	for k in int(wall_length / 2.5):   # buttresses on the outside face
		var x := center.x - wall_length * 0.5 + 1.25 + k * 2.5
		HouseParts.box(_root, Vector3(0.7, wall_height * 0.7, 0.8), _dark(wall_color), Vector3(x, wall_height * 0.35, -thick * 0.5 - 0.35))

## Long cloth banners hanging from gold rods on both piers, outside and inside. Height, size and
## sideways position come from the Banners exports.
func _banners() -> void:
	var half := passage_width * 0.5
	var w := banner_size.x
	var h := banner_size.y
	for face: float in [-1.0, 1.0]:
		for side: float in [-1.0, 1.0]:
			var x := side * (half + pier_width * 0.5 + banner_offset)
			var z := face * (depth * 0.5 + 0.2)
			var top := banner_top
			HouseParts.box(_root, Vector3(w + 0.3, 0.12, 0.12), gold_color, Vector3(x, top + 0.05, z))
			for cap: float in [-1.0, 1.0]:
				PlayProps._ball(_root, 0.1, gold_color, Vector3(x + cap * (w * 0.5 + 0.2), top + 0.05, z))
			var cloth := HouseProps._cloth_sheet(_root, Vector2(w, h), banner_color, Vector3(x, top - h * 0.5 - 0.05, z + face * 0.03), randf() * TAU, 0.06)   # mesh is centred: hang it below the rod
			if face < 0.0:
				cloth.rotation.y = PI
			# a cheese-wedge charge on each banner (Chesburg!), set just in front of the cloth
			var badge := Node3D.new()
			badge.position = Vector3(x, top - h * 0.38, z + face * 0.08)
			badge.rotation.y = 0.0 if face > 0.0 else PI
			_root.add_child(badge)
			_cheese(badge, w * 0.37)

## A little cheese wedge: a triangular slab with a few holes, facing +Z.
func _cheese(parent: Node3D, size: float) -> void:
	var mesh := PrismMesh.new()
	mesh.size = Vector3(size * 1.3, size, 0.06)
	mesh.left_to_right = 0.15
	PlayProps._mesh(parent, mesh, CHEESE, Vector3.ZERO)
	for h: Vector3 in [Vector3(-0.12, -0.12, 0.035), Vector3(0.14, -0.2, 0.035), Vector3(0.0, 0.05, 0.035)]:
		PlayProps._ball(parent, size * 0.09, CHEESE.darkened(0.25), h * size * 1.6, Vector3(1, 1, 0.3))

## Wall lanterns either side of the arch on both faces (they light at dusk via NightLamp).
func _lanterns() -> void:
	var half := passage_width * 0.5
	for face: float in [-1.0, 1.0]:
		for side: float in [-1.0, 1.0]:
			var lantern := HouseProps.lantern()
			lantern.position = Vector3(side * (half + 0.55), arch_spring - 1.3, face * depth * 0.5)
			lantern.rotation.y = 0.0 if face > 0.0 else PI
			_root.add_child(lantern)

## Stone carried on below ground (into water or down a bank) under the piers, towers and walls,
## darker and a little wider, like weathered footings.
func _foundations() -> void:
	var d := foundation_depth
	_plinth(Vector3(_half_span() * 2.0 + 0.4, d, depth + 0.4), Vector3(0, -d * 0.5, 0))
	for side: float in [-1.0, 1.0]:
		var tx := side * (_half_span() + tower_radius * 0.55)
		HouseParts.cylinder(_root, tower_radius + 0.3, d, _dark(gate_color), Vector3(tx, -d * 0.5, 0))
		var wl := _wall_length(side)
		if wl > 0.0:
			var start := _half_span() + tower_radius * 1.3
			_plinth(Vector3(wl, d, 1.9), Vector3(side * (start + wl * 0.5), -d * 0.5, 0), wall_color)
		# a green waterline band of weed and moss where the footings meet the surface
	HouseParts.box(_root, Vector3(_half_span() * 2.0 + 0.45, 0.25, depth + 0.45), Color(0.32, 0.45, 0.3), Vector3(0, -0.15, 0))

## A heraldic shield over the arch, with a cheese wedge on it; `face` -1 = outside, 1 = inside.
func _crest(face: float) -> void:
	var at := Vector3(0, _crown() + 1.1, face * (depth * 0.5 + 0.15))
	var crest := Node3D.new()
	crest.position = at
	crest.rotation.y = 0.0 if face > 0.0 else PI
	_root.add_child(crest)
	HouseParts.box(crest, Vector3(1.7, 1.5, 0.2), gold_color.darkened(0.15), Vector3(0, 0.15, 0))
	PlayProps._mesh(crest, PlayProps._cone(0.0, 0.85, 0.9), gold_color.darkened(0.15), Vector3(0, -0.95, 0)).rotation_degrees.x = 180.0
	HouseParts.box(crest, Vector3(1.45, 1.3, 0.22), banner_color, Vector3(0, 0.15, 0.02))
	var badge := Node3D.new()
	badge.position = Vector3(0, 0.1, 0.16)
	crest.add_child(badge)
	_cheese(badge, 0.75)

# ------------------------------------------------------------------- helpers

func _stone(size: Vector3, pos: Vector3, color := Color.TRANSPARENT) -> MeshInstance3D:
	return HouseParts.box(_root, size, gate_color if color.a == 0.0 else color, pos)

func _plinth(size: Vector3, pos: Vector3, color := Color.TRANSPARENT) -> MeshInstance3D:
	return HouseParts.box(_root, size, _dark(gate_color if color.a == 0.0 else color), pos)

func _dark(color: Color) -> Color:
	return color.darkened(DARKEN)

## Solid parts: piers, the mass above the arch, towers and curtain walls. The passage and the
## space under the arch stay open.
func _collision() -> void:
	var body := StaticBody3D.new()
	body.name = "Collision"
	_root.add_child(body)
	var half := passage_width * 0.5
	for side: float in [-1.0, 1.0]:
		_box_shape(body, Vector3(pier_width, gatehouse_height, depth), Vector3(side * (half + pier_width * 0.5), gatehouse_height * 0.5, 0))
		var tx := side * (_half_span() + tower_radius * 0.55)
		var cyl := CylinderShape3D.new()
		cyl.radius = tower_radius + 0.2
		cyl.height = tower_height + 1.0
		var cs := CollisionShape3D.new()
		cs.shape = cyl
		cs.position = Vector3(tx, (tower_height + 1.0) * 0.5, 0)
		body.add_child(cs)
		var wl := _wall_length(side)
		if wl > 0.0:
			var start := _half_span() + tower_radius * 1.3
			_box_shape(body, Vector3(wl, wall_height + 1.0, 1.9), Vector3(side * (start + wl * 0.5), (wall_height + 1.0) * 0.5, 0))
	var above := gatehouse_height - _crown() + 0.3
	_box_shape(body, Vector3(passage_width, above, depth), Vector3(0, _crown() - 0.3 + above * 0.5, 0))

func _box_shape(body: StaticBody3D, size: Vector3, pos: Vector3) -> void:
	var cs := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = size
	cs.shape = b
	cs.position = pos
	body.add_child(cs)
