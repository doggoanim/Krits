class_name Bestiary
extends MenuBase
## The bestiary (hotkey "menu_bestiary", default B), in two tabs:
##
##   Creatures  every enemy in data/bestiary.cfg. Unmet ones show as ???; meeting one reveals its
##              name, home and a line about it, and beating one reveals its health, drops and a tip.
##   Fish       every fish in FishCatalog, with how many you've caught and your biggest and
##              smallest. Uncaught fish show as ???, with a hint of which water they live in.
##
## Switch tabs with the arrow keys (or A / D) or by clicking. Data comes from Game.bestiary and
## Game.fish_log; what each thing is from BestiaryCatalog and FishCatalog.

enum Tab { CREATURES, FISH }

const TITLE_SIZE := 80
const SUB_SIZE := 30
const ROW_SIZE := 26
const NAME_SIZE := 38
const OUTLINE := 12
const KEY_PLATE := preload("res://ui/widgets/key_hint_plate.tscn")
const FISH_COLUMNS := ["Fish", "Caught", "Biggest", "Smallest", "Found in"]
const FISH_COLUMN_WIDTHS := [260.0, 110.0, 150.0, 150.0, 420.0]
const UNKNOWN := "???"
const COLOR_DONE := Color(1, 1, 1)
const COLOR_HIDDEN := Color(1, 1, 1, 0.45)
const COLOR_LABEL := Color(1.0, 0.9, 0.55)
const LIST_WIDTH := 1300.0
const SCROLL_STEP := 90

static var instance: Bestiary

var is_in_combat := func() -> bool: return false

var _tab := Tab.CREATURES
var _scroll: ScrollContainer

func _ready() -> void:
	super._ready()
	instance = self
	toggle_action = &"menu_bestiary"
	content.alignment = BoxContainer.ALIGNMENT_CENTER
	content.add_theme_constant_override("separation", 12)

func _exit_tree() -> void:
	if instance == self:
		instance = null

func can_open() -> bool:
	if Game.in_combat or is_in_combat.call():
		return false
	return true

func _unhandled_input(event: InputEvent) -> void:
	super(event)
	if not visible:
		return
	if event.is_action_pressed(&"ui_left"):
		_set_tab(Tab.CREATURES)
	elif event.is_action_pressed(&"ui_right"):
		_set_tab(Tab.FISH)
	elif _scroll != null and event.is_action_pressed(&"ui_down"):
		_scroll.scroll_vertical += SCROLL_STEP
	elif _scroll != null and event.is_action_pressed(&"ui_up"):
		_scroll.scroll_vertical -= SCROLL_STEP

func _set_tab(tab: Tab) -> void:
	if tab == _tab:
		return
	_tab = tab
	refresh()

func refresh() -> void:
	for c in content.get_children():
		content.remove_child(c)
		c.queue_free()
	var creatures := BestiaryCatalog.entries()
	content.add_child(_heading("Bestiary", TITLE_SIZE))
	content.add_child(_heading("Creatures %d of %d   ·   Fish %d of %d" % [
			Game.bestiary.species_seen(), creatures.size(), Game.fish_log.species_caught(), FishCatalog.FISH.size()], SUB_SIZE, 8))
	content.add_child(_tabs())
	_scroll = _scroll_box()
	content.add_child(_scroll)
	var body := _creature_list() if _tab == Tab.CREATURES else _fish_table()
	var pad := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		pad.add_theme_constant_override("margin_" + side, 16)
	pad.add_child(body)
	_scroll.add_child(pad)
	_add_close_hint()

func _scroll_box() -> ScrollContainer:
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	scroll.custom_minimum_size = Vector2(LIST_WIDTH, minf(get_viewport_rect().size.y - 440.0, 540.0))
	return scroll

## The two tab buttons, with ◀ ▶ arrow hints between them.
func _tabs() -> Control:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 16)
	for t: Tab in [Tab.CREATURES, Tab.FISH]:
		var b := Button.new()
		b.text = "Creatures" if t == Tab.CREATURES else "Fish"
		b.toggle_mode = true
		b.button_pressed = t == _tab
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(280, 64)
		b.add_theme_font_size_override("font_size", 34)
		b.pressed.connect(_set_tab.bind(t))
		row.add_child(b)
	return row

# ------------------------------------------------------------------ creatures

func _creature_list() -> Control:
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 18)
	list.custom_minimum_size.x = LIST_WIDTH - 60.0
	for e in BestiaryCatalog.entries():
		list.add_child(_creature_card(e))
	return list

func _creature_card(e: BestiaryCatalog.Entry) -> Control:
	var seen := Game.bestiary.has_seen(e.id)
	var kills := Game.bestiary.kills_of(e.id)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 28)
	row.add_child(_portrait(e.color, seen))
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 6)
	col.custom_minimum_size.x = LIST_WIDTH - 220.0
	row.add_child(col)
	col.add_child(_text(e.display_name if seen else UNKNOWN, NAME_SIZE, COLOR_DONE if seen else COLOR_HIDDEN, 8))
	if not seen:
		col.add_child(_text("Not yet met.", ROW_SIZE, COLOR_HIDDEN))
		return row
	col.add_child(_text(e.blurb, ROW_SIZE, COLOR_DONE, 6, true))
	col.add_child(_detail("Lives in", e.habitat))
	col.add_child(_detail("Defeated", str(kills)))
	if kills > 0:
		var enemy := EnemyLibrary.by_id(e.id)
		if enemy != null:
			col.add_child(_detail("Health", str(int(enemy.max_hp))))
		var drops := BestiaryCatalog.drops_text(e.id)
		col.add_child(_detail("Drops", drops if not drops.is_empty() else "Nothing"))
		if not e.tip.is_empty():
			col.add_child(_detail("Tip", e.tip, true))
	else:
		col.add_child(_text("Defeat one to learn its health, drops and weak points.", ROW_SIZE - 4, COLOR_HIDDEN))
	return row

## A coloured disc standing in for the creature (a ? until you've met it).
func _portrait(color: Color, seen: bool) -> Control:
	var p := _Portrait.new()
	p.color = color if seen else Color(0.2, 0.2, 0.25)
	p.seen = seen
	p.custom_minimum_size = Vector2(140, 140)
	p.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	return p

class _Portrait extends Control:
	var color := Color.WHITE
	var seen := false

	func _draw() -> void:
		var c := size * 0.5
		var r := minf(size.x, size.y) * 0.46
		draw_circle(c, r + 5.0, Ink.INK)
		draw_circle(c, r, color)
		draw_circle(c + Vector2(-r * 0.3, -r * 0.35), r * 0.28, Color(1, 1, 1, 0.35))
		if not seen:
			var font := ThemeDB.fallback_font
			draw_string(font, c + Vector2(-18, 22), "?", HORIZONTAL_ALIGNMENT_CENTER, 36, 64, Color(1, 1, 1, 0.55))

## "Lives in  Chesburg…": gold label, white value.
func _detail(label: String, value: String, wrap := false) -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	var l := _text(label, ROW_SIZE, COLOR_LABEL)
	l.custom_minimum_size.x = 150.0
	l.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	row.add_child(l)
	var v := _text(value, ROW_SIZE, COLOR_DONE, 6, wrap)
	if wrap:
		v.custom_minimum_size.x = LIST_WIDTH - 420.0
	row.add_child(v)
	return row

# ------------------------------------------------------------------ fish

func _fish_table() -> Control:
	var grid := GridContainer.new()
	grid.columns = FISH_COLUMNS.size()
	grid.add_theme_constant_override("h_separation", 24)
	grid.add_theme_constant_override("v_separation", 8)
	for i in FISH_COLUMNS.size():
		grid.add_child(_cell(FISH_COLUMNS[i], FISH_COLUMN_WIDTHS[i], COLOR_LABEL, true))
	for f in FishCatalog.FISH:
		_add_fish_row(grid, f)
	return grid

func _add_fish_row(grid: GridContainer, f: Dictionary) -> void:
	var id: StringName = f["id"]
	var caught := Game.fish_log.has_caught(id)
	var item := ItemLibrary.by_id(id)
	var name_text := (item.display_name if item != null else String(id)) if caught else UNKNOWN
	var color := COLOR_DONE if caught else COLOR_HIDDEN
	grid.add_child(_cell(name_text, FISH_COLUMN_WIDTHS[0], color))
	grid.add_child(_cell(str(Game.fish_log.count_of(id)) if caught else UNKNOWN, FISH_COLUMN_WIDTHS[1], color))
	grid.add_child(_cell(FishCatalog.length_text(id, Game.fish_log.biggest(id)) if caught else UNKNOWN, FISH_COLUMN_WIDTHS[2], color))
	grid.add_child(_cell(FishCatalog.length_text(id, Game.fish_log.smallest(id)) if caught else UNKNOWN, FISH_COLUMN_WIDTHS[3], color))
	grid.add_child(_cell(_where(f, caught), FISH_COLUMN_WIDTHS[4], color))

## "Lake, River · Night"; before the first catch only the water is hinted.
func _where(f: Dictionary, caught: bool) -> String:
	var areas: Array = f.get("areas", [])
	var times: Array = f.get("times", [])
	var water := "Anywhere" if areas.is_empty() else ", ".join(areas.map(func(a: Variant) -> String: return String(a).capitalize()))
	if not caught or times.is_empty():
		return water
	return "%s  ·  %s" % [water, ", ".join(times.map(func(t: Variant) -> String: return String(t).capitalize()))]

# ------------------------------------------------------------------ bits

func _cell(text: String, width: float, color: Color, header := false) -> Label:
	var l := _text(text, ROW_SIZE, color, 8 if header else 6)
	l.custom_minimum_size.x = width
	return l

func _text(text: String, size: int, color: Color, outline := 6, wrap := false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Ink.INK)
	l.add_theme_constant_override("outline_size", outline)
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = LIST_WIDTH - 220.0
	return l

## White text with a thick black outline, the menus' sticker-style heading.
func _heading(text: String, size: int, outline := OUTLINE) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", Color.WHITE)
	l.add_theme_color_override("font_outline_color", Ink.INK)
	l.add_theme_constant_override("outline_size", outline)
	return l

func _add_close_hint() -> void:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	content.add_child(row)
	var plate := KEY_PLATE.instantiate() as KeyHintPlate
	row.add_child(plate)
	plate.set_key("Esc")
	row.add_child(_heading("Close", 32, 8))
