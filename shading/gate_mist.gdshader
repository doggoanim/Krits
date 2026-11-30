// A soft white curtain of mist for the far side of a gate that leads to another level
// (see TownGate): hides the void beyond while still looking like weather, not a wall.
// Several of these planes are stacked one behind another; the nearer ones are thin and wispy,
// the back one is thick enough to be opaque. Animates on the game's stepped clock (see Choppy):
// keep STEP_SECONDS in step with core/choppy.gd.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix;

uniform vec4 mist_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float density = 1.0;      // 0 = clear, 1+ = solid in the middle
uniform float seed = 0.0;         // offsets the noise so stacked layers don't line up
uniform float drift = 0.06;       // how fast the wisps roll sideways
uniform float edge_fade = 0.12;   // soft border on the sides and top (UV units)

const float STEP_SECONDS = 2.0 / 24.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * noise(p);
		p *= 2.03;
		a *= 0.5;
	}
	return v;
}

void fragment() {
	float t = floor(TIME / STEP_SECONDS) * STEP_SECONDS;
	vec2 p = UV * vec2(3.0, 2.2) + vec2(seed * 7.3 + t * drift, seed * 3.1 - t * drift * 0.4);
	float n = fbm(p);
	float edge = smoothstep(0.0, edge_fade, UV.x) * smoothstep(0.0, edge_fade, 1.0 - UV.x)
			* smoothstep(0.0, edge_fade, UV.y);   // fade at the top; the bottom runs into the floor
	float thick = clamp(density * (0.55 + 0.9 * n), 0.0, 1.0);
	ALBEDO = mist_color.rgb * (0.93 + 0.07 * n);
	ALPHA = thick * edge * mist_color.a;
}
