# market stall, new prompt

**Requester:** orchestrator

Write one GDScript function (Godot 4.6, typed) that builds a detailed medieval market stall out of simple pieces. It will stand in a sunny, realistic town street and be seen from two metres away, so the shapes must be believable: nothing floating, nothing cutting through something else, natural small irregularities.

ANSWER FORMAT
One code block with the complete function, at most 70 lines, tabs for indentation, then the line END_OF_ANSWER. Do not use any tools and do not run anything: everything you need is here. Work out the main heights once, then write the code.

func _dress_stall(at: Transform3D, stripe: Color) -> void:
The first line is `_m.xf = at`, the last line is `_m.xf = Transform3D()`.

SPACE (metres): x is the length, -1.3 to 1.3. y is up, the ground is 0. z is the depth, -0.65 at the back to +0.65 at the front, where the customers stand.

PARTS
1. Four timber posts at x = -1.25 and 1.25, z = -0.6 and 0.6. The back posts are 2.5 high, the front ones 2.15. Beams join their tops.
2. A counter: five planks side by side running along x, the top sloping from y 0.95 at the back to 0.80 at the front, each plank a slightly different tone. Below its front edge a panel of nine upright boards, and a timber rail along the edge.
3. Eight shallow plank trays on the counter, 2 rows of 4, tilted with the slope, each with a floor and four low sides. Each holds a heap of 14 to 18 fruits in two layers, one kind for each tray: red apples, oranges, lemons, plums, tomatoes, pears, and two trays of 6 larger green cabbages. A fruit is a ball made of two tubes with six sides that meet at its middle, radius 0.035 to 0.06, cabbages 0.09.
4. A striped canopy: ten strips across x, alternately `stripe` and Color("fbf6ea"), from (y 2.55, z -0.75) down to (y 2.10, z 0.95), sagging 0.08 in the middle, five quads for each strip, with a hanging edge 0.16 deep at the front. It rests on the beams.
5. Two grain sacks on the ground beside the stall at x = 1.6: stacked tubes whose radius swells and narrows, colour Color("b79a6b"), with a tied neck.
6. A small hanging scale under the front beam: a metal rod, a short crossbar and two thin round pans on cords.

WHAT YOU CAN CALL (all of this exists already, use exactly these signatures)
_m.block(material: String, centre: Vector3, size: Vector3, colour: Color, bevel := 0.015, clean := 1.0, turn := Basis())
	a box. Use bevel 0.0 for anything thinner than 0.1.
_m.beam(material: String, from: Vector3, to: Vector3, wide: float, deep: float, colour: Color, face := Vector3.BACK, bevel := 0.015, clean := 1.0)
	a square bar between two points. `face` must not be parallel to the bar.
_m.tube(material: String, from: Vector3, to: Vector3, radius: float, colour: Color, side := Vector3.RIGHT, a0 := 0.0, a1 := TAU, sides := 8, clean := 1.0, inside := false, radius_at_end := -1.0)
	a round pipe with open ends. `from` and `to` must differ, and the pipe must not be parallel to `side`. With radius_at_end it becomes a cone; near 0 closes the end.
_m.quad(material: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3, seen_from: Vector3, colour: Color, clean: Array)
	corners in order round the edge, `clean` is four floats such as [1.0, 1.0, 1.0, 1.0].
_vary(colour: Color, amount: float) -> Color      small random change of tone
rng.randf() and rng.randf_range(a, b)
Materials: "timber", "plank", "metal", "cloth" (canopy), "leaf" (plain colour: use it for fruit and sacks). Colour constants: WOOD, IRON.

GDSCRIPT TRAPS
- Elements of an untyped Array have no type: write `var c: Color = cols[i]`, not `:=`.
- A statement after `for ...:` on the same line belongs to the loop.
- There is no `**` for vectors and no list comprehension.
