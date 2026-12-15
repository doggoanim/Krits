@tool
class_name DesertHouse
extends Node3D
## An adobe house for the desert town, built from simple shapes with the toon material (same
## approach as TownGate): a thick-walled block with rounded corners, a parapet round its flat
## roof, wooden beam ends (vigas) poking out under it, arched door and windows with shutters,
## and optionally a smaller upper storey, a dome, a striped awning over the door, an outside
## stair to the roof (which you can climb) and some clutter up there.
##
## Local space: the front door is on the +Z face, centred on x = 0; the ground is y = 0; the
## footprint is `width` (X) by `depth` (Z). Everything rebuilds live in the editor from the
## exports; `house_seed` reshuffles the small things (shutters, which windows, roof clutter).
## The door is decoration (the house can't be entered).

enum Roof { PARAPET, DOME, PLAIN }

@export_group("Size")
@export var width := 7.0:
	set(v): width = v; _queue_rebuild()
@export var depth := 6.0:
	set(v): depth = v; _queue_rebuild()
@export var height := 3.6:
	set(v): height = v; _queue_rebuild()
@export var upper_floor := false:
	set(v): upper_floor = v; _queue_rebuild()
@export_range(0.3, 0.9) var upper_size := 0.55:   ## the upper storey's footprint, as a share of the ground floor's
	set(v): upper_size = v; _queue_rebuild()
@export var upper_height := 2.8:
	set(v): upper_height = v; _queue_rebuild()
@export_enum("Left:-1", "Right:1") var upper_side := -1:   ## which back corner the upper storey sits on
	set(v): upper_side = v; _queue_rebuild()

@export_group("Look")
@export var wall_color := Color(0.94, 0.84, 0.66):
	set(v): wall_color = v; _queue_rebuild()
@export var trim_color := Color(0.84, 0.68, 0.5):
	set(v): trim_color = v; _queue_rebuild()
@export var wood_color := Color(0.45, 0.3, 0.2):
	set(v): wood_color = v; _queue_rebuild()
@export var door_color := Color(0.22, 0.48, 0.56):
	set(v): door_color = v; _queue_rebuild()
@export var roof := Roof.PARAPET:
	set(v): roof = v; _queue_rebuild()
@export var dome_color := Color(0.96, 0.95, 0.9):
	set(v): dome_color = v; _queue_rebuild()

@export_group("Extras")
@export var awning := true:
	set(v): awning = v; _queue_rebuild()
@export var stairs := false:   ## an outside stair up the +X side to the roof
	set(v): stairs = v; _queue_rebuild()
@export var roof_clutter := true:
	set(v): roof_clutter = v; _queue_rebuild()
@export var house_seed := 0:
	set(v): house_seed = v; _queue_rebuild()

const PARAPET_H := 0.55
const PARAPET_T := 0.25
const CORNER_R := 0.2
const STEP_RISE := 0.3
const STEP_RUN := 0.36
const STAIR_W := 1.1
const DOOR_W := 1.1
const DOOR_H := 2.0
const WINDOW_GAP := 2.3   ## spacing between windows along a wall
const GOLD := Color(0.95, 0.76, 0.3)
const DARK := Color(0.16, 0.12, 0.12)

var _root: Node3D
var _body: StaticBody3D
var _rng := RandomNumberGenerator.new()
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
	if _root != null:
		_root.queue_free()
	_rng.seed = hash(house_seed * 104729 + 17)
	_root = Node3D.new()
	_root.name = "Built"
	add_child(_root)   # no owner: rebuilt from the exports, never saved into the scene
	_body = StaticBody3D.new()
	_body.name = "Collision"
	_root.add_child(_body)

	_block(Vector3.ZERO, width, depth, height, true)
	var top_block := Vector3(0, height, 0)
	var top_size := Vector2(width, depth)
	if upper_floor:
		var uw := width * upper_size
		var ud := depth * upper_size
		var at := Vector3(upper_side * (width - uw) * 0.5, height, -(depth - ud) * 0.5)
		_block(at, uw, ud, upper_height, false)
		top_block = at + Vector3(0, upper_height, 0)
		top_size = Vector2(uw, ud)
	if roof == Roof.DOME:
		_dome(top_block, minf(top_size.x, top_size.y))
	if awning:
		_awning()
	if stairs:
		_stairs()
	if roof_clutter:
		_clutter()
	MeshMerge.merge(_root)

# ------------------------------------------------------------------ blocks

## One storey: walls, rounded corners, parapet, beam ends, windows (and the front door when
## `ground`). `at` is the centre of its floor.
func _block(at: Vector3, w: float, d: float, h: float, ground: bool) -> void:
	_box(Vector3(w, h, d), wall_color, at + Vector3(0, h * 0.5, 0), true)
	if ground:
		_box(Vector3(w + 0.14, 0.32, d + 0.14), trim_color, at + Vector3(0, 0.16, 0))
	for sx: float in [-1.0, 1.0]:   # soft adobe corners
		for sz: float in [-1.0, 1.0]:
			HouseParts.cylinder(_root, CORNER_R, h + (PARAPET_H if roof != Roof.PLAIN else 0.0), wall_color,
					at + Vector3(sx * w * 0.5, (h + (PARAPET_H if roof != Roof.PLAIN else 0.0)) * 0.5, sz * d * 0.5))
	if roof != Roof.PLAIN:
		_parapet(at + Vector3(0, h, 0), w, d, ground and stairs)
	else:
		_box(Vector3(w + 0.2, 0.12, d + 0.2), trim_color, at + Vector3(0, h + 0.06, 0))
	_vigas(at, w, d, h)
	_windows(at, w, d, h, ground)
	if ground:
		_door(at + Vector3(0, 0, d * 0.5))
	else:
		_door(at + Vector3(0, 0, d * 0.5), 0.85)   # the upper storey opens onto the roof terrace

## The low wall round a flat roof, capped in the trim colour. `gap` leaves an opening at the
## top of the outside stair (on the +X side, toward the back).
func _parapet(top: Vector3, w: float, d: float, gap: bool) -> void:
	var y := top.y + PARAPET_H * 0.5
	for sz: float in [-1.0, 1.0]:
		_box(Vector3(w, PARAPET_H, PARAPET_T), wall_color, Vector3(top.x, y, top.z + sz * (d * 0.5 - PARAPET_T * 0.5)), true)
		_box(Vector3(w + 0.08, 0.08, PARAPET_T + 0.08), trim_color, Vector3(top.x, top.y + PARAPET_H + 0.04, top.z + sz * (d * 0.5 - PARAPET_T * 0.5)))
	for sx: float in [-1.0, 1.0]:
		var x := top.x + sx * (w * 0.5 - PARAPET_T * 0.5)
		if gap and sx > 0.0:
			# split the +X wall round the stair landing
			var landing := _stair_top_z()
			var front := d * 0.5 - (landing + STAIR_W * 0.5)
			var back := (landing - STAIR_W * 0.5) + d * 0.5
			if front > 0.1:
				_parapet_piece(Vector3(x, y, top.z + d * 0.5 - front * 0.5), front, top.y)
			if back > 0.1:
				_parapet_piece(Vector3(x, y, top.z - d * 0.5 + back * 0.5), back, top.y)
		else:
			_parapet_piece(Vector3(x, y, top.z), d, top.y)

func _parapet_piece(center: Vector3, length: float, roof_y: float) -> void:
	_box(Vector3(PARAPET_T, PARAPET_H, length), wall_color, center, true)
	_box(Vector3(PARAPET_T + 0.08, 0.08, length + 0.08), trim_color, Vector3(center.x, roof_y + PARAPET_H + 0.04, center.z))

## Round beam ends sticking out of the front and back walls just under the roof.
func _vigas(at: Vector3, w: float, d: float, h: float) -> void:
	var count := maxi(2, int(w / 0.95))
	for i in count:
		var x := at.x - w * 0.5 + w * (i + 0.5) / count
		for sz: float in [-1.0, 1.0]:
			var beam := HouseParts.cylinder(_root, 0.08, 0.42, wood_color, Vector3(x, at.y + h - 0.32, at.z + sz * (d * 0.5 + 0.18)))
			beam.rotation_degrees = Vector3(90, 0, 0)

func _windows(at: Vector3, w: float, d: float, h: float, ground: bool) -> void:
	var sill := at.y + (1.15 if ground else 0.9)
	# front face: skip the middle, where the door is
	for x in _spots(w, ground):
		_window(Vector3(at.x + x, sill, at.z + d * 0.5), 0.0)
	# the two sides
	for sx: float in [-1.0, 1.0]:
		if ground and stairs and sx > 0.0:
			continue   # the stair runs up this wall
		for z in _spots(d, false):
			if _rng.randf() < 0.3:
				continue
			_window(Vector3(at.x + sx * w * 0.5, sill, at.z + z), sx * 90.0)

## Window centres along a wall of `length`, leaving the middle free for a door when asked.
func _spots(length: float, door_gap: bool) -> Array[float]:
	var out: Array[float] = []
	var n := maxi(1, int((length - 1.2) / WINDOW_GAP))
	for i in n:
		var x := -length * 0.5 + length * (i + 0.5) / n
		if door_gap and absf(x) < DOOR_W:
			continue
		out.append(x)
	if door_gap and out.is_empty() and length > 4.4:
		out = [-length * 0.33, length * 0.33]
	return out

## An arched window on a wall face (`face` = 0 for +Z, ±90 for the ±X walls): a dark opening,
## a trim sill, and either shutters or a wooden lattice.
func _window(face_point: Vector3, face_deg: float) -> void:
	var holder := Node3D.new()
	holder.position = face_point
	holder.rotation_degrees.y = face_deg
	_root.add_child(holder)
	var w := 0.62
	var h := 0.74
	HouseParts.box(holder, Vector3(w, h, 0.08), DARK, Vector3(0, h * 0.5, 0.02))
	var arch := HouseParts.cylinder(holder, w * 0.5, 0.08, DARK, Vector3(0, h, 0.02))
	arch.rotation_degrees = Vector3(90, 0, 0)
	var frame := HouseParts.cylinder(holder, w * 0.5 + 0.08, 0.06, trim_color, Vector3(0, h, 0.0))
	frame.rotation_degrees = Vector3(90, 0, 0)
	HouseParts.box(holder, Vector3(w + 0.28, 0.08, 0.2), trim_color, Vector3(0, -0.02, 0.08))
	if _rng.randf() < 0.55:
		for s: float in [-1.0, 1.0]:   # open shutters
			HouseParts.box(holder, Vector3(w * 0.5, h, 0.05), door_color.lerp(wood_color, 0.35), Vector3(s * (w * 0.75 + 0.02), h * 0.5, 0.07))
	else:
		for i in 3:   # lattice bars
			HouseParts.box(holder, Vector3(0.04, h, 0.04), wood_color, Vector3(-w * 0.3 + w * 0.3 * i, h * 0.5, 0.08))
		HouseParts.box(holder, Vector3(w, 0.04, 0.04), wood_color, Vector3(0, h * 0.5, 0.08))

## An arched door at `face_point` (the middle of the +Z wall at floor level).
func _door(face_point: Vector3, scale := 1.0) -> void:
	var w := DOOR_W * scale
	var h := DOOR_H * scale
	var z := face_point.z
	_box(Vector3(w + 0.3, h + 0.15, 0.1), trim_color, Vector3(face_point.x, face_point.y + (h + 0.15) * 0.5, z + 0.02))
	var frame := HouseParts.cylinder(_root, w * 0.5 + 0.15, 0.1, trim_color, Vector3(face_point.x, face_point.y + h, z + 0.02))
	frame.rotation_degrees = Vector3(90, 0, 0)
	_box(Vector3(w, h, 0.1), door_color, Vector3(face_point.x, face_point.y + h * 0.5, z + 0.06))
	var top := HouseParts.cylinder(_root, w * 0.5, 0.1, door_color, Vector3(face_point.x, face_point.y + h, z + 0.06))
	top.rotation_degrees = Vector3(90, 0, 0)
	for i in 3:   # planks
		_box(Vector3(0.03, h, 0.02), door_color.darkened(0.25), Vector3(face_point.x - w * 0.25 + w * 0.25 * i, face_point.y + h * 0.5, z + 0.12))
	PlayProps._ball(_root, 0.05, GOLD, Vector3(face_point.x + w * 0.3, face_point.y + h * 0.5, z + 0.14))
	if scale >= 1.0:
		_box(Vector3(w + 0.6, 0.16, 0.55), trim_color, Vector3(face_point.x, face_point.y + 0.08, z + 0.27), true)   # doorstep

# ------------------------------------------------------------------ extras

func _dome(top: Vector3, span: float) -> void:
	var r := span * 0.32
	HouseParts.cylinder(_root, r * 1.02, 0.35, trim_color, top + Vector3(0, 0.17, 0))
	PlayProps._ball(_root, r, dome_color, top + Vector3(0, 0.35, 0), Vector3(1.0, 0.95, 1.0))
	HouseParts.cylinder(_root, 0.04, 0.6, GOLD, top + Vector3(0, 0.35 + r * 0.95 + 0.25, 0))
	PlayProps._ball(_root, 0.11, GOLD, top + Vector3(0, 0.35 + r * 0.95 + 0.55, 0))
	var shape := CylinderShape3D.new()
	shape.radius = r * 0.8
	shape.height = r * 0.9
	_shape(shape, top + Vector3(0, 0.35 + shape.height * 0.5, 0))

## Posts and a striped, sloping canopy over the front door, with a fluttering valance.
func _awning() -> void:
	var colors: Array = DesertProps.cloth_colors(_rng)
	var span := 2.6
	var reach := 1.7
	var z0 := depth * 0.5
	var high := 2.75
	var low := 2.35
	for s: float in [-1.0, 1.0]:
		HouseParts.box(_root, Vector3(0.1, low, 0.1), wood_color, Vector3(s * span * 0.5, low * 0.5, z0 + reach))
	HouseParts.box(_root, Vector3(span + 0.1, 0.1, 0.1), wood_color, Vector3(0, low, z0 + reach))
	var stripes := 6
	var sw := span / stripes
	var slope := rad_to_deg(atan2(high - low, reach))
	for i in stripes:
		HouseParts.box(_root, Vector3(sw, 0.04, reach / cos(deg_to_rad(slope)) + 0.1), colors[i % 2],
				Vector3(-span * 0.5 + sw * (i + 0.5), (high + low) * 0.5 + 0.06, z0 + reach * 0.5), Vector3(slope, 0, 0))
		HouseProps._cloth_sheet(_root, Vector2(sw, 0.26), colors[i % 2], Vector3(-span * 0.5 + sw * (i + 0.5), low - 0.13, z0 + reach + 0.05), float(i), 0.04)
	var sway := ClothSway.new()
	sway.name = "ClothSway"
	_root.add_child(sway)

## Where the outside stair reaches the roof (local z of its top step).
func _stair_top_z() -> float:
	var steps := ceili(height / STEP_RISE)
	return depth * 0.5 - 0.3 - steps * STEP_RUN + STEP_RUN * 0.5

## A solid adobe stair up the +X side, from the front corner back toward the roof.
func _stairs() -> void:
	var steps := ceili(height / STEP_RISE)
	var x := width * 0.5 + STAIR_W * 0.5
	for i in steps:
		var top := minf((i + 1) * STEP_RISE, height)
		var z := depth * 0.5 - 0.3 - i * STEP_RUN - STEP_RUN * 0.5
		_box(Vector3(STAIR_W, top, STEP_RUN), wall_color if i % 2 == 0 else wall_color.darkened(0.03), Vector3(x, top * 0.5, z), true)
		_box(Vector3(STAIR_W + 0.04, 0.05, STEP_RUN + 0.02), trim_color, Vector3(x, top + 0.025, z))
	# a little landing level with the roof, so you step straight across the gap in the parapet
	var landing_z := _stair_top_z() - STEP_RUN
	_box(Vector3(STAIR_W, height, STAIR_W), wall_color, Vector3(x, height * 0.5, landing_z - STAIR_W * 0.5 + STEP_RUN * 0.5), true)

## A rug, pots and a barrel on the open part of the roof.
func _clutter() -> void:
	if roof == Roof.PLAIN:
		return
	var free_x := -upper_side * width * 0.22 if upper_floor else 0.0
	var free_z := depth * 0.18 if upper_floor else 0.0
	var at := Vector3(free_x, height, free_z)
	var rug := DesertProps.rug(Vector2(minf(width * 0.4, 2.4), minf(depth * 0.4, 1.8)), DesertProps.cloth_colors(_rng))
	rug.position = at + Vector3(_rng.randf_range(-0.3, 0.3), 0.01, _rng.randf_range(-0.3, 0.3))
	rug.rotation.y = _rng.randf_range(-0.3, 0.3)
	_root.add_child(rug)
	for i in _rng.randi_range(1, 3):
		var pot := PlayProps.pot()
		pot.scale = Vector3.ONE * _rng.randf_range(0.7, 1.0)
		var px := (width * 0.5 - 0.6) * (-1.0 if _rng.randf() < 0.5 else 1.0)
		if upper_floor and signf(px) == float(upper_side):
			px = -px
		pot.position = Vector3(px, height, _rng.randf_range(-depth * 0.3, depth * 0.35))
		_root.add_child(pot)
	if _rng.randf() < 0.5:
		var barrel := PlayProps.barrel()
		barrel.position = Vector3(-free_x * 0.5, height, depth * 0.5 - 0.7)
		_root.add_child(barrel)

# ------------------------------------------------------------------ helpers

## A box in the house colour scheme; `solid` also gives it a collider of the same size.
func _box(size: Vector3, color: Color, pos: Vector3, solid := false) -> MeshInstance3D:
	var mi := HouseParts.box(_root, size, color, pos)
	if solid:
		var box := BoxShape3D.new()
		box.size = size
		_shape(box, pos)
	return mi

func _shape(shape: Shape3D, pos: Vector3) -> void:
	var cs := CollisionShape3D.new()
	cs.shape = shape
	cs.position = pos
	_body.add_child(cs)
