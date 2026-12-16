class_name VistaBounds
extends Node3D
## The ground a level builds itself, as a polygon on the x/z plane (this level's world space).
## A Vista of another level baked into this one leaves out anything that would stand on it, so
## the view of the other place starts where this level's own geometry stops. A level can have
## several of these (their polygons are taken together).

@export var polygon := PackedVector2Array()

## Every bounds polygon under `root`, in root's space.
static func polygons_in(root: Node) -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	for n in root.find_children("*", "Node3D", true, false):
		if n is VistaBounds:
			var b := n as VistaBounds
			var xf := VistaLink.in_level(b, root)
			var poly := PackedVector2Array()
			for p in b.polygon:
				var w := xf * Vector3(p.x, 0.0, p.y)
				poly.append(Vector2(w.x, w.z))
			out.append(poly)
	return out
