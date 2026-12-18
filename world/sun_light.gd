class_name SunLight
extends DirectionalLight3D
## The game's one sun — and moon, as TimeOfDay swings it round at night. Built by
## Main (see main.gd _build_environment).
##
## Whether it casts shadows has two separate inputs, so neither overwrites the other:
##   shadows_allowed — the level's EnvironmentConfig and the Graphics setting (Main),
##                     or RenderDebug's toggle
##   horizon_fade    — 1 while the light is well up, 0 down at the horizon (TimeOfDay)
## A light skimming the horizon is the most expensive one to shadow: its cascades
## stretch back over everything between it and the camera, so tall terrain floods
## them. It is weak and warm by then anyway, so its shadows fade out and are switched
## off once gone, which skips the shadow pass entirely.

var shadows_allowed := true:
	set(value):
		shadows_allowed = value
		_refresh_shadows()

var horizon_fade := 1.0:
	set(value):
		value = clampf(value, 0.0, 1.0)
		if value == horizon_fade:
			return
		horizon_fade = value
		_refresh_shadows()

func _refresh_shadows() -> void:
	shadow_opacity = horizon_fade
	shadow_enabled = shadows_allowed and horizon_fade > 0.0
