class_name Shadowless
extends Node3D
## Bolt-on for a grouping node: nothing under it casts a shadow. For scenery that
## always sits far outside the sun's shadow range (the Outskirts' far mountain ring),
## whose shadows only ever reach play when the sun or moon is low — exactly when
## they are most expensive to draw (see SunLight).
##
## Runs in _ready, before Main's TerrainBatch merges copies (which keeps each mesh's
## shadow setting).

func _ready() -> void:
	for n in find_children("*", "GeometryInstance3D", true, false):
		(n as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
