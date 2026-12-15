@tool
class_name DesertPlant
extends Node3D
## One desert plant placed in a level: a palm, a saguaro, a barrel cactus, a prickly pear or a
## dry scrub ball (looks from DesertProps). `plant_seed` picks its shape, so copies of the same
## kind can look different, and it is rebuilt live in the editor when you change anything.
## Palms and saguaros get a trunk collider; the small ones are walk-through.

enum Kind { PALM, SAGUARO, BARREL_CACTUS, PRICKLY_PEAR, DRY_SCRUB }

@export var kind := Kind.PALM:
	set(v): kind = v; _queue_rebuild()
@export var plant_seed := 0:
	set(v): plant_seed = v; _queue_rebuild()
## Overall size: a palm's height (m), a saguaro's column height (m), a barrel cactus' or scrub
## ball's radius (m); prickly pears ignore it (scale the node instead).
@export var size := 6.0:
	set(v): size = v; _queue_rebuild()
## Palms only: how far the trunk bows toward +X (0 straight, 1 strong).
@export_range(0.0, 1.0) var lean := 0.35:
	set(v): lean = v; _queue_rebuild()

var _root: Node3D
var _rebuild_queued := false

func _ready() -> void:
	_rebuild()

func _queue_rebuild() -> void:
	if _rebuild_queued or not is_inside_tree():
		return
	_rebuild_queued = true
	_rebuild.call_deferred()

func _rebuild() -> void:
	_rebuild_queued = false
	if not is_inside_tree():
		return
	if _root != null:
		_root.queue_free()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(plant_seed * 7919 + int(kind))
	match kind:
		Kind.PALM:
			_root = DesertProps.palm(size, lean, rng)
		Kind.SAGUARO:
			_root = DesertProps.saguaro(size, rng.randi_range(1, 3), rng)
		Kind.BARREL_CACTUS:
			_root = DesertProps.barrel_cactus(size, rng)
		Kind.PRICKLY_PEAR:
			_root = DesertProps.prickly_pear(rng)
		_:
			_root = DesertProps.dry_scrub(size, rng)
	_root.name = "Built"
	add_child(_root)   # no owner: rebuilt from the exports, never saved into the scene
	MeshMerge.merge(_root)
	if kind == Kind.PALM or kind == Kind.SAGUARO:
		_trunk_collider()

## A thin cylinder up the trunk / column so you bump into it (and can't walk through a palm).
func _trunk_collider() -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 0.28 if kind == Kind.PALM else 0.34
	cyl.height = minf(size, 3.0) if kind == Kind.PALM else size
	shape.shape = cyl
	shape.position.y = cyl.height * 0.5
	body.add_child(shape)
	_root.add_child(body)
