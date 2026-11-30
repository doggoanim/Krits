class_name EnemyLibrary
extends RefCounted
## Code-defined enemy templates. Move to .tres resources when content grows.

const GREEN_SLIME_MODEL := preload("res://assets/enemies/green_slime.glb")
const SLIME_SFX_DIR := "res://sounds/SFX/enemies/"
const SLIME_FOOTSTEPS: Array[AudioStream] = [
	preload(SLIME_SFX_DIR + "slime_footsteps_1.wav"), preload(SLIME_SFX_DIR + "slime_footsteps_2.wav"),
	preload(SLIME_SFX_DIR + "slime_footsteps_3.wav"), preload(SLIME_SFX_DIR + "slime_footsteps_4.wav"),
	preload(SLIME_SFX_DIR + "slime_footsteps_5.wav")]
const SLIME_SHOOT: Array[AudioStream] = [
	preload(SLIME_SFX_DIR + "slime_shoot_1.wav"), preload(SLIME_SFX_DIR + "slime_shoot_2.wav"),
	preload(SLIME_SFX_DIR + "slime_shoot_3.wav"), preload(SLIME_SFX_DIR + "slime_shoot_4.wav")]
const SLIME_LEAP: AudioStream = preload(SLIME_SFX_DIR + "slime_leap.wav")
const SLIME_LAND: AudioStream = preload(SLIME_SFX_DIR + "slime_land.wav")

## Every enemy template, for anything that lists them (the Bestiary).
static func all() -> Array[EnemyData]:
	return [green_slime(), spinner(), piercer()]

static func by_id(id: StringName) -> EnemyData:
	for d in all():
		if d.id == id:
			return d
	return null

static func green_slime() -> EnemyData:
	var d := EnemyData.new()
	d.id = &"green_slime"
	d.display_name = "Green Slime"
	d.max_hp = 10.0
	d.gold = 20
	d.color = Color(0x5A / 255.0, 0x8B / 255.0, 0x2F / 255.0)   # also the puddle/slime-ball tint
	d.gore_color = Color(0.4, 0.85, 0.15)   # green slime goo instead of blood
	d.model = GREEN_SLIME_MODEL
	d.model_height = 1.1
	# Clip names baked into green_slime.glb: Idle, Moving, Death, leap_ready, leap, shoot.
	d.anim_idle = &"Idle"
	d.anim_move = &"Moving"
	d.anim_death = &"Death"

	d.leap_min_cooldown = 3.0
	d.leap_max_cooldown = 5.5
	d.leap_ready_time = 1.0
	d.leap_travel_time = 0.6
	d.leap_height = 3.0
	d.leap_damage = 40.0
	d.leap_radius = 2.0
	d.anim_leap_ready = &"leap_ready"
	d.anim_leap = &"leap"

	d.shoot_min_cooldown = 2.5
	d.shoot_max_cooldown = 4.5
	d.shoot_count_min = 1
	d.shoot_count_max = 6   # shots are spaced just past the player's i-frames (~0.8 s)
	d.shoot_ball_radius = 0.448   # 1.6x the default size
	d.shoot_ready_time = 0.6
	d.shoot_interval = 0.12
	d.shoot_speed = 21.6
	d.shoot_damage = 15.0
	d.anim_shoot = &"shoot"
	d.sfx_footsteps = SLIME_FOOTSTEPS
	d.sfx_shoot = SLIME_SHOOT
	d.sfx_leap = SLIME_LEAP
	d.sfx_land = SLIME_LAND

	d.leaves_puddle_trail = true
	d.puddle_interval = 0.5
	d.puddle_radius = 1.3
	d.puddle_lifetime = 5.0
	d.puddle_damage = 8.0
	d.puddle_tick_interval = 0.9
	d.puddle_landing_radius_mult = 1.6
	d.chase_speed = 6.0
	d.drops = Drops.for_enemy(d.id)   # data/drops.cfg
	return d

static func spinner() -> EnemyData:
	var d := EnemyData.new()
	d.id = &"spinner"
	d.display_name = "Spinner"
	d.max_hp = 90.0
	d.gold = 35
	d.move_speed = 2.0
	d.chase_speed = 3.5
	d.color = Color(0.7, 0.3, 0.9)
	var s := SpiralPattern.new()
	s.interval = 0.25
	s.arms = 3
	s.bullet_speed = 6.0
	d.patterns.assign([s])
	d.drops = Drops.for_enemy(d.id)   # data/drops.cfg
	return d

static func piercer() -> EnemyData:
	var d := EnemyData.new()
	d.id = &"piercer"
	d.display_name = "Piercer"
	d.max_hp = 80.0
	d.gold = 45
	d.move_speed = 5.0
	d.chase_speed = 7.2   # nearly the player's walking pace: hard to shake
	d.color = Color(1.0, 0.2, 0.7)
	var p := AimedPattern.new()
	p.interval = 2.2
	p.count = 5
	p.spread = 12.0
	p.damage = 12.0
	p.bullet_speed = 10.0
	p.pierces_shield = true   # ignores the shield bar
	d.patterns.assign([p])
	d.drops = Drops.for_enemy(d.id)   # data/drops.cfg
	return d
