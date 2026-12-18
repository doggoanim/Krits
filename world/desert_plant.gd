@tool
class_name DesertPlant
extends Node3D
const Builds := preload("res://world/build_queue.gd")   ## loaded by path, not by class name: works before the editor has scanned it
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

## In the game (not the editor), plants of a kind share a few built shapes: the first plant of a
## shape builds it (at the kind's reference size), the rest copy it (meshes shared) and scale it
## to their own size. A level of hundreds of plants then builds a couple of dozen, not hundreds.
## Palms aren't shared: there are few of them, and each bows its own way (`lean`).
const VARIANTS := 8
const REF_SIZE := {Kind.SAGUARO: 4.0, Kind.BARREL_CACTUS: 0.47, Kind.PRICKLY_PEAR: 1.0, Kind.DRY_SCRUB: 0.47}
static var _shapes := {}   ## "kind:variant" -> a built, merged plant (not in the tree), to copy

var _root: Node3D
var _rebuild_queued := false

func _ready() -> void:
	Builds.defer_or_run(_rebuild)   # spread over frames while a level loads (see BuildQueue)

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
	if not Engine.is_editor_hint() and REF_SIZE.has(kind):
		_from_shared_shape()
		return
	_build(size, plant_seed)

## This plant as a copy of its kind's shared shape `plant_seed % VARIANTS`, built first if need be.
func _from_shared_shape() -> void:
	var key := "%d:%d" % [kind, plant_seed % VARIANTS]
	if not _shapes.has(key):
		_build(REF_SIZE[kind], plant_seed % VARIANTS)
		_shapes[key] = _root.duplicate()
		_root.queue_free()
	_root = (_shapes[key] as Node3D).duplicate()
	_root.scale = Vector3.ONE * (1.0 if kind == Kind.PRICKLY_PEAR else size / REF_SIZE[kind])
	add_child(_root)

func _build(at_size: float, shape_seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(shape_seed * 7919 + int(kind))
	match kind:
		Kind.PALM:
			_root = DesertProps.palm(at_size, lean, rng)
		Kind.SAGUARO:
			_root = DesertProps.saguaro(at_size, rng.randi_range(1, 3), rng)
		Kind.BARREL_CACTUS:
			_root = DesertProps.barrel_cactus(at_size, rng)
		Kind.PRICKLY_PEAR:
			_root = DesertProps.prickly_pear(rng)
		_:
			_root = DesertProps.dry_scrub(at_size, rng)
	_root.name = "Built"
	add_child(_root)   # no owner: rebuilt from the exports, never saved into the scene
	MeshMerge.merge(_root)
	if kind == Kind.PALM or kind == Kind.SAGUARO:
		_trunk_collider(at_size)

## A thin cylinder up the trunk / column so you bump into it (and can't walk through a palm).
func _trunk_collider(height: float) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 0.28 if kind == Kind.PALM else 0.34
	cyl.height = minf(height, 3.0) if kind == Kind.PALM else height
	shape.shape = cyl
	shape.position.y = cyl.height * 0.5
	body.add_child(shape)
	_root.add_child(body)
