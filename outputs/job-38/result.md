func _dress_stall(at: Transform3D, stripe: Color) -> void:
	_m.xf = at
	var ps = [Vector3(-1.25, 0, -0.6), Vector3(1.25, 0, -0.6), Vector3(-1.25, 0, 0.6), Vector3(1.25, 0, 0.6)]
	var hh = [2.5, 2.5, 2.15, 2.15]
	for i in range(4): _m.block("timber", ps[i] + Vector3(0, hh[i] * 0.5, 0), Vector3(0.12, hh[i], 0.12), _vary(WOOD, 0.06))
	_m.beam("timber", Vector3(-1.25, 2.5, -0.6), Vector3(1.25, 2.5, -0.6), 0.12, 0.12, _vary(WOOD, 0.06), Vector3.BACK)
	_m.beam("timber", Vector3(-1.25, 2.15, 0.6), Vector3(1.25, 2.15, 0.6), 0.12, 0.12, _vary(WOOD, 0.06), Vector3.BACK)
	_m.beam("timber", Vector3(-1.25, 2.5, -0.6), Vector3(-1.25, 2.15, 0.6), 0.1, 0.1, _vary(WOOD, 0.06), Vector3.RIGHT)
	_m.beam("timber", Vector3(1.25, 2.5, -0.6), Vector3(1.25, 2.15, 0.6), 0.1, 0.1, _vary(WOOD, 0.06), Vector3.RIGHT)
	for i in range(5):
		var zz = -0.48 + i * 0.24
		var f = (zz + 0.6) / 1.2
		var yt = 0.95 - 0.15 * f
		_m.block("plank", Vector3(0, yt - 0.01, zz), Vector3(2.3, 0.02, 0.23), _vary(WOOD, 0.09), 0.0)
	for i in range(9): _m.block("plank", Vector3(-1.08 + i * 0.27, 0.4, 0.602), Vector3(0.25, 0.8, 0.014), _vary(WOOD, 0.09), 0.0)
	_m.beam("timber", Vector3(-1.15, 0.82, 0.625), Vector3(1.15, 0.82, 0.625), 0.09, 0.03, _vary(WOOD, 0.06), Vector3.BACK, 0.0)
	var fcols = [Color("c0392b"), Color("ff8c00"), Color("ffe64d"), Color("800080"), Color("c0392b"), Color("d4a017"), Color("6b8e23"), Color("6b8e23")]
	for r in range(2):
		for i in range(4):
			var t = r * 4 + i
			var cx = -0.825 + i * 0.55
			var cz = -0.18 + r * 0.42
			var ff = (cz + 0.6) / 1.2
			var cy = 0.95 - 0.15 * ff
			var hs = 0.22
			var w0 = Vector3(cx - hs, cy + hs * 0.125, cz - hs)
			var w1 = Vector3(cx + hs, cy + hs * 0.125, cz - hs)
			var w2 = Vector3(cx + hs, cy - hs * 0.125, cz + hs)
			var w3 = Vector3(cx - hs, cy - hs * 0.125, cz + hs)
			_m.quad("plank", w0, w1, w2, w3, Vector3.UP, _vary(WOOD, 0.1))
			for k in range(4):
				var a = [w0, w1, w2, w3][k]
				var b = [w1, w2, w3, w0][k]
				_m.quad("plank", a, b, b + Vector3(0, 0.03, 0), a + Vector3(0, 0.03, 0), Vector3.UP, _vary(WOOD, 0.1))
			var n = 6 if t > 5 else 14 + int(rng.randf_range(0, 5))
			for j in range(n):
				var rad = 0.09 if t > 5 else rng.randf_range(0.035, 0.06)
				var lay = j < n / 2
				var aa = rng.randf_range(0, TAU)
				var dd = rng.randf_range(0.05, 0.14)
				var py = cy + rad + (1 if lay else 0) * rad * 1.7
				var p = Vector3(cx + cos(aa) * dd, py, cz + sin(aa) * dd)
				_m.tube("leaf", p - Vector3(0, rad, 0), p, rad, fcols[t], Vector3.RIGHT, 0, TAU, 6)
				_m.tube("leaf", p, p + Vector3(0, rad, 0), rad, fcols[t], Vector3.RIGHT, 0, TAU, 6)
	for i in range(10):
		var x = -1.17 + i * 0.26
		var cc = stripe if i % 2 == 0 else Color("fbf6ea")
		for k in range(5):
			var z0 = -0.75 + k * 0.34
			var z1 = z0 + 0.34
			var y0 = 2.55 - (z0 + 0.75) * 0.265 - 0.08 * sin((z0 + 0.75) / 1.7 * PI)
			var y1 = 2.55 - (z1 + 0.75) * 0.265 - 0.08 * sin((z1 + 0.75) / 1.7 * PI)
			if k == 4: y1 -= 0.16
			_m.quad("cloth", Vector3(x - 0.12, y0, z0), Vector3(x + 0.12, y0, z0), Vector3(x + 0.12, y1, z1), Vector3(x - 0.12, y1, z1), Vector3.UP, cc)
	_m.tube("leaf", Vector3(1.6, 0.0, 0), Vector3(1.6, 0.7, 0), 0.22, Color("b79a6b"), Vector3.RIGHT, 0, TAU, 12, 1.0, false, 0.03)
	_m.tube("leaf", Vector3(1.6, 0.7, 0), Vector3(1.6, 1.3, 0), 0.15, Color("b79a6b"), Vector3.RIGHT, 0, TAU, 12, 1.0, false, 0.03)
	_m.tube("metal", Vector3(0, 2.15, 0.55), Vector3(0, 1.58, 0.55), 0.012, IRON, Vector3.RIGHT)
	_m.tube("metal", Vector3(-0.17, 1.58, 0.55), Vector3(0.17, 1.58, 0.55), 0.012, IRON, Vector3.UP)
	_m.tube("metal", Vector3(-0.17, 1.58, 0.55), Vector3(-0.17, 1.32, 0.55), 0.008, IRON, Vector3.FRONT)
	_m.tube("metal", Vector3(0.17, 1.58, 0.55), Vector3(0.17, 1.32, 0.55), 0.008, IRON, Vector3.FRONT)
	_m.tube("metal", Vector3(-0.17, 1.32, 0.55), Vector3(-0.17, 1.30, 0.55), 0.07, IRON, Vector3.RIGHT, 0, TAU, 10)
	_m.tube("metal", Vector3(0.17, 1.32, 0.55), Vector3(0.17, 1.30, 0.55), 0.07, IRON, Vector3.RIGHT, 0, TAU, 10)
	_m.xf = Transform3D()
END_OF_ANSWER