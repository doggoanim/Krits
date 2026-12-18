// A towering column of dust, drawn as one MultiMesh of camera-facing puffs (see DustPlume).
// Each puff rises from the base to the top on a loop, swirling round the column and spreading
// out as it climbs, fading in at the bottom and out at the top. Per-puff randomness comes in
// INSTANCE_CUSTOM: x = phase along the climb, y = starting angle, z = how far out from the
// middle, w = size.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform float height = 600.0;
uniform float base_radius = 10.0;
uniform float top_radius = 110.0;
uniform float base_size = 24.0;
uniform float top_size = 150.0;
uniform float rise_speed = 0.006;          // climbs per second (1 = base to top in a second)
uniform float spin = 0.12;                 // radians per second round the column, at the base
uniform vec2 lean = vec2(40.0, 0.0);       // how far the top drifts with the wind (x, z), metres
uniform vec4 base_color : source_color = vec4(0.72, 0.56, 0.38, 1.0);
uniform vec4 top_color : source_color = vec4(0.9, 0.8, 0.64, 1.0);
uniform float opacity = 0.55;
uniform float brightness = 1.0;            // set by DustPlume from the time of day

varying float v_t;
varying float v_seed;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	float t = fract(c.x + TIME * rise_speed);
	float a = c.y * TAU + TIME * spin * (1.3 - t) + t * 2.5;
	float r = mix(base_radius, top_radius, t) * (0.25 + 0.75 * c.z);
	vec3 local = vec3(cos(a) * r + lean.x * t * t, t * height, sin(a) * r + lean.y * t * t);
	vec3 centre = (MODEL_MATRIX * vec4(local, 1.0)).xyz;
	float size = mix(base_size, top_size, t) * (0.7 + 0.6 * c.w);
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	vec3 up = INV_VIEW_MATRIX[1].xyz;
	vec3 world = centre + (right * VERTEX.x + up * VERTEX.y) * size;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
	v_t = t;
	v_seed = c.y * 17.0 + c.w * 5.0;
}

void fragment() {
	vec2 p = UV - vec2(0.5);
	float d = length(p) * 2.0;
	float n = noise(UV * 3.5 + vec2(v_seed, v_seed * 0.7)) * 0.6 + noise(UV * 7.0 - vec2(v_seed)) * 0.4;
	float puff = smoothstep(1.0, 0.72, d + (n - 0.5) * 0.5);   // fairly crisp edges, to sit with the toon look
	float fade = smoothstep(0.0, 0.12, v_t) * (1.0 - smoothstep(0.62, 1.0, v_t));
	vec3 col = mix(base_color.rgb, top_color.rgb, v_t);
	col *= mix(0.78, 1.06, 1.0 - UV.y);   // a little shade on each puff's underside
	ALBEDO = col * brightness;
	ALPHA = clamp(puff * fade * opacity, 0.0, 1.0);
}
