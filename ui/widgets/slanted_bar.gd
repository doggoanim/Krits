class_name SlantedBar
extends Control
## A parallelogram-shaped meter: the top edge is horizontally offset from the
## bottom edge by `skew` pixels, so `skew = 0.0` draws a plain rectangle and
## `skew > 0.0` gives a slanted look. Two draw modes:
##   - solid fill (outline_only = false): a colored polygon sized to `value`.
##     With value/max_value left at their 1.0 defaults it just draws the full
##     rect every frame — used in hud.tscn as the solid wood-colored Backing
##     behind the HP/Stamina bars (see TexturedSlantedBar's Track, which sits
##     on top of this and used to be the only thing behind the live fill —
##     a translucent "ghost" of the art rather than a real backing).
##   - outline only (outline_only = true): just the border, for anything that
##     wants a drawn frame rather than a filled shape (unused right now).

@export var skew := 0.0
@export var fill_color := Color.WHITE
@export var outline_only := false
@export var outline_width := 3.0

var max_value := 1.0:
	set(v):
		max_value = maxf(v, 0.0)
		queue_redraw()

var value := 1.0:
	set(v):
		value = clampf(v, 0.0, max_value)
		queue_redraw()

func _draw() -> void:
	if max_value <= 0.0 or value <= 0.0:
		return
	var frac := value / max_value
	var w := size.x * frac
	var h := size.y
	# Top edge spans [skew, skew + w], bottom edge spans [0, w]: both edges
	# keep the same width (and so the same skew angle) as the bar drains,
	# it's just a narrower copy of the full shape rather than a crop of it.
	var points := PackedVector2Array([
		Vector2(skew, 0.0),
		Vector2(skew + w, 0.0),
		Vector2(w, h),
		Vector2(0.0, h),
	])
	if outline_only:
		draw_polyline(
			PackedVector2Array([points[0], points[1], points[2], points[3], points[0]]),
			fill_color, outline_width, true)
	else:
		draw_colored_polygon(points, fill_color)
