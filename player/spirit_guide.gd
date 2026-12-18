class_name SpiritGuide
extends Node3D
## Once the water spirits are in the bag, and until Mayor Cox has them, they ride along
## beside the player and lead the way to the Desert Town — no marker, just the spirits.
## They float out ahead in the direction to go along the level's SpiritTrail, glow brighter
## while you're heading that way, and when you stand about or wander off the other way they
## dart ahead and back with a chime, as if to say "this way". With no trail in the level
## (indoors, the well) they just hover at your shoulder.
## Created by Player, next to the HipLantern.

const ITEM_ID := &"water_spirits"
const DONE_FLAG := &"delivered_water_spirits"
const CHIMES: Array[String] = ["res://sounds/SFX/others/chime_1.ogg", "res://sounds/SFX/others/chime_3.ogg"]

@export var spirit_scale := 0.75
@export var hover_height := 2.3          ## above the player's feet: over the head, so the camera behind you sees them
@export var side_offset := 0.8           ## off to the right of the way, so your head doesn't hide them
@export var lead_near := 1.3             ## how far ahead they float while you're on your way
@export var lead_far := 2.6              ## ...and while you aren't
@export var lookahead := 22.0            ## how far along the trail, past the nearest point to you, they aim (at most)
@export var off_trail := 30.0            ## farther than this from the trail they lead you back to it first
@export var arrive_radius := 4.0         ## this close to the trail's end, they stop leading
@export var follow_speed := 5.0
@export var tug_after := 2.5             ## seconds idle or heading wrong before they dart ahead
@export var tug_every := 4.5
@export var tug_distance := 6.0
@export var tug_time := 1.1
@export var glow_color := Color(0.5, 0.85, 1.0)
@export var glow_low := 0.4
@export var glow_high := 1.5
@export var hum_volume_db := -14.0       ## the spirits' own hum, kept low: it's with you all the way

var _player: Player
var _spirits: WaterSpirit
var _light: OmniLight3D
var _chime: AudioStreamPlayer3D
var _chime_streams: Array[AudioStream] = []
var _appear := 0.0
var _t := 0.0
var _wrong_t := 0.0
var _tug_t := -1.0
var _glow := 0.0

func _ready() -> void:
	top_level = true
	_player = get_parent() as Player
	_spirits = WaterSpirit.new()
	_spirits.scale = Vector3.ONE * spirit_scale
	add_child(_spirits)
	var hum := _spirits.get_node_or_null(^"Hum") as AudioStreamPlayer3D
	if hum != null:
		hum.volume_db = hum_volume_db
	_light = OmniLight3D.new()
	_light.light_color = glow_color
	_light.omni_range = 3.5
	_light.shadow_enabled = false
	_light.light_specular = 0.0
	_light.light_volumetric_fog_energy = 0.0   # no glowing block of fog round them
	add_child(_light)
	_chime = AudioStreamPlayer3D.new()
	_chime.bus = &"SFX"
	_chime.volume_db = -6.0
	_chime.unit_size = 6.0
	add_child(_chime)
	for path in CHIMES:
		var s := load(path) as AudioStream
		if s != null:
			_chime_streams.append(s)
	visible = false
	_set_hum(false)

func _physics_process(delta: float) -> void:
	if _player == null:
		return
	var was_hidden := _appear <= 0.0
	_appear = move_toward(_appear, 1.0 if _should_show() else 0.0, delta / 0.6)
	if _appear <= 0.0:
		if visible:
			visible = false
			_set_hum(false)
		_wrong_t = 0.0
		_tug_t = -1.0
		return
	if not visible:
		visible = true
		_set_hum(true)
	_t += delta
	var base := _player.global_position + Vector3.UP * hover_height
	var dir := guide_direction()
	var target: Vector3
	var on_way := false
	if dir == Vector3.ZERO:   # nowhere to lead: at your shoulder, circling slowly
		target = base + Vector3(cos(_t * 0.7), 0.0, sin(_t * 0.7)) * 0.9
		_wrong_t = 0.0
	else:
		var hv := Vector3(_player.velocity.x, 0.0, _player.velocity.z)
		on_way = hv.length() > 1.5 and hv.normalized().dot(dir) > 0.6
		_wrong_t = 0.0 if on_way else _wrong_t + delta
		var side := dir.cross(Vector3.UP)   # to the right of the way
		target = base + dir * (lead_near if on_way else lead_far) + side * side_offset
		if _tug_t < 0.0 and _wrong_t > tug_after:
			_tug_t = 0.0
			_wrong_t = tug_after - tug_every   # the next one comes tug_every seconds later
			_play_chime()
		if _tug_t >= 0.0:
			_tug_t += delta
			var k := sin(PI * clampf(_tug_t / tug_time, 0.0, 1.0))
			target += dir * tug_distance * k + Vector3.UP * 0.6 * k
			if _tug_t >= tug_time:
				_tug_t = -1.0
	target.y += sin(_t * 2.2) * 0.12
	if was_hidden:
		global_position = target
	else:
		global_position = global_position.lerp(target, 1.0 - exp(-follow_speed * delta))
	_glow = move_toward(_glow, 1.0 if on_way or _tug_t >= 0.0 else 0.0, delta * 2.0)
	_light.light_energy = lerpf(glow_low, glow_high, _glow) * _appear
	_spirits.scale = Vector3.ONE * spirit_scale * _appear

## Whether the spirits are out with the player right now.
func _should_show() -> bool:
	if Game.flag(DONE_FLAG) or Game.inventory.count_of(ITEM_ID) <= 0:
		return false
	return not (_player.dead or Game.in_combat or Game.input_locked)

## Flat direction the spirits lead in, or ZERO when there's nowhere to lead (no trail here,
## or already at its end).
func guide_direction() -> Vector3:
	var trail := SpiritTrail.active(get_tree())
	if trail == null:
		return Vector3.ZERO
	var pts := trail.world_points()
	var p := _player.global_position
	var last := pts[pts.size() - 1]
	if _flat(last - p).length() < arrive_radius:
		return Vector3.ZERO
	# the nearest point on the trail, and how far along it that is
	var best_d := INF
	var best_s := 0.0
	var best_q := pts[0]
	var best_end := 0.0   # how far along the trail the nearest segment ends
	var s := 0.0
	for i in pts.size() - 1:
		var a := pts[i]
		var seg := _flat(pts[i + 1] - a)
		var ln := seg.length()
		var u := 0.0 if ln < 0.001 else clampf(_flat(p - a).dot(seg) / (ln * ln), 0.0, 1.0)
		var q := a + (pts[i + 1] - a) * u
		var d := _flat(q - p).length()
		if d < best_d:
			best_d = d
			best_s = s + u * ln
			best_q = q
			best_end = s + ln
		s += ln
	# aim `lookahead` on, but no farther than the next point when that's nearer (a platform
	# course's points are close together: lead to the next one, not across the gap after it)
	var ahead := clampf(best_end - best_s, 4.0, lookahead)
	var aim := best_q if best_d > off_trail else _point_at(pts, best_s + ahead)
	var to := _flat(aim - p)
	if to.length() < 0.5:
		to = _flat(last - p)
	return to.normalized()

## The point `s` metres along the trail (measured flat), clamped to its end.
static func _point_at(pts: PackedVector3Array, s: float) -> Vector3:
	for i in pts.size() - 1:
		var ln := _flat(pts[i + 1] - pts[i]).length()
		if s <= ln and ln > 0.001:
			return pts[i].lerp(pts[i + 1], s / ln)
		s -= ln
	return pts[pts.size() - 1]

static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)

func _play_chime() -> void:
	if _chime_streams.is_empty():
		return
	_chime.stream = _chime_streams[randi() % _chime_streams.size()]
	_chime.pitch_scale = randf_range(1.1, 1.3)
	_chime.play()

func _set_hum(on: bool) -> void:
	var hum := _spirits.get_node_or_null(^"Hum") as AudioStreamPlayer3D
	if hum != null:
		hum.stream_paused = not on
