class_name VistaSlot
extends Node3D
## Shows another level from this one: loads the baked Vista scene (view-only meshes of that
## level, already placed in this level's space — see tools/vista/bake_vistas.gd) as a child
## when the level loads. A Vista that hasn't been baked yet is simply skipped, so a level never
## fails to load over one.
##
## It loads in _ready, i.e. as the level enters the tree, before Main gives the level its
## toon look and draw distances — so the vista gets the same treatment as the level's own props.

const GROUP := &"vista"
static var disabled := false   ## the baker turns slots off, so a level it bakes FROM doesn't show its own vistas

@export_file("*.scn", "*.tscn") var vista := ""

func _ready() -> void:
	add_to_group(GROUP)
	set_meta(&"always_draw", true)   # the vista's chunks are the skyline: DrawDistance leaves them be
	if disabled or vista.is_empty() or not ResourceLoader.exists(vista):
		return
	var scn := load(vista) as PackedScene
	if scn != null:
		add_child(scn.instantiate())
