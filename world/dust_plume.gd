@tool
class_name DustPlume
extends Node3D
## The Desert Town's landmark: a column of dust towering over it, seen from far off — from
## the Outskirts' valley over the southern range, and from Chesburg over its western cliffs —
## so there's always something on the horizon to walk toward. One placed in each of those
## levels, where the town really stands (see the levels' notes on placement); the node's
## origin is the bottom of the column.
##
## Drawn as one MultiMesh of puffs (world/dust_plume.gdshader), animated entirely on the
## GPU. It darkens at night with the time of day, and once `settle_flag` is set (the spring
## runs again) the dust gives way to a slow pale mist.

const SHADER := preload("res://world/dust_plume.gdshader")

@export var puffs := 150:
	set(v):
		puffs = maxi(v, 1)
		_rebuild()
@export var height := 600.0:
	set(v):
		height = v
		_apply()
@export var base_radius := 10.0:
	set(v):
		base_radius = v
		_apply()
@export var top_radius := 110.0:
	set(v):
		top_radius = v
		_apply()
@export var base_size := 24.0:
	set(v):
		base_size = v
		_apply()
@export var top_size := 150.0:
	set(v):
		top_size = v
		_apply()
@export var lean := Vector2(40.0, 0.0):   ## how far the top drifts with the wind (x, z)
	set(v):
		lean = v
		_apply()
@export var opacity := 0.75:
	set(v):
		opacity = v
		_apply()
@export var base_color := Color(0.6, 0.43, 0.28):
	set(v):
		base_color = v
		_apply()
@export var top_color := Color(0.84, 0.72, 0.55):
	set(v):
		top_color = v
		_apply()
@export var night_brightness := 0.22   ## how much of its colour is left at midnight

@export_group("Settled")
## Story flag that ends the drought; the dust becomes mist. Empty = never.
@export var settle_flag: StringName = &"delivered_water_spirits"
@export var mist_base_color := Color(0.78, 0.86, 0.9)
@export var mist_top_color := Color(0.95, 0.97, 1.0)
@export var mist_opacity := 0.3
@export var mist_speed_scale := 0.5   ## mist climbs and turns this much slower

const RISE_SPEED := 0.006
const SPIN := 0.12

var _mmi: MultiMeshInstance3D
var _mat: ShaderMaterial
var _settled := false
var _brightness := -1.0

func _init() -> void:
	set_meta(&"always_draw", true)   # DrawDistance: a landmark is for seeing from afar
	add_to_group(&"no_vista")         # each level has its own, where the town really stands

func _ready() -> void:
	_rebuild()
	if Engine.is_editor_hint():
		return
	Events.story_flag_changed.connect(_on_flag_changed)
	_settled = settle_flag != &"" and Game.flag(settle_flag)
	_apply()

func _process(_delta: float) -> void:
	if Engine.is_editor_hint() or _mat == null:
		return
	var b := lerpf(night_brightness, 1.0, WorldClock.day_amount())
	if absf(b - _brightness) > 0.01:
		_brightness = b
		_mat.set_shader_parameter(&"brightness", b)

func _on_flag_changed(flag: StringName, _value: Variant) -> void:
	if flag == settle_flag:
		_settled = Game.flag(settle_flag)
		_apply()

func _rebuild() -> void:
	if not is_inside_tree():
		return
	if _mmi != null:
		_mmi.queue_free()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = puffs
	var rng := RandomNumberGenerator.new()
	rng.seed = 9137   # the same column every time
	for i in puffs:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		mm.set_instance_custom_data(i, Color(float(i) / puffs + rng.randf() * 0.02, rng.randf(), rng.randf(), rng.randf()))
	_mmi = MultiMeshInstance3D.new()
	_mmi.name = "Puffs"
	_mmi.multimesh = mm
	_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mat = ShaderMaterial.new()
	_mat.shader = SHADER
	_mmi.material_override = _mat
	add_child(_mmi)   # no owner: rebuilt on load, never saved
	_apply()

## Pushes the exported look into the shader (and sizes the cull box to the whole column).
func _apply() -> void:
	if _mat == null:
		return
	var reach := maxf(top_radius, base_radius) + top_size + lean.length()
	_mmi.custom_aabb = AABB(Vector3(-reach, -base_size, -reach), Vector3(reach * 2.0, height + top_size + base_size, reach * 2.0))
	_mat.set_shader_parameter(&"height", height)
	_mat.set_shader_parameter(&"base_radius", base_radius)
	_mat.set_shader_parameter(&"top_radius", top_radius)
	_mat.set_shader_parameter(&"base_size", base_size)
	_mat.set_shader_parameter(&"top_size", top_size)
	_mat.set_shader_parameter(&"lean", lean)
	_mat.set_shader_parameter(&"base_color", mist_base_color if _settled else base_color)
	_mat.set_shader_parameter(&"top_color", mist_top_color if _settled else top_color)
	_mat.set_shader_parameter(&"opacity", mist_opacity if _settled else opacity)
	var speed := mist_speed_scale if _settled else 1.0
	_mat.set_shader_parameter(&"rise_speed", RISE_SPEED * speed)
	_mat.set_shader_parameter(&"spin", SPIN * speed)
