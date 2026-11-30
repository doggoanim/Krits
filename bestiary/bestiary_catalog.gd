class_name BestiaryCatalog
extends RefCounted
## The creatures the Bestiary lists and what it says about them, read from data/bestiary.cfg
## (one section per creature id, in the order they should appear). Stats (health) and drops come
## from the enemy itself (EnemyLibrary, data/drops.cfg) so they can't go out of date.
## Fish are listed separately, from FishCatalog.

const PATH := "res://data/bestiary.cfg"

class Entry extends RefCounted:
	var id: StringName
	var display_name := ""
	var habitat := ""
	var blurb := ""
	var tip := ""
	var color := Color(0.6, 0.6, 0.6)

static var _entries: Array[Entry] = []

static func entries() -> Array[Entry]:
	if _entries.is_empty():
		_load()
	return _entries

static func by_id(id: StringName) -> Entry:
	for e in entries():
		if e.id == id:
			return e
	return null

static func _load() -> void:
	var cfg := ConfigFile.new()
	var err := cfg.load(PATH)
	if err != OK:
		push_error("BestiaryCatalog: could not load %s (error %d)" % [PATH, err])
		return
	for section in cfg.get_sections():
		var e := Entry.new()
		e.id = StringName(section)
		e.display_name = str(cfg.get_value(section, "name", section.capitalize()))
		e.habitat = str(cfg.get_value(section, "habitat", ""))
		e.blurb = str(cfg.get_value(section, "blurb", ""))
		e.tip = str(cfg.get_value(section, "tip", ""))
		var enemy := EnemyLibrary.by_id(e.id)
		e.color = enemy.color if enemy != null else Color.html(str(cfg.get_value(section, "color", "#999999")))
		_entries.append(e)

## "Slime Goo, Health Potion, Gold" for everything this creature can drop (empty if nothing).
static func drops_text(id: StringName) -> String:
	var names := PackedStringArray()
	for d in Drops.for_enemy(id):
		if d.item_id == &"gold":
			names.append("Gold")
			continue
		var item := ItemLibrary.by_id(d.item_id)
		names.append(item.display_name if item != null else String(d.item_id))
	return ", ".join(names)
