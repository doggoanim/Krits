class_name VistaLink
extends Node3D
## Where this level meets another one that's loaded on its own (Chesburg, the Outskirts, the
## Desert Town): the same spot in both worlds. Each level of a pair has a VistaLink with the
## same `link` name, placed at the seam (usually its gate) with its +Z pointing OUT of its own
## level, toward the other. The two links are one point seen from either side, so the other
## level's world sits behind it as transform:  this.global * turn_around * other.global⁻¹.
##
## tools/vista/bake_vistas.gd uses the pair to bake a Vista of each level into the other.

@export var link: StringName
@export_file("*.tscn") var other_level := ""   ## the level on the far side (for reading only)

const TURN_AROUND := Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)

## The transform that carries points of `from`'s level into `to`'s level, given each link's
## transform in its own level's space (see VistaLink.in_level()).
static func carry(from_xf: Transform3D, to_xf: Transform3D) -> Transform3D:
	return to_xf * TURN_AROUND * from_xf.affine_inverse()

## `node`'s transform in the space of `root` (works on scenes that aren't in the tree).
static func in_level(node: Node3D, root: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = node
	while cur != null and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf

## The link named `link` under `root`, or null.
static func find(root: Node, link_name: StringName) -> VistaLink:
	for n in root.find_children("*", "Node3D", true, false):
		if n is VistaLink and (n as VistaLink).link == link_name:
			return n as VistaLink
	return null
