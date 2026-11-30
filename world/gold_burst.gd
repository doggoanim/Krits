class_name GoldBurst
extends Node3D
## Gold that spills out of something (a smashed pot, crate or barrel): the coins burst out and
## scatter over the ground, then, all at once, fly to the player one after another (each aimed a
## little to the side, so they arrive as a stream, not a lump). Every coin that lands in the purse
## adds its share of the gold and chimes, a little higher than the one before.
##
##     GoldBurst.spawn(self, center, 12)   # 12 gold, spilled from `center`
##
## One node runs all of a burst's coins and frees itself once the last one is collected.
## Coins spin in held steps like everything else (see Choppy).

const PICKUP_SFX := preload("res://sounds/SFX/others/pickupCoin.wav")
const GOLD := Color(1.0, 0.8, 0.25)
const GOLD_EDGE := Color(0.85, 0.6, 0.15)

const MAX_COINS := 12          ## a big pile is split into at most this many coins
const GRAVITY := 22.0
const BOUNCE := 0.35           ## upward speed kept when a coin hits the ground
const SCATTER_TIME := 0.75     ## how long they lie about before heading for the player
const STAGGER := 0.045         ## seconds between coins setting off
const HOME_ACCEL := 30.0       ## how fast a flying coin picks up speed (m/s per second)
const HOME_MAX_SPEED := 22.0
const HOME_TURN := 9.0          ## how quickly a flying coin swings onto its new heading
const COLLECT_DISTANCE := 0.45
const PITCH_START := 0.95
const PITCH_STEP := 0.07       ## each coin chimes this much higher...
const PITCH_MAX := 1.9         ## ...up to here

var _coins: Array[Dictionary] = []   ## {node, vel, floor, value, delay, offset, homing, speed, done}
var _age := 0.0
var _collected := 0
var _last_step := -1

## Spills `amount` gold from `at` (world space). `host` is any node in the level.
## `floor_y` is where the coins come to rest when there's no ground to find under them (NAN: `at`).
static func spawn(host: Node, at: Vector3, amount: int, floor_y := NAN) -> GoldBurst:
	if amount <= 0 or host == null or not host.is_inside_tree():
		return null
	var burst := GoldBurst.new()
	burst.name = "GoldBurst"
	host.get_tree().current_scene.add_child(burst)
	burst._spill(at, amount, floor_y)
	return burst

## A reward with no object to spill from (a finished quest): the coins burst from just above
## the player and come straight back. Falls back to adding the gold outright when there's no
## player in the world.
static func give_to_player(amount: int) -> void:
	if amount <= 0:
		return
	var tree := Engine.get_main_loop() as SceneTree
	var player := tree.get_first_node_in_group(&"player") as Node3D if tree != null else null
	if player == null or not player.is_inside_tree():
		Game.stats.add_gold(amount)
		return
	spawn(player, player.global_position + Vector3.UP * 1.4, amount)

## Just the sound: `amount` gold changing hands where no coins are seen (selling in a shop).
## A short run of chimes, rising in pitch, more of them the more gold; plays through pause.
static func chime(host: Node, amount: int) -> void:
	if amount <= 0 or host == null or not host.is_inside_tree():
		return
	var count := clampi(ceili(amount / 3.0), 1, 8)
	var tween := host.create_tween()
	tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	for i in count:
		var pitch := minf(PITCH_START + PITCH_STEP * i, PITCH_MAX)
		tween.tween_callback(func() -> void: _play_flat(host, pitch))
		tween.tween_interval(STAGGER * 1.4)

static func _play_flat(host: Node, pitch: float) -> void:
	if not is_instance_valid(host) or not host.is_inside_tree():
		return
	var sfx := AudioStreamPlayer.new()
	sfx.stream = PICKUP_SFX
	sfx.bus = PropSfx.BUS
	sfx.volume_db = -6.0
	sfx.pitch_scale = pitch
	sfx.process_mode = Node.PROCESS_MODE_ALWAYS
	host.get_tree().root.add_child(sfx)
	sfx.finished.connect(sfx.queue_free)
	sfx.play()

func _spill(at: Vector3, amount: int, floor_y := NAN) -> void:
	var count := clampi(amount, 1, MAX_COINS)
	var space := get_world_3d().direct_space_state
	for i in count:
		var value := amount / count + (1 if i < amount % count else 0)   # shares add up to `amount`
		var dir := Vector3.FORWARD.rotated(Vector3.UP, TAU * (float(i) + randf() * 0.6) / count)
		var vel := dir * randf_range(1.8, 3.6) + Vector3.UP * randf_range(4.0, 6.5)
		var coin := _coin_mesh()
		add_child(coin)
		coin.global_position = at
		coin.rotation.y = randf() * TAU
		# where it should come to rest: the ground under where it will roughly land
		var land := at + Vector3(vel.x, 0.0, vel.z) * 0.5
		_coins.append({
			"node": coin, "vel": vel, "floor": _floor_at(space, land, at.y if is_nan(floor_y) else floor_y), "value": value,
			"delay": SCATTER_TIME + STAGGER * i, "homing": false, "done": false, "speed": 0.0,
			"offset": Vector3(randf_range(-0.6, 0.6), randf_range(0.3, 1.1), randf_range(-0.6, 0.6)),
		})

## Ground height under `p` (the world layer only), or `fallback` if there's nothing below.
func _floor_at(space: PhysicsDirectSpaceState3D, p: Vector3, fallback: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 2.0, p + Vector3.DOWN * 6.0, 1)
	var hit := space.intersect_ray(q)
	return (hit["position"] as Vector3).y + 0.06 if not hit.is_empty() else fallback

func _coin_mesh() -> Node3D:
	var root := Node3D.new()
	var face := HouseParts.cylinder(root, 0.11, 0.03, GOLD, Vector3.ZERO)
	face.rotation_degrees = Vector3(90, 0, 0)   # stands on its edge, so the spin shows
	var rim := HouseParts.cylinder(root, 0.065, 0.034, GOLD_EDGE, Vector3.ZERO)
	rim.rotation_degrees = Vector3(90, 0, 0)
	for mi: MeshInstance3D in [face, rim]:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return root

## Leaving the world with coins still out (a level change, quitting to the menu): they count.
func _exit_tree() -> void:
	for c in _coins:
		if not c["done"]:
			c["done"] = true
			Game.stats.add_gold(int(c["value"]))

func _physics_process(delta: float) -> void:
	_age += delta
	var player := get_tree().get_first_node_in_group(&"player") as Node3D
	for c in _coins:
		if c["done"]:
			continue
		var node: Node3D = c["node"]
		if not c["homing"] and _age >= float(c["delay"]) and player != null:
			c["homing"] = true
			c["vel"] = Vector3.UP * 4.0   # a little hop as it lifts off
		if c["homing"]:
			_home(c, node, player, delta)
		else:
			_fall(c, node, delta)
	if _collected >= _coins.size():
		queue_free()

func _fall(c: Dictionary, node: Node3D, delta: float) -> void:
	var vel: Vector3 = c["vel"]
	vel.y -= GRAVITY * delta
	var pos := node.global_position + vel * delta
	var floor_y: float = c["floor"]
	if pos.y <= floor_y and vel.y < 0.0:
		pos.y = floor_y
		vel.y = -vel.y * BOUNCE if -vel.y > 1.5 else 0.0
		vel.x *= 0.5
		vel.z *= 0.5
	c["vel"] = vel
	node.global_position = pos

func _home(c: Dictionary, node: Node3D, player: Node3D, delta: float) -> void:
	if player == null:
		return
	var target := player.global_position + Vector3.UP * 0.9
	# aimed beside the player at first, swinging in as it gets close: a stream of coins, not a lump
	var to := target - node.global_position
	var near := clampf(to.length() / 4.0, 0.0, 1.0)
	var aim := target + (c["offset"] as Vector3) * near - node.global_position
	# speeds up the whole way and turns hard toward its aim, so it never orbits the player
	var speed := minf(float(c["speed"]) + HOME_ACCEL * delta, HOME_MAX_SPEED)
	c["speed"] = speed
	var vel: Vector3 = (c["vel"] as Vector3).lerp(aim.normalized() * speed, 1.0 - exp(-HOME_TURN * delta))
	c["vel"] = vel
	node.global_position += vel * delta
	if to.length() <= COLLECT_DISTANCE or node.global_position.distance_to(target) <= COLLECT_DISTANCE:
		_collect(c, node, player)

func _collect(c: Dictionary, node: Node3D, player: Node3D) -> void:
	Game.stats.add_gold(int(c["value"]))
	var pitch := minf(PITCH_START + PITCH_STEP * _collected, PITCH_MAX)
	PropSfx.play_at(player, PICKUP_SFX, player.global_position + Vector3.UP, Vector2(pitch, pitch), -6.0)
	_collected += 1
	c["done"] = true
	node.queue_free()

func _process(_delta: float) -> void:
	var step := Choppy.index()
	if step == _last_step:
		return
	_last_step = step
	for c in _coins:
		if not c["done"]:
			(c["node"] as Node3D).rotation.y += 0.9 if c["homing"] else 0.45
