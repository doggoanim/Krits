class_name WellCall
extends Node3D
## The well calling the player down, once the mayor has sent them: the bell's way of
## pointing (see BellCall), in the water spirits' colour. While `show_flag` is set and
## `done_flag` is not, a blue ring ripples out from the well every `interval` seconds
## with the spirits' hum, and a light breathes in its mouth — gold rings lead to the
## mayor, blue ones to the well. Quiet once the player is standing at it.
##
## Place it in the middle of the well's opening.

const HUM: AudioStream = preload("res://sounds/SFX/others/water_spirits.wav")

@export var show_flag: StringName = &"water_quest_accepted"
@export var done_flag: StringName = &"entered_well"
@export var interval := 6.5
@export var quiet_radius := 7.0           ## no ripples while the player is this close: they've found it
@export var color := Color(0.45, 0.8, 1.0)
@export var ripple_radius := 60.0
@export var hum_volume_db := -8.0
@export var light_energy := 1.4
@export var light_range := 4.5
@export var breathe_speed := 1.6          ## radians per second of the light's slow pulse

var _timer: Timer
var _hum: AudioStreamPlayer3D
var _light: OmniLight3D
var _t := 0.0

func _ready() -> void:
	_hum = AudioStreamPlayer3D.new()
	_hum.stream = HUM
	_hum.bus = &"SFX"
	_hum.volume_db = hum_volume_db
	_hum.unit_size = 14.0
	_hum.max_distance = 70.0
	add_child(_hum)
	_light = OmniLight3D.new()
	_light.light_color = color
	_light.omni_range = light_range
	_light.shadow_enabled = false
	_light.light_volumetric_fog_energy = 0.0   # light in the well's mouth, not a glowing block of fog over it
	_light.position = Vector3.UP * 0.3
	add_child(_light)
	_timer = Timer.new()
	_timer.wait_time = interval
	_timer.timeout.connect(_call)
	add_child(_timer)
	Events.story_flag_changed.connect(_on_flag_changed)
	_refresh()

func is_calling() -> bool:
	return Game.flag(show_flag) and not Game.flag(done_flag)

func _process(delta: float) -> void:
	_t += delta
	_light.light_energy = light_energy * (0.55 + 0.45 * sin(_t * breathe_speed))

func _refresh() -> void:
	var on := is_calling()
	_light.visible = on
	set_process(on)
	if on and _timer.is_stopped():
		_timer.start()
	elif not on:
		_timer.stop()

func _on_flag_changed(flag: StringName, _value: Variant) -> void:
	if flag == show_flag or flag == done_flag:
		_refresh()

func _call() -> void:
	if not is_calling():
		_refresh()
		return
	if Game.input_locked or Game.in_combat:
		return
	if DialogueBox.instance != null and DialogueBox.instance.is_active():
		return
	var player := get_tree().get_first_node_in_group(&"player") as Node3D
	if player != null and player.global_position.distance_to(global_position) < quiet_radius:
		return
	_hum.play()
	var ripple := BellShockwave.new()
	ripple.color = color
	ripple.max_radius = ripple_radius
	get_tree().current_scene.add_child(ripple)
	ripple.global_position = global_position
