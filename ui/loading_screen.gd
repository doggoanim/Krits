class_name LoadingScreen
extends CanvasLayer
## Cartoon-style iris wipe: a circular hole in an otherwise fully black
## overlay that closes down to a point — hiding whatever's behind it — then
## reopens, the classic old-cartoon "iris out, iris in" scene transition.
## See iris_mask.gdshader for the actual mask; this script just animates its
## `radius` uniform and times the swap around it. The level swap happens the
## instant the hole is fully shut, where nothing behind it is visible at all.
##
## One instance, registered as the `Iris` autoload (so it survives scene
## changes and is the single loading screen for everything):
##   - level swaps (doors): `await LoadingScreen.instance.run(swap_callable)`
##     closes the iris, calls `swap_callable` once fully shut, then reopens it.
##   - scene changes (menu -> game, game -> menu):
##     `LoadingScreen.instance.go_to_scene(path)` — don't await it from a node
##     that the scene change will free.
##   - loading: `await LoadingScreen.instance.load_scene(path)` loads a scene on a
##     thread (start_loading(path) starts it early), and while the screen is shut
##     and something is loading, a spinner turns in the bottom-right corner, so a
##     long load reads as loading rather than a frozen black screen.

## Radius (in the shader's own aspect-corrected units — see
## iris_mask.gdshader) big enough that the circle's edge sits off past every
## screen corner regardless of aspect ratio, i.e. "fully open, nothing
## masked" — bigger than 1.0, since a widescreen window's corners sit
## further from center than its edges once the shader corrects for aspect.
const MAX_RADIUS := 1.3
const IRIS_TIME := 0.3   ## one direction of the wipe (closing or opening)
## Minimum time spent fully closed before/after the swap itself runs, so a
## near-instant swap never reads as a single-frame flicker — there's always
## at least a beat of "yep, that's a transition" on either side of it.
const HOLD_TIME := 0.08
const COVER_LAYER := 40        ## above everything, DialogueBox (20) included
const HELD_LAYER := 10         ## while hold()ing: still hides the world and HUD, but under the DialogueBox

static var instance: LoadingScreen

## The spinner's picture (turned about its middle). Without one, a plain ring is drawn.
@export var spinner_texture: Texture2D
@export var spinner_size := 64.0             ## px across
@export var spinner_margin := 40.0           ## px in from the bottom-right corner
@export var spinner_turns_per_second := 0.8
## The spinner turns in held steps (like the rest of the game's animation) rather than smoothly.
@export var spinner_steps := 12

@onready var _iris: ColorRect = %Iris
var _mat: ShaderMaterial
var _partial_radius := -1.0   ## >= 0 while close_to() has left the iris part-way shut
var _held := false          ## the screen is being kept black by hold() until release()
var _in_scene_change := false
var _spinner: _Spinner
var _spin := 0.0
var _loading := 0             ## loads in progress (load_scene), shown by the spinner

func _ready() -> void:
	instance = self
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = COVER_LAYER   # above DialogueBox (20), below nothing — this covers everything
	visible = false
	_mat = _iris.material as ShaderMaterial
	_mat.set_shader_parameter(&"radius", MAX_RADIUS)
	_update_aspect()
	get_viewport().size_changed.connect(_update_aspect)
	_spinner = _Spinner.new()
	_spinner.texture = spinner_texture
	_spinner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_spinner.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_spinner.size = Vector2.ONE * spinner_size
	_spinner.position = Vector2(-spinner_margin - spinner_size, -spinner_margin - spinner_size)
	_spinner.pivot_offset = Vector2.ONE * spinner_size * 0.5
	_spinner.visible = false
	_iris.add_child(_spinner)

func _process(delta: float) -> void:
	# shown only while the screen is fully shut and something is loading
	_spinner.visible = visible and _loading > 0 and float(_mat.get_shader_parameter(&"radius")) <= 0.001
	if not _spinner.visible:
		return
	_spin = fposmod(_spin + delta * spinner_turns_per_second, 1.0)
	_spinner.rotation = floorf(_spin * spinner_steps) / spinner_steps * TAU

## Starts loading `path` on a thread now (e.g. as the iris starts to close), for a
## load_scene() of the same path to pick up later.
func start_loading(path: String) -> void:
	if ResourceLoader.has_cached(path):
		return
	if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		ResourceLoader.load_threaded_request(path, "PackedScene", true)

## Loads the scene at `path` on a thread, waiting a frame at a time (so the screen,
## and the spinner, keep drawing) until it's in. Null if it can't be loaded.
func load_scene(path: String) -> PackedScene:
	if ResourceLoader.has_cached(path):
		return load(path) as PackedScene
	start_loading(path)
	_loading += 1
	while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		await get_tree().process_frame
	var scene := ResourceLoader.load_threaded_get(path) as PackedScene
	_loading -= 1
	if scene == null:
		push_error("LoadingScreen: could not load %s" % path)
	return scene

## Keeps the hole circular (not stretched into an ellipse) regardless of the
## window's own aspect ratio — see iris_mask.gdshader's own comment.
func _update_aspect() -> void:
	var size := get_viewport().get_visible_rect().size
	if size.y > 0.0:
		_mat.set_shader_parameter(&"aspect", Vector2(size.x / size.y, 1.0))

## Closes the iris down to a point, calls `swap` (awaited — it may itself
## await, e.g. a tween or another coroutine) while fully shut, then reopens
## it. `swap` doing its work while this is fully closed is the entire point:
## whatever it does (freeing/instancing level nodes, teleporting the player)
## is never actually seen happening.
func run(swap: Callable) -> void:
	visible = true
	# If close_to() already shut the iris part-way (the death wipe), carry on from there.
	var from := _partial_radius if _partial_radius >= 0.0 else MAX_RADIUS
	_partial_radius = -1.0
	await _animate_radius(from, 0.0)
	await get_tree().create_timer(HOLD_TIME).timeout
	_loading += 1   # building the new level can take a moment too: keep the spinner up through it
	await get_tree().process_frame   # (and draw it once before a long, blocking build)
	await swap.call()
	_loading -= 1
	await get_tree().create_timer(HOLD_TIME).timeout
	_mat.set_shader_parameter(&"center", Vector2(0.5, 0.5))   # fully shut: recentre before reopening
	await _animate_radius(0.0, MAX_RADIUS)
	visible = false

## Closes the iris only part-way, onto `center_uv` (screen UV), and stops with a
## gap of `radius` still open — the Mario-style death wipe. The next run()
## carries on from this radius to fully shut.
func close_to(radius: float, center_uv: Vector2, time := IRIS_TIME) -> void:
	_mat.set_shader_parameter(&"center", center_uv)
	visible = true
	_partial_radius = radius
	await _animate_radius(MAX_RADIUS, radius, time)

## Keeps the screen black until release(), even across a go_to_scene() reveal —
## for an opening scene that wants to start in the dark (call it from the new
## scene's _ready, which runs before go_to_scene would open the iris). Covers
## the screen at once if it was not already.
func hold() -> void:
	_held = true
	layer = HELD_LAYER   # so a line spoken in the dark (the opening) shows over the black
	visible = true
	_mat.set_shader_parameter(&"radius", 0.0)

## Lets the held black screen open (the iris wipe in). If a go_to_scene() is
## waiting on the hold it carries on with its own reveal; otherwise this opens it.
func release() -> void:
	_held = false
	layer = COVER_LAYER
	if _in_scene_change:
		return
	await _animate_radius(0.0, MAX_RADIUS)
	visible = false

## Iris out, change the whole scene while nothing is visible, then iris in once
## the new scene has had a couple of frames to build itself. `on_fail` (optional)
## runs if the scene can't be loaded; the iris reopens either way.
func go_to_scene(path: String, on_fail := Callable()) -> void:
	_in_scene_change = true
	visible = true
	start_loading(path)
	await _animate_radius(MAX_RADIUS, 0.0)
	await get_tree().create_timer(HOLD_TIME).timeout
	var scene := await load_scene(path)
	var err := get_tree().change_scene_to_packed(scene) if scene != null else ERR_CANT_OPEN
	if err != OK:
		push_error("LoadingScreen: could not load %s (error %d)" % [path, err])
		_in_scene_change = false
		await _animate_radius(0.0, MAX_RADIUS)
		visible = false
		if on_fail.is_valid():
			on_fail.call()
		return
	# The new scene is swapped in at the end of this frame and builds itself in
	# its _ready — give it that long before revealing it.
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().create_timer(HOLD_TIME).timeout
	while _held:   # the new scene asked to start in the dark (hold())
		await get_tree().process_frame
	_in_scene_change = false
	await _animate_radius(0.0, MAX_RADIUS)
	visible = false

func _animate_radius(from: float, to: float, time := IRIS_TIME) -> void:
	_mat.set_shader_parameter(&"radius", from)
	var tween := create_tween()
	tween.tween_method(func(r: float) -> void: _mat.set_shader_parameter(&"radius", r), from, to, time) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tween.finished


## The spinner: the given picture, or a plain broken ring if there's none.
class _Spinner extends Control:
	var texture: Texture2D

	func _draw() -> void:
		var r := size.x * 0.5
		if texture != null:
			draw_texture_rect(texture, Rect2(Vector2.ZERO, size), false)
			return
		draw_arc(Vector2(r, r), r * 0.8, 0.0, TAU * 0.78, 32, Color(1, 1, 1, 0.9), r * 0.22, true)
