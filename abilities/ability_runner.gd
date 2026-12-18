class_name AbilityRunner
extends RefCounted
## What each AbilityData.Effect does. activate() returns "" on success, or a
## short reason it couldn't be used (shown to the player; cooldown is only
## started on success — see Hotbar.use_slot).

static func activate(ability: AbilityData, player: Player, tree: SceneTree) -> String:
	if player == null or player.dead:
		return ""
	match ability.effect:
		AbilityData.Effect.HEAL:
			var stats := Game.stats
			if stats.hp >= stats.max_hp():
				return "Already at full health."
			stats.heal(ability.amount)
		AbilityData.Effect.GUARD:
			player.invuln = maxf(player.invuln, ability.duration)
			player.visual.flash(ability.duration)
		AbilityData.Effect.AIR_STEP:
			var state := player.machine.current_name
			if state != &"Ground" and state != &"Air" and state != &"Crouch":
				return "Can't do that right now."
			player.start_jump(player.config.jump_velocity)   # exactly a normal jump, from wherever you are
		AbilityData.Effect.SHOCKWAVE:
			var arena := tree.get_first_node_in_group(&"arena") as Arena
			if arena == null:
				return "Can't do that right now."
			_shockwave(ability, player, arena)
		AbilityData.Effect.ORB_STACK:
			var arena := tree.get_first_node_in_group(&"arena") as Arena
			if arena == null:
				return "Can't do that right now."
			var staff := Game.stats.equipped_weapon != null \
				and Game.stats.equipped_weapon.kind == WeaponData.Kind.STAFF
			var count := int(ability.staff_amount if staff and ability.staff_amount > 0.0 else ability.amount)
			if not arena.stack_orbs_on_nearest(player.global_position, count):
				return "No orbs to stack on."
		AbilityData.Effect.FISH:
			return FishingSession.start(player, tree)
		AbilityData.Effect.DASH:
			var state := player.machine.current_name
			if state != &"Ground" and state != &"Air" and state != &"Crouch":
				return "Can't do that right now."
			var dir := player.input_dir()
			if dir.length_squared() < 0.01:
				dir = player.facing
			dir = Vector3(dir.x, 0.0, dir.z).normalized()
			player.set_hvel(dir * ability.amount)
			player.face(dir)
			if player.camera_rig:
				player.camera_rig.shake(0.15)
		AbilityData.Effect.SLAM:
			if player.machine.current_name != &"Air":
				return "Only usable in the air."
			player.machine.transition_to(&"Pound")
			# The AoE lands on touchdown, not now — PoundState plays out the
			# ordinary windup/fall/land exactly as a manual crouch_pound would.
			player.pound_landed.connect(_slam_impact.bind(ability, player, tree), CONNECT_ONE_SHOT)
		AbilityData.Effect.LANTERN_PULSE:
			var arena := tree.get_first_node_in_group(&"arena") as Arena
			if arena == null:
				return "Can't do that right now."
			_lantern_pulse(ability, player, arena)
	return ""

## Fired once by player.pound_landed after a SLAM-triggered pound touches down.
static func _slam_impact(position: Vector3, ability: AbilityData, player: Player, tree: SceneTree) -> void:
	if not is_instance_valid(player):
		return
	var arena := tree.get_first_node_in_group(&"arena") as Arena
	if arena == null:   # landed outside a fight — the slam itself was the whole point
		return
	var dmg := Game.stats.damage() * ability.amount
	ShockwaveFx.spawn(arena, position, ability.radius, ability.color)
	for e in arena.enemies.duplicate():
		if not is_instance_valid(e):
			continue
		if e.global_position.distance_to(position) > ability.radius:
			continue
		HitBurst.spawn(arena, e.center_point(), dmg, 2.0)
		VFX.shatter(arena, e.center_point(), ability.color, 1.0)
		e.punch()
		e.knockback(position, 8.0)
		e.take_damage(dmg)
	if player.camera_rig:
		player.camera_rig.shake(0.8)
	HitStop.freeze(0.1)

## No damage, just a wide stagger — meant to open a fight up before a real hit.
static func _lantern_pulse(ability: AbilityData, player: Player, arena: Arena) -> void:
	ShockwaveFx.spawn(arena, player.global_position, ability.radius, ability.color)
	for e in arena.enemies.duplicate():
		if not is_instance_valid(e):
			continue
		if e.global_position.distance_to(player.global_position) > ability.radius:
			continue
		e.punch()
		e.knockback(player.global_position, 5.0)
	if player.camera_rig:
		player.camera_rig.shake(0.3)

static func _shockwave(ability: AbilityData, player: Player, arena: Arena) -> void:
	var dmg := Game.stats.damage() * ability.amount
	ShockwaveFx.spawn(arena, player.global_position, ability.radius, ability.color)
	for e in arena.enemies.duplicate():
		if not is_instance_valid(e):
			continue
		if e.global_position.distance_to(player.global_position) > ability.radius:
			continue
		HitBurst.spawn(arena, e.center_point(), dmg, 2.0)
		VFX.shatter(arena, e.center_point(), ability.color, 1.0)
		e.punch()
		e.knockback(player.global_position, 8.0)
		e.take_damage(dmg)
	if player.camera_rig:
		player.camera_rig.shake(0.6)
	HitStop.freeze(0.08)
