class_name AbilityData
extends Resource
## An ability the player can learn and put on hotbar slots 1-3. Built by
## AbilityLibrary; `id` is what gets saved. What it actually does when
## triggered lives in AbilityRunner, switched on `effect`.

enum Effect { HEAL, GUARD, AIR_STEP, SHOCKWAVE, ORB_STACK, FISH, DASH, SLAM, LANTERN_PULSE }

@export var id: StringName = &""
@export var display_name := ""
@export_multiline var description := ""
@export var effect: Effect = Effect.HEAL
@export var stamina_cost := 0.0   ## spent from the stamina bar on use; can't be used without enough
@export var cooldown := 10.0       ## seconds before it can be used again
@export var price := 0             ## 0 = not sold in shops
@export var amount := 0.0          ## heal HP / damage multiplier / jump velocity / dash speed, per effect
@export var staff_amount := 0.0    ## replaces `amount` while a staff is equipped, for effects that scale differently with magic (0 = same)
@export var duration := 0.0        ## guard time
@export var radius := 0.0          ## shockwave / slam / lantern_pulse reach
@export var icon: Texture2D        ## optional; slots fall back to a coloured initial
@export var color := Color(0.8, 0.8, 0.8)
