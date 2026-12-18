shader_type spatial;
render_mode cull_disabled;
// Pausable clock (see core/shader_clock.gd): TIME keeps running while the
// game is paused, so ShaderClock publishes how much of it was spent paused
// and we subtract that — animation freezes with the pause menu. (Unset, e.g.
// in the editor's own viewport, it's 0 and this is plain TIME.)
global uniform float time_offset;

// Held poses (see core/choppy.gd): 2 frames at 24 fps = 12 poses a second. Keep in sync.
const float STEP_SECONDS = 0.083333;
float held_time() {
	return floor((TIME - time_offset) / STEP_SECONDS) * STEP_SECONDS;
}
// Where the player's feet are, and how far their stepping reaches (0 = nobody is
// pushing anything). Published every frame by player/foliage_steps.gd.
global uniform vec3 foliage_pusher_pos;
global uniform float foliage_pusher_radius;
// Wind-swaying foliage material. Same albedo/colour handling as imported .glb
// materials, but lit with the project's toon lighting (shading/toon_light.gdshaderinc:
// banded sun shadows, smooth point lights) so trees and grass match the toon-shaded
// houses and characters. See world/foliage_wind.gd for how a prop gets wired up to
// this — per-instance wind tunables live there, exported on that node, since that's
// the actual node in the saved scene; this shader only knows about the numbers it's
// handed.
//
// cull_disabled: grass blades and leaf cards in this project are typically
// thin, single-sided planes that still need to be visible from both sides
// once they're swaying instead of sitting rigidly flat-on to the camera.
// Trees/trunks render fine double-sided too (same geometry, just also draws
// backfaces) — the trivial extra fill-rate cost is a non-issue for
// prop-scale meshes, so it's simplest to always disable culling here rather
// than add a second variant shader just for that one flag.
//
// Vertex sway wants "local height above the ground", which most foliage
// assets here give for free (mesh origin planted at the base, so VERTEX.y
// already IS that height) — but not every imported asset follows that
// convention (a flower card authored with its pivot at the center or top,
// say), and for one of those almost the entire mesh could read as height 0
// and barely sway at all. base_y corrects for that: FoliageWind.gd measures
// each mesh's own local AABB once at setup and hands its lowest Y down here,
// so height is always relative to wherever the mesh ACTUALLY starts,
// whatever the pivot convention of the source asset happened to be.
// wind_strength is in world units of sway per world unit of that height, so
// the same value naturally reads as a small flutter on short grass and a
// visibly bigger sway on a tall tree's crown; tune per-instance via
// FoliageWind's exports if a particular prop needs to look calmer or wilder
// than that default scaling.
#include "res://shading/toon_light.gdshaderinc"

uniform float base_y = 0.0;   // this mesh's own local AABB min Y — see world/foliage_wind.gd

uniform sampler2D albedo_texture : source_color;
uniform vec4 albedo_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform bool use_vertex_color = false;   // see shading/toon.gdshader's identical parameter
uniform float alpha_scissor_threshold : hint_range(0.0, 1.0) = 0.0;   // for leaf/blade cutout textures
uniform float roughness : hint_range(0.0, 1.0) = 1.0;
uniform float metallic : hint_range(0.0, 1.0) = 0.0;

uniform float wind_strength = 0.06;   // world-space sway per world unit of local VERTEX.y
uniform float wind_speed = 1.5;
uniform float wind_scale = 0.3;       // world-space frequency of the sway — lower = broader, slower gusts

// The shared gust field (world/wind_gusts.gd: a plain idle sway most of the time, swelling
// every few seconds as a gust sweeps along X). Computed right here from the prop's position
// and the clock, so no script has to push it to every material every frame — a big
// outdoor level has hundreds of these. Keep the numbers in sync with WindGusts.
// follow_gusts = false (FoliageWind.react_to_gusts off) keeps a constant idle sway instead.
uniform bool follow_gusts = true;
uniform float gust = 1.0;   // an extra multiplier on top, for scripts that want one (1 = as is)
const float GUST_BASE = 0.5;
const float GUST_PEAK = 1.8;
const float GUST_PERIOD = 8.5;
const float GUST_SHARPNESS = 6.0;
const float GUST_TRAVEL_SPEED = 6.0;

float gust_field(float world_x) {
	float local_time = held_time() - world_x / GUST_TRAVEL_SPEED;
	float phase = mod(local_time, GUST_PERIOD) / GUST_PERIOD;
	float bump = pow(max(sin(phase * PI), 0.0), GUST_SHARPNESS);
	return GUST_BASE + bump * (GUST_PEAK - GUST_BASE);
}

// Stepping through it: 0 = this prop ignores the player (trees); 1 = grass-like, flattens
// and leans away from the player's feet. `rustle` (0..1) is a quick shake pushed by
// world/foliage_wind.gd while the player is moving inside a bush.
uniform float step_bend = 0.0;
uniform float rustle = 0.0;
uniform float prop_height = 1.0;   // this prop's own height in the world (m), so a flower flattens as much as a tall grass blade does
// Drawn as one of many copies in a MultiMesh (world/foliage_batch.gd): each copy's own height and
// tint come in its per-instance custom data (r, gba) instead of prop_height and green_tint, so one
// material serves them all.
uniform bool batched = false;

// Per-instance tint applied ONLY to strongly-green texels (leaves), so a tree's
// trunk keeps its own colour. White = no change. See world/tree_variation.gd.
uniform vec3 green_tint : source_color = vec3(1.0);

varying vec3 v_tint;   // green_tint, or this copy's own when batched

const float MAX_BEND = 0.9;   // radians (about 50 degrees) a fully-trampled blade tips over

void vertex() {
	v_tint = batched ? INSTANCE_CUSTOM.gba : green_tint;
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float height = max(VERTEX.y - base_y, 0.0);
	// Phase depends on world position (not just TIME) so instances of the
	// same mesh scattered around the level don't all sway in lockstep — each
	// one samples a slightly different point of the same slow-moving "gust"
	// field instead.
	float phase = held_time() * wind_speed + dot(world_pos.xz, vec2(wind_scale));
	float gusting = follow_gusts ? gust_field(MODEL_MATRIX[3].x) : 1.0;
	float sway = height * wind_strength * gust * gusting;
	VERTEX.x += sin(phase) * sway;
	VERTEX.z += cos(phase * 0.7) * sway * 0.6;

	if (rustle > 0.001) {
		float t = held_time() * 24.0 + phase * 2.0;
		VERTEX.x += sin(t) * height * 0.09 * rustle;
		VERTEX.z += cos(t * 1.3) * height * 0.07 * rustle;
	}

	if (step_bend > 0.0 && foliage_pusher_radius > 0.0) {
		// Leans away from the player's feet like a bent stem: each point swings out on an arc around
		// the base below it, so the plant keeps its length (no flattening). The lean direction fades
		// to nothing right under the foot instead of flipping sign across it, so a flower the player
		// stands next to tips over rather than splaying open.
		vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		float root_y = MODEL_MATRIX[3].y;
		vec2 away = wp.xz - foliage_pusher_pos.xz;
		float dist = length(away);
		float near = 1.0 - smoothstep(0.0, foliage_pusher_radius, dist);
		near *= 1.0 - smoothstep(0.9, 1.8, abs(root_y - foliage_pusher_pos.y));   // only stepping on what is at your feet
		float world_h = height * length(MODEL_MATRIX[1].xyz);                  // height above the mesh's own base, so any pivot works
		float height_m = batched ? INSTANCE_CUSTOM.r : prop_height;
		float up = clamp(world_h / max(height_m, 0.05), 0.0, 1.0);
		float angle = near * step_bend * MAX_BEND * up;                        // the tip leans furthest, the root not at all
		float fade = smoothstep(0.0, foliage_pusher_radius * 0.35, dist);      // no sudden flip of direction at the foot
		vec2 dir = away / max(dist, 0.0001) * fade;
		wp.xz += dir * sin(angle) * world_h;
		wp.y -= (1.0 - cos(angle)) * world_h;
		VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz;
	}
}

void fragment() {
	vec4 tex = texture(albedo_texture, UV);
	vec3 color = albedo_color.rgb;
	if (use_vertex_color) {
		color *= COLOR.rgb;
	}
	vec3 albedo = tex.rgb * color;
	float leafness = smoothstep(0.03, 0.25, albedo.g - max(albedo.r, albedo.b));
	albedo = mix(albedo, albedo * v_tint, leafness);
	ALBEDO = albedo;
	ALPHA = tex.a * albedo_color.a;
	ALPHA_SCISSOR_THRESHOLD = alpha_scissor_threshold;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	SPECULAR = 0.0;   // toon look: no shiny sheen on leaves
}

// Same banded sun / smooth point-light lighting as the rest of the world
// (shading/toon_light.gdshaderinc), so trees and grass match the houses.
void light() {
	float band;
	DIFFUSE_LIGHT += toon_diffuse(ALBEDO, NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, LIGHT_IS_DIRECTIONAL, band);
}
