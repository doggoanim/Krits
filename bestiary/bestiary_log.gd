class_name BestiaryLog
extends RefCounted
## What the player has met: per creature, whether they've seen it and how many they've defeated.
## Lives on Game.bestiary, is saved with the game and shown in the Bestiary (ui/bestiary.gd).
## Fish have their own record, FishLog; the Bestiary shows both.

var _records: Dictionary = {}   ## creature id (String) -> {"kills": int}

## Notes that the player has laid eyes on a creature. Returns true the first time.
func see(id: StringName) -> bool:
	var key := String(id)
	if _records.has(key):
		return false
	_records[key] = {"kills": 0}
	return true

## Notes a defeat (which also counts as having seen it).
func record_kill(id: StringName) -> void:
	see(id)
	var r: Dictionary = _records[String(id)]
	r["kills"] = int(r["kills"]) + 1

func has_seen(id: StringName) -> bool:
	return _records.has(String(id))

func kills_of(id: StringName) -> int:
	return int((_records.get(String(id), {}) as Dictionary).get("kills", 0))

func species_seen() -> int:
	return _records.size()

func total_kills() -> int:
	var n := 0
	for r in _records.values():
		n += int(r["kills"])
	return n

func to_dict() -> Dictionary:
	return _records.duplicate(true)

func from_dict(d: Dictionary) -> void:
	_records.clear()
	for key in d:
		var r: Variant = d[key]
		if r is Dictionary:
			_records[String(key)] = {"kills": int(r.get("kills", 0))}
