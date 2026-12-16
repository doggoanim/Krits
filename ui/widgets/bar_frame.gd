class_name BarFrame
extends Control
## A hand-inked outline, always fully drawn, sat behind a meter's Track (see
## Hud/hud.tscn: one of these backs the HP bar and another backs the Stamina
## bar). On its own the Track is just a dim, semi-transparent copy of the
## fill art (see TexturedSlantedBar.tint) — fine as a texture to peek through,
## but at low/zero value there's nothing left to give the empty bar an edge.
## This draws that edge: a wobbly ink border in the same parallelogram shape
## as SlantedBar/TexturedSlantedBar (skew = 0 gives a plain rectangle, same
## as the Stamina bar's), so it reads as an empty slot rather than a faint
## smudge no matter how drained the bar is.

@export var skew := 0.0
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
	draw_polyline(Ink.wobble(Ink.closed(points), wobble_seed, wobble_amp, 5), line_color, line_width, true)
