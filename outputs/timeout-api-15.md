# wet road and stone variation shader

**Requester:** orchestrator

## Prompt

/no_think
Reply length is hard-limited: thinking and answer together must stay under 8000 tokens. Do not analyse at length; start writing the code at once.

Answer in plain text only. Do NOT use any tools (no shell, no fetch, no screenshot): everything you need is below and you cannot run the project.
You write code for a Godot 4.6.2 game (typed GDScript, Forward+ renderer). It is a clean, bright medieval fantasy street that must look like a modern AAA open-world game: rich contrast, believable materials, dense detail. Original work only: no names, logos or art from other games.
Rules:
- Indent with TABS. Long lines are fine. Match the style of the code shown. Use typed GDScript; `:=` fails when the right side has no known type (Array elements, Dictionary values, Callable.call results), so write the type there, e.g. `var x: float = d.w`.
- A statement after an inline `for ...:` or `if ...:` on the same line belongs to its body. Lambdas capture locals by value.
- Use only Godot 4.6 properties and functions that you are sure exist. No new asset files, no addons, no autoloads.
- Keep the answer under 3500 tokens. Give ONLY the changed or new functions, each complete, never a whole file and never "...". Before each code block write one line: `FILE: path  REPLACE: name` or `FILE: path  ADD: name`.
- After the code give at most five short lines on what you changed, then finish with the line END_OF_ANSWER.

TASK: make the road and pavement look real. They are now one even, pale, dry, matt sheet of cobbles.
Wanted, in assets/slice/kit.gdshader, switched on by new uniforms that default to OFF so walls, timber and roofs look exactly as before:
1. `uniform float wet`: shallow puddles and damp patches after rain. A puddle mask from two scales of noise_tex in world xz, restricted to surfaces facing up, gathered in the low places: joints between stones (use arm.r and the scan's luminance as height) and where the vertex alpha says dirty (gutters, edges). Damp stone is darker and smoother; standing water is flat (normal flattened towards the plain surface), roughness about .04 to .08, albedo darkened to about .35 to .5 of dry. Soft edges with a damp rim. Puddles should cover roughly 8 to 12 percent of the road, damp patches 25 percent, and most stays dry: it is a sunny morning after rain.
2. `uniform float vary`: large slow change of tone and warmth from metre to metre, plus a small change of tone from stone to stone (cells of about .16 m from a hash of world position is acceptable), so tiling cannot be seen.
Then in levels/street_kit.gd change `_materials()` to set these for "cobble" and, more weakly, "slab" (slab is also used for wall stones and sills, which are mostly vertical, so the facing-up test matters), and darken the road through the colours used in `_street()` : it is too close to white. For `_street()` give ONLY the replacement for its first line that holds `var stone := Color("b9b0a2")`; do not repeat the function. Write that as `FILE: levels/street_kit.gd  LINE: stone`.
Shader notes: Godot spatial shader; NORMAL in fragment() is in view space, world normal = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz; NORMAL_MAP is .5,.5,1 when flat and NORMAL_MAP_DEPTH scales it; no texture reads of the screen. Keep the shader cheap: at most three extra texture reads, all inside a branch on the new uniforms.
Screen-space reflections are already on, so a low roughness is enough to mirror the houses.

CURRENT SHADER (assets/slice/kit.gdshader)
shader_type spatial;
// One scan, painted. The scan gives grain, relief and shine; the vertex colour gives the town's own paint, and in its alpha how clean the spot is.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D arm_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white; // r shade in the cracks, g roughness, b metal
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform vec3 mean : source_color = vec3(1.0);   // average colour of the scan, divided out so the paint keeps its own
uniform float contrast = 1.0;                  // how strongly the scan shows through the paint
uniform float relief = 1.0;
uniform float rough_add = 0.0;
uniform bool has_scan = true;
uniform float sway = 0.0;                      // cloth and leaves move a little in the wind
varying vec3 at;
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (sway > 0.0) { VERTEX += vec3(sin(TIME * 1.3 + at.z * 1.7 + at.y), 0.0, cos(TIME * 1.1 + at.x * 1.9)) * sway; }
}
void fragment() {
	vec3 paint = pow(COLOR.rgb, vec3(2.2)); vec3 rel = vec3(1.0); vec3 arm = vec3(1.0, .85, 0.0);
	if (has_scan) {
		vec3 t = texture(albedo_tex, UV).rgb; rel = clamp(mix(vec3(1.0), t / max(mean, vec3(.02)), contrast), 0.0, 2.2);
		arm = texture(arm_tex, UV).rgb; NORMAL_MAP = texture(normal_tex, UV).rgb; NORMAL_MAP_DEPTH = relief;
	}
	// broad, slow changes, so no wall repeats; then dirt that gathers in patches where the vertex colour says it may
	float slow = texture(noise_tex, vec2(at.x + at.z * .73, at.y * .8 + at.z * .31) * .11).r; float fine = texture(noise_tex, vec2(at.x - at.z, at.y + at.x * .2) * .9).r;
	float dirt = clamp((1.0 - COLOR.a) * (.45 + 1.1 * slow) + (1.0 - COLOR.a) * (fine - .5) * .6, 0.0, 1.0);
	vec3 c = paint * rel * mix(.90, 1.08, slow); c = mix(c, c * vec3(.50, .45, .37), dirt);
	ALBEDO = min(c, vec3(.92)); AO = mix(1.0, arm.r, .9); AO_LIGHT_AFFECT = .25; ROUGHNESS = clamp(arm.g + rough_add + dirt * .1, .08, 1.0); METALLIC = arm.b; SPECULAR = .45;
}

CURRENT CODE (levels/street_kit.gd)
const SCAN := {"plaster": [Color("aba3a0"), 1.0, 1.0, .05], "timber": [Color("6d655a"), .85, 1.0, 0.0], "stone": [Color("b5a793"), .9, 1.1, 0.0], "roof": [Color("905739"), .75, 1.2, -.05], "cobble": [Color("958f84"), .85, 1.2, 0.0], "slab": [Color("bab79e"), .8, .7, 0.0], "plank": [Color("433122"), .45, .7, -.05]}

func _materials() -> void:
	var fn := FastNoiseLite.new(); fn.frequency = .02; fn.fractal_octaves = 4; var nt := ImageTexture.create_from_image(_rgb(fn.get_seamless_image(256, 256)))
	for k in KitMesh.SIZE:
		var m := ShaderMaterial.new(); _mats[k] = m
		if k in ["leaf", "cloth"]: m.shader = preload("res://assets/slice/leaf.gdshader"); m.set_shader_parameter("sway", .012 if k == "leaf" else .035); continue
		m.set_shader_parameter("noise_tex", nt)
		if k == "glass": m.shader = preload("res://assets/slice/window.gdshader"); continue
		m.shader = preload("res://assets/slice/kit.gdshader"); var on: bool = SCAN.has(k) and ResourceLoader.exists(TEX + k + "_diff.jpg"); m.set_shader_parameter("has_scan", on)
		if not on: m.set_shader_parameter("rough_add", -.35 if k == "metal" else 0.0); continue
		for q in [["albedo_tex", "_diff"], ["normal_tex", "_nor"], ["arm_tex", "_arm"]]: m.set_shader_parameter(q[0], load(TEX + k + q[1] + ".jpg"))
		m.set_shader_parameter("mean", SCAN[k][0]); m.set_shader_parameter("contrast", SCAN[k][1]); m.set_shader_parameter("relief", SCAN[k][2]); m.set_shader_parameter("rough_add", SCAN[k][3])

func _street(turn: Basis, z0: float, z1: float) -> void:
	rng.seed = 5; _near = true; _m = KitMesh.new(); var at := Transform3D(turn, Vector3.ZERO); _home = at; var stone := Color("b9b0a2"); var hw := EDGE - .4
	# the road rises to its middle so rain runs to the sides; cart wheels have polished two tracks
	var top := func(x: float) -> float: return .055 * (1.0 - pow(x / hw, 2.0)) - .02
	var w := func(x: float) -> float: return 1.0 - .35 * exp(-pow((absf(x) - 1.5) / .35, 2.0)) - .45 * pow(absf(x) / hw, 8.0)
	var xs := []; for i in 21: xs.append(lerpf(-hw, hw, i / 20.0))
	var n := int(z1 - z0) + 1; for j in n:
		var a := z0 + j * (z1 - z0) / n; var b := z0 + (j + 1) * (z1 - z0) / n
		for i in 20: _m.quad("cobble", Vector3(xs[i], top.call(xs[i]), a), Vector3(xs[i + 1], top.call(xs[i + 1]), a), Vector3(xs[i + 1], top.call(xs[i + 1]), b), Vector3(xs[i], top.call(xs[i]), b), Vector3.UP, stone, [w.call(xs[i]), w.call(xs[i + 1]), w.call(xs[i + 1]), w.call(xs[i])])
	for s in [-1.0, 1.0]:
		# a stone channel, then curb stones laid one by one
		_m.quad("slab", Vector3(s * hw, -.02, z0), Vector3(s * hw, -.02, z1), Vector3(s * (hw + .2), -.05, z1), Vector3(s * (hw + .2), -.05, z0), Vector3.UP, stone.darkened(.12), [.5, .5, .4, .4]); _m.quad("slab", Vector3(s * (hw + .2), -.05, z0), Vector3(s * (hw + .2), -.05, z1), Vector3(s * (hw + .42), -.02, z1), Vector3(s * (hw + .42), -.02, z0), Vector3.UP, stone.darkened(.12), [.35, .35, .3, .3])
		var z := z0
		while z < z1: var L := rng.randf_range(.8, 1.25); _m.block("slab", Vector3(s * (EDGE + .11) + rng.randf_range(-.008, .008), LIFT / 2 - .06 + rng.randf_range(-.007, .007), z + L / 2), Vector3(.24, LIFT + .14, L - .012), _vary(Color("bdb5a7"), .08), .03, .75); z += L
		_m.quad("cobble", Vector3(s * EDGE, LIFT - .035, z0), Vector3(s * EDGE, LIFT - .035, z1), Vector3(s * 8.8, LIFT - .035, z1), Vector3(s * 8.8, LIFT - .035, z0), Vector3.UP, stone.darkened(.35), [.5, .5, .5, .5])     # what shows in the joints
		# paving slabs up to the houses
		var x := EDGE + .23; var row := 0
		for wide in [.75, .85, .75]:
			z = z0 - rng.randf() * .5
			while z < z1: var L := rng.randf_range(.7, 1.3); _m.block("slab", Vector3(s * (x + wide / 2), LIFT - .05 + rng.randf_range(-.005, .004), z + L / 2), Vector3(wide - .012, .1, L - .012), _vary(Color("c4baa9"), .09), .012, .92 - row * .08); z += L
			x += wide; row += 1
		_m.quad("cobble", Vector3(s * x, LIFT - .025, z0), Vector3(s * x, LIFT - .025, z1), Vector3(s * 46, LIFT - .025, z1), Vector3(s * 46, LIFT - .025, z0), Vector3.UP, stone.darkened(.05), [.75, .75, .7, .7])
		z = z0 + 6; while z < z1: _drain(Vector3(s * (hw + .2), -.03, z)); z += 14.0
	for i in 16: _decal(["patch", "stain", "crack"][i % 3], Vector3(rng.randf_range(-5, 5), .05, rng.randf_range(z0 + 2, z1 - 2)), Vector2(1.6, 2.2) * rng.randf_range(.7, 1.3), Vector3.UP, .5)
	for i in 14: _decal("moss", Vector3((1 if i % 2 else -1) * (EDGE - .1), .02, rng.randf_range(z0 + 1, z1 - 1)), Vector2(.7, rng.randf_range(1.2, 2.4)), Vector3.UP, .7)
	# weeds where nobody walks: along the walls and in the joints of the curb
	for i in 60: var s := 1.0 if i % 2 else -1.0; var p := Vector3(s * (8.55 if i % 3 else EDGE + .24), LIFT - .02, rng.randf_range(z0, z1)); for k in 9: var d := Vector3(rng.randf_range(-1, 1), rng.randf_range(.7, 1.6), rng.randf_range(-1, 1)).normalized(); _leaf(p + Vector3(rng.randf_range(-.05, .05), 0, rng.randf_range(-.08, .08)), d, rng.randf_range(.07, .16), _vary(Color("7a9c45"), .2))
	_show(_m, at, true)


/no_think

## Status

Cut at the 1-hour fair-use limit. Resubmit to continue.
