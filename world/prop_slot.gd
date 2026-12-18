@tool
class_name PropSlot
extends Node3D
## One everyday prop on a house (a lantern, bunting, a stall, a cat...). HouseExtras
## creates these the first time and — in the editor — makes them real, saved nodes: select
## one in the scene tree and MOVE, ROTATE or DELETE it like anything else, or duplicate it
## (Ctrl+D) for another. The slot only stores where it is and what kind it is; the
## meshes underneath are rebuilt from `kind` every time the scene loads and are never saved,
## so moving a prop never bloats the scene.
##
## Change `kind` / `length` in the Inspector and it rebuilds itself on the spot.

enum Kind {   # explicit numbers: scenes store the number, so removed kinds leave a gap rather than renumbering the rest
	LANTERN = 1, BUNTING, LAUNDRY_LINE, WOOD_PILE, STALL, CRATES_AND_BARRELS,
	WIND_CHIMES, NOTICE_BOARD, CHICKENS, BIRD_PERCH = 11, BUCKET, BONE_PILE, ROPE_AND_PLANKS, BROKEN_POTS, DROPPED_LANTERN,
	WALL_TORCH, WALL_ROPES, WALL_MOSS, WALL_LADDER, STALACTITES, HANGING_ROOTS, COBWEBS, HANGING_LANTERN,   # CaveProps
}

@export var kind := Kind.LANTERN:
	set(v):
		kind = v
		_rebuild()
@export_range(0.5, 20.0, 0.1) var length := 4.0:   ## bunting / laundry line: how long it is (m); for CaveProps, how far a rope or chain drops or how big roots and stalactites grow
	set(v):
		length = v
		_rebuild()
@export_tool_button("Rebuild") var rebuild_button := _rebuild

const VISUAL := "Visual"
const MARKER := "EditorMarker"
const PERCH_GROUP := &"bird_perch"
const HAMMER_SFX := ["res://sounds/SFX/others/hammer_tink.ogg"]
const CHOP_SFX := ["res://sounds/SFX/others/wood_chop.ogg"]

func _ready() -> void:
	_rebuild()

func _rebuild() -> void:
	if not is_inside_tree():
		return
	var old := get_node_or_null(VISUAL)
	if old != null:
		remove_child(old)
		old.queue_free()
	_update_editor_marker()
	if kind == Kind.BIRD_PERCH:
		add_to_group(PERCH_GROUP)
	else:
		remove_from_group(PERCH_GROUP)
	var visual := _make()
	if visual == null:
		return
	visual.name = VISUAL   # no owner: rebuilt on load, never saved
	add_child(visual)
	if not kind in UNMERGED:
		MeshMerge.merge(visual)   # dozens of little parts -> a few draw calls

## Kinds whose parts change on their own (notes shown/hidden by story flags, moving
## animals), so they keep their separate meshes. Everything else is merged (see MeshMerge).
const UNMERGED := [Kind.NOTICE_BOARD, Kind.CHICKENS, Kind.BIRD_PERCH]

## In the editor only: a small bright dot, drawn through walls and in the dark, so
## every slot can be found and picked even in a dim cave. Never saved, never in the game.
func _update_editor_marker() -> void:
	var old := get_node_or_null(MARKER)
	if old != null:
		remove_child(old)
		old.queue_free()
	if not Engine.is_editor_hint():
		return
	var marker := Node3D.new()
	marker.name = MARKER
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1.0, 0.65, 0.1)
	mat.no_depth_test = true
	mat.render_priority = 100
	var dot := SphereMesh.new()
	dot.radial_segments = 16   # the default is far too dense for a prop
	dot.rings = 8
	dot.radius = 0.08
	dot.height = 0.16
	var dot_mi := MeshInstance3D.new()
	dot_mi.mesh = dot
	dot_mi.material_override = mat
	dot_mi.position = Vector3(0, 0.1, 0)
	dot_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	marker.add_child(dot_mi)
	add_child(marker)   # no owner: never saved

func _make() -> Node3D:
	match kind:
		Kind.LANTERN:
			return HouseProps.lantern()
		Kind.BUNTING:
			return HouseProps.bunting(length, maxi(int(length / 0.45), 4))
		Kind.LAUNDRY_LINE:
			return HouseProps.laundry_line(length, maxi(int(length / 0.85), 2))
		Kind.WOOD_PILE:
			var pile := HouseProps.wood_pile()
			_add_one_shots(pile, CHOP_SFX, 14.0, 40.0, 7.0, 18.5, Vector3(1.9, 0.8, 0.5))   # someone splitting logs by day
			return pile
		Kind.STALL:
			var stall := HouseProps.stall()
			_add_one_shots(stall, HAMMER_SFX, 10.0, 28.0, 8.0, 17.0, Vector3(0, 1.2, -0.4))   # the shopkeeper mending crates
			return stall
		Kind.CRATES_AND_BARRELS:
			return HouseProps.crates_and_barrels()
		Kind.WIND_CHIMES:
			return HouseProps.wind_chimes()
		Kind.NOTICE_BOARD:
			return HouseProps.notice_board(NOTICES)
		Kind.BUCKET:
			return HouseProps.bucket()
		Kind.BONE_PILE:
			return HouseProps.bone_pile()
		Kind.ROPE_AND_PLANKS:
			return HouseProps.rope_and_planks()
		Kind.BROKEN_POTS:
			return HouseProps.broken_pots()
		Kind.DROPPED_LANTERN:
			return HouseProps.dropped_lantern()
		Kind.WALL_TORCH:
			return CaveProps.wall_torch()
		Kind.WALL_ROPES:
			return CaveProps.wall_ropes(length)
		Kind.WALL_MOSS:
			return CaveProps.wall_moss()
		Kind.WALL_LADDER:
			return CaveProps.wall_ladder()
		Kind.STALACTITES:
			return CaveProps.stalactites(length)
		Kind.HANGING_ROOTS:
			return CaveProps.hanging_roots(length)
		Kind.COBWEBS:
			return CaveProps.cobwebs()
		Kind.HANGING_LANTERN:
			return CaveProps.hanging_lantern(length)
		Kind.CHICKENS:
			return Chickens.new()
		Kind.BIRD_PERCH:
			if Engine.is_editor_hint():   # a little bird so the perch can be seen and picked in the editor
				return CritterParts.bird(Color(0.55, 0.4, 0.28), Color(0.85, 0.7, 0.55))["root"]
	return null

## Notes pinned on a notice board, by story flag (see HouseProps.notice_board). Notes that
## are never up at the same time can share a `slot`.
const NOTICES := [
	{"slot": 0, "text": "LOST CAT\nBiscuit, ginger\nAsk at Vael's", "hide_when": "cat_found"},
	{"slot": 0, "text": "BISCUIT IS\nHOME!\nThank you!", "show_when": ["cat_found"]},
	{"slot": 1, "text": "BALL LOST\nDOWN THE WELL\n- Yule", "hide_when": "yule_got_ball"},
	{"slot": 2, "text": "PACK STUCK\nON A LEDGE\n- Henry", "hide_when": "henry_got_pack"},
	{"slot": 3, "text": "DESERT TOWN:\nNO RAIN FOR\nA MONTH", "hide_when": "quest_done_water_for_the_desert"},
	{"slot": 3, "text": "THE DESERT\nHAS WATER\nAGAIN!", "show_when": ["quest_done_water_for_the_desert"]},
	{"slot": 4, "text": "THE WELL IS\nOFF LIMITS\n- Mayor Arse", "hide_when": "water_quest_accepted"},
	{"slot": 5, "text": "THE BELL RINGS?\nSEE THE MAYOR\n(on the hill)", "hide_when": "water_quest_accepted"},
]

## Occasional sounds from a prop (never in the editor, where nothing plays).
func _add_one_shots(parent: Node3D, paths: Array, min_gap: float, max_gap: float, from_hour: float, to_hour: float, pos: Vector3) -> void:
	if Engine.is_editor_hint():
		return
	var shots := SpatialOneShots.new()
	shots.name = "OneShots"
	shots.position = pos
	var list: Array[AudioStream] = []
	for path in paths:
		var stream := load(path) as AudioStream
		if stream != null:
			list.append(stream)
	shots.streams = list
	shots.min_gap = min_gap
	shots.max_gap = max_gap
	shots.active_from = from_hour
	shots.active_to = to_hour
	parent.add_child(shots)
