@tool
class_name DesertProps
extends RefCounted
## Looks for the desert: palms, three kinds of cactus, dry scrub and striped rugs. Same
## conventions as HouseProps / PlayProps: built from HouseParts shapes with the project's toon
## material, every builder returns a Node3D standing on y = 0, and nothing here knows where it
## goes (DesertPlant and DesertHouse place them). All randomness comes from the `rng` passed
## in, so a prop looks the same every time its scene loads.

const TRUNK := Color(0.62, 0.45, 0.3)
const TRUNK_RING := Color(0.5, 0.35, 0.24)
const FROND := Color(0.36, 0.66, 0.24)
const FROND_LIGHT := Color(0.48, 0.76, 0.3)
const FROND_RIB := Color(0.3, 0.5, 0.2)
const COCONUT := Color(0.42, 0.28, 0.18)
const CACTUS := Color(0.32, 0.6, 0.34)
const CACTUS_RIB := Color(0.26, 0.5, 0.28)
const CACTUS_PAD := Color(0.42, 0.66, 0.32)
const BLOOM_PINK := Color(0.95, 0.45, 0.6)
const BLOOM_YELLOW := Color(1.0, 0.84, 0.3)
const FRUIT := Color(0.85, 0.25, 0.4)
const SCRUB := Color(0.6, 0.48, 0.3)
const SCRUB_DARK := Color(0.46, 0.36, 0.22)
## Rug / awning stripe pairs; pick one with rng.
const CLOTHS := [
	[Color(0.82, 0.25, 0.22), Color(0.96, 0.88, 0.7)],
	[Color(0.2, 0.45, 0.7), Color(0.95, 0.9, 0.78)],
	[Color(0.9, 0.62, 0.18), Color(0.6, 0.2, 0.2)],
	[Color(0.25, 0.6, 0.55), Color(0.96, 0.86, 0.62)],
	[Color(0.62, 0.3, 0.6), Color(0.98, 0.82, 0.45)],
]

# ------------------------------------------------------------------ palm

## A curving palm about `height` tall, leaning toward +X by `lean` (0 = straight up, 1 = a
## strong bow), with a crown of drooping fronds and a few coconuts.
static func palm(height: float, lean: float, rng: RandomNumberGenerator) -> Node3D:
	var root := Node3D.new()
	var segments := maxi(5, int(height / 0.55))
	var seg_len := height / segments
	var pos := Vector3.ZERO
	var dir := Vector3.UP
	for i in segments:
		var t := float(i) / segments
		# bend more and more toward +X the higher it goes
		dir = (Vector3.UP + Vector3.RIGHT * lean * t * 1.6).normalized()
		var radius := lerpf(0.26, 0.16, t)
		var center := pos + dir * seg_len * 0.5
		var seg := HouseParts.cylinder(root, radius, seg_len * 1.04, TRUNK if i % 2 == 0 else TRUNK.darkened(0.06), center)
		seg.transform.basis = _basis_up(dir)
		var ring := HouseParts.cylinder(root, radius + 0.03, 0.07, TRUNK_RING, pos + dir * seg_len * 0.95)
		ring.transform.basis = _basis_up(dir)
		pos += dir * seg_len
	var crown := pos
	var fronds := rng.randi_range(7, 9)
	for f in fronds:
		var yaw := TAU * float(f) / fronds + rng.randf_range(-0.2, 0.2)
		_frond(root, crown, yaw, rng.randf_range(1.9, 2.5), rng.randf_range(25.0, 45.0), rng)
	PlayProps._ball(root, 0.24, FROND_RIB, crown + Vector3(0, 0.05, 0), Vector3(1.0, 0.8, 1.0))   # the heart of the crown
	for c in rng.randi_range(2, 4):
		var a := TAU * float(c) / 4.0 + rng.randf()
		PlayProps._ball(root, 0.13, COCONUT, crown + Vector3(cos(a) * 0.22, -0.2, sin(a) * 0.22))
	return root

## One frond: a chain of leaf segments arching out from `from` along `yaw` and drooping, each
## with a pair of leaflets fanning off its sides.
static func _frond(parent: Node3D, from: Vector3, yaw: float, length: float, lift_deg: float, rng: RandomNumberGenerator) -> void:
	var steps := 6
	var step := length / steps
	var p := from
	var pitch := deg_to_rad(lift_deg)
	var flat := Vector3(cos(yaw), 0.0, sin(yaw))
	var side := flat.cross(Vector3.UP).normalized()
	var color := FROND if rng.randf() < 0.5 else FROND_LIGHT
	for k in steps:
		var dir := (flat * cos(pitch) + Vector3.UP * sin(pitch)).normalized()
		var width := lerpf(0.42, 0.12, float(k) / steps)
		var mid := p + dir * step * 0.5
		var rib := HouseParts.box(parent, Vector3(0.06, 0.05, step * 1.08), FROND_RIB, mid)
		rib.transform.basis = Basis.looking_at(dir, Vector3.UP)
		for s: float in [-1.0, 1.0]:   # leaflets angled back and down from the rib, like a feather
			var out := (dir * 0.35 + side * s - Vector3.UP * 0.25).normalized()
			var leaf := HouseParts.box(parent, Vector3(0.16, 0.03, width * 1.6), color, mid + out * width * 0.55)
			leaf.transform.basis = Basis.looking_at(out, Vector3.UP)
		p += dir * step
		pitch -= deg_to_rad(rng.randf_range(14.0, 20.0))

# ------------------------------------------------------------------ cacti

## The tall branching cactus: a column with up to `arms` arms, sometimes with a flower on top.
static func saguaro(height: float, arms: int, rng: RandomNumberGenerator) -> Node3D:
	var root := Node3D.new()
	var r := 0.3
	_ribbed_column(root, Vector3.ZERO, r, height)
	var used: Array[float] = []
	for a in arms:
		var side := -1.0 if a % 2 == 0 else 1.0
		var yaw := rng.randf_range(-0.5, 0.5) + (0.0 if side > 0.0 else PI)
		var at := rng.randf_range(height * 0.35, height * 0.6)
		for u in used:   # keep arms from sprouting on top of each other
			if absf(u - at) < 0.35:
				at = u + 0.4
		used.append(at)
		var out := Vector3(cos(yaw), 0, sin(yaw))
		var reach := rng.randf_range(0.45, 0.65)
		var elbow := Vector3(0, at, 0) + out * (r + reach * 0.5)
		var stub := HouseParts.cylinder(root, r * 0.62, reach + r, CACTUS, elbow)
		stub.transform.basis = _basis_up(out)
		var up := rng.randf_range(0.7, 1.3)
		_ribbed_column(root, Vector3(0, at, 0) + out * (r + reach), r * 0.62, up)
	if rng.randf() < 0.5:
		PlayProps._ball(root, 0.1, BLOOM_PINK if rng.randf() < 0.5 else BLOOM_YELLOW, Vector3(0, height + r * 0.6, 0), Vector3(1.0, 0.6, 1.0))
	return root

## A round, ribbed barrel cactus with a ring of flowers on top.
static func barrel_cactus(radius: float, rng: RandomNumberGenerator) -> Node3D:
	var root := Node3D.new()
	PlayProps._ball(root, radius, CACTUS, Vector3(0, radius * 0.8, 0), Vector3(1.0, 0.9, 1.0))
	for i in 8:
		var a := TAU * i / 8.0
		var rib := PlayProps._ball(root, radius * 0.25, CACTUS_RIB, Vector3(cos(a) * radius * 0.82, radius * 0.8, sin(a) * radius * 0.82), Vector3(0.5, 3.2, 0.5))
		rib.rotation.y = -a
	var bloom := BLOOM_YELLOW if rng.randf() < 0.6 else BLOOM_PINK
	for i in 5:
		var a := TAU * i / 5.0
		PlayProps._ball(root, radius * 0.16, bloom, Vector3(cos(a) * radius * 0.28, radius * 1.6, sin(a) * radius * 0.28))
	return root

## A clump of flat prickly-pear pads, a few with red fruit.
static func prickly_pear(rng: RandomNumberGenerator) -> Node3D:
	var root := Node3D.new()
	var pads: Array[Vector3] = [Vector3(0, 0.45, 0)]
	_pad(root, pads[0], rng.randf() * TAU, 1.0)
	for i in rng.randi_range(4, 7):
		var base: Vector3 = pads[rng.randi() % pads.size()]
		var a := rng.randf() * TAU
		var p := base + Vector3(cos(a) * 0.28, rng.randf_range(0.3, 0.45), sin(a) * 0.28)
		pads.append(p)
		_pad(root, p, a + PI * 0.5, rng.randf_range(0.7, 0.95))
		if rng.randf() < 0.4:
			PlayProps._ball(root, 0.06, FRUIT, p + Vector3(0, 0.3, 0), Vector3(1.0, 1.3, 1.0))
	return root

static func _pad(parent: Node3D, at: Vector3, yaw: float, scale: float) -> void:
	var pad := PlayProps._ball(parent, 0.32 * scale, CACTUS_PAD, at, Vector3(0.85, 1.15, 0.28))
	pad.rotation.y = yaw

static func _ribbed_column(parent: Node3D, base: Vector3, radius: float, height: float) -> void:
	HouseParts.cylinder(parent, radius, height, CACTUS, base + Vector3(0, height * 0.5, 0))
	PlayProps._ball(parent, radius, CACTUS, base + Vector3(0, height, 0))
	for i in 6:
		var a := TAU * i / 6.0
		HouseParts.box(parent, Vector3(0.05, height * 0.96, 0.05), CACTUS_RIB, base + Vector3(cos(a) * radius, height * 0.5, sin(a) * radius))

# ------------------------------------------------------------------ scrub, rugs

## A dry, twiggy ball of scrub (or a tumbleweed when `radius` is large).
static func dry_scrub(radius: float, rng: RandomNumberGenerator) -> Node3D:
	var root := Node3D.new()
	for i in 22:
		var dir := Vector3(rng.randf_range(-1, 1), rng.randf_range(0.1, 1.0), rng.randf_range(-1, 1)).normalized()
		var length := radius * rng.randf_range(0.9, 1.6)
		var twig := HouseParts.box(root, Vector3(0.04, 0.04, length), SCRUB if i % 3 else SCRUB_DARK, Vector3(0, radius * 0.5, 0) + dir * length * 0.35)
		twig.transform.basis = Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.95 else Vector3.RIGHT)
	return root

## A flat striped rug `size` (x, z) lying on y = 0, with a fringe at both ends.
static func rug(size: Vector2, colors: Array, stripes := 7) -> Node3D:
	var root := Node3D.new()
	var w := size.y / stripes
	for i in stripes:
		HouseParts.box(root, Vector3(size.x, 0.03, w), colors[i % 2], Vector3(0, 0.015, -size.y * 0.5 + w * (i + 0.5)))
	for z: float in [-1.0, 1.0]:
		HouseParts.box(root, Vector3(size.x, 0.02, 0.12), colors[1].darkened(0.1), Vector3(0, 0.01, z * (size.y * 0.5 + 0.06)))
	return root

## A pair of stripe colours for a rug or an awning.
static func cloth_colors(rng: RandomNumberGenerator) -> Array:
	return CLOTHS[rng.randi() % CLOTHS.size()]

# ------------------------------------------------------------------ helpers

## A basis whose +Y points along `dir` (cylinders stand on their Y axis).
static func _basis_up(dir: Vector3) -> Basis:
	var y := dir.normalized()
	var x := y.cross(Vector3.FORWARD if absf(y.z) < 0.9 else Vector3.RIGHT).normalized()
	var z := x.cross(y).normalized()
	return Basis(x, y, z)
