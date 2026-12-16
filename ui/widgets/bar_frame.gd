class_name BarFrame
extends Control
## A solid-backed hand-inked frame sat behind a meter's Track (see Hud/hud.tscn:
## one backs the HP bar, another the Stamina bar). Without this, an empty or
## drained bar was just TexturedSlantedBar's dim, semi-transparent copy of the
## fill art (see its `tint`) — a translucent smear with no real edge once the
## live fill shrinks away. This draws an actual housing behind it instead: an
## opaque backing panel plus a wobbly ink border, in the same parallelogram
## shape as SlantedBar/TexturedSlantedBar (skew = 0 gives a plain rectangle,
## same as the Stamina bar's), so the empty bar reads as a bounded frame/socket
## rather than haze no matter how drained it is. The Track in front of this is
## kept, but tinted much fainter now that the frame (not the ghost) carries
## the empty state — see its tint in hud.tscn.

@export var skew := 0.0
@export var fill_color := Color(0.16, 0.11, 0.09, 0.88)   ## opaque-ish dark backing, like an empty socket
@export var line_width := 4.0
@export var line_color := Ink.INK
@export var wobble_amp := 1.6
@export var wobble_seed := 1   ## fixed, not re-rolled per frame — a steady outline, not a boiling one

func _draw() -> void:
	var w := size.x
	var h := size.y
	var points := PackedVector2Array([
		Vector2(skew, 0.0),
		Vector2(skew + w, 0.0),
		Vector2(w, h),
		Vector2(0.0, h),
	])
	draw_colored_polygon(points, fill_color)
	draw_polyline(Ink.wobble(Ink.closed(points), wobble_seed, wobble_amp, 5), line_color, line_width, true)
