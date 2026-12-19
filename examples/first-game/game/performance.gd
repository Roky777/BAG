extends Node2D

const Courier = preload("res://courier.gd")
const TOWER = preload("res://art/tower.webp")
const CREAM := Color("#fff0d2")
const GOLD := Color("#ffd08b")
const SCALE := 3.0
const SOUNDS = {
	"launch": preload("res://art/launch.wav"),
	"grip": preload("res://art/grip.wav"),
	"miss": preload("res://art/miss.wav"),
}

var actor: Courier
var audio: AudioStreamPlayer
var tick := 0.0
var rail := Vector2(558, 192)
var phrase := "Spot the rail"
var sparks := 0.0


func _ready() -> void:
	actor = Courier.new()
	actor.scale = Vector2(SCALE, SCALE)
	actor.z_index = 2
	add_child(actor)
	audio = AudioStreamPlayer.new()
	audio.volume_db = -7
	add_child(audio)


func curve(from: float, to: float) -> float:
	return smoothstep(from, to, tick)


func ring(time: float, length: float) -> float:
	return maxf(0.0, 1.0 - absf(tick - time) / length)


func _physics_process(delta: float) -> void:
	var last := tick
	tick += delta
	for cue in [[1.95, "launch"], [2.48, "grip"], [3.89, "miss"], [4.65, "grip"]]:
		if last < cue[0] and tick >= cue[0]:
			audio.stream = SOUNDS[cue[1]]
			audio.play()
	var actor_state := "ready"
	var x := 454.0
	var y := 444.0
	var motion := 0.0
	var tension := 0.0
	phrase = "Spot the rail"
	rail = Vector2(546 + sin(tick * 2.4) * 24.0, 181 + sin(tick * 1.7) * 6.5)
	if tick < 1.66:
		motion = 18 * curve(0.35, 1.1)
	elif tick < 1.95:
		actor_state = "brace"
		phrase = "Load the jump"
		tension = 0.85
		motion = 55 * curve(1.66, 1.95)
	elif tick < 2.48:
		actor_state = "air"
		phrase = "Reach"
		x = lerpf(x, rail.x - 94, curve(1.95, 2.48))
		y = lerpf(y, rail.y + 204, curve(1.95, 2.48))
		motion = 122 * (1.0 - curve(2.28, 2.48))
		tension = 0.9
	elif tick < 3.89:
		actor_state = "hang"
		phrase = "Grip and settle"
		x = rail.x - 94
		y = rail.y + 204 + 15.0 * exp(-(tick - 2.48) * 14.0) * sin((tick - 2.48) * 23.0)
	elif tick < 4.64:
		actor_state = "fall"
		phrase = "Lose the grip"
		x = lerpf(rail.x - 94, 462, curve(3.89, 4.64))
		y = lerpf(rail.y + 204, 445, curve(3.89, 4.64))
		motion = -130 * ring(4.13, 0.24)
		tension = 0.75
	elif tick < 4.83:
		actor_state = "brace"
		phrase = "Catch the landing"
		x = 462
		tension = 0.35
	else:
		actor_state = "relief"
		phrase = "Recover"
		x = 462
	sparks = maxf(ring(2.49, 0.22), ring(3.92, 0.23))
	actor.position = Vector2(x, y)
	actor.pose(actor_state, tick, motion, (rail - actor.position) / SCALE, tension)
	queue_redraw()


func _draw() -> void:
	var ink := Color("#16121c")
	draw_texture_rect(TOWER, Rect2(0, 0, 960, 540), false, Color("#7a778a"))
	draw_rect(Rect2(0, 0, 960, 540), Color("#171422", 0.52))
	draw_rect(Rect2(0, 0, 960, 88), Color(ink, 0.62))
	draw_string(ThemeDB.fallback_font, Vector2(37, 45), "SKYLINE RELAY", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, CREAM)
	draw_string(ThemeDB.fallback_font, Vector2(38, 69), "CHARACTER PERFORMANCE", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, GOLD)
	draw_string(ThemeDB.fallback_font, Vector2(38, 497), phrase, HORIZONTAL_ALIGNMENT_LEFT, -1, 27, CREAM)
	draw_rect(Rect2(274, 444, 455, 17), Color("#4b3539"))
	draw_line(Vector2(274, 444), Vector2(729, 444), Color("#bf8a61"), 3, true)
	for i in range(6):
		var x := 287 + i * 73
		draw_line(Vector2(x, 461), Vector2(x - 30, 531), Color("#372733"), 9, true)
	var tone := GOLD.lerp(Color("#fef4c8"), sparks)
	draw_line(Vector2(750, 232), rail, Color("#2d2633"), 19, true)
	draw_line(Vector2(750, 228), rail - Vector2(0, 5), Color("#6b5360"), 3, true)
	draw_line(rail - Vector2(75, 0), rail + Vector2(75, 0), Color("#252132"), 22, true)
	draw_line(rail - Vector2(70, 2), rail + Vector2(70, -2), Color("#7b5b57"), 14, true)
	draw_line(rail - Vector2(68, 4), rail + Vector2(68, -4), tone, 4, true)
	for side in [-74, 74]:
		draw_circle(rail + Vector2(side, 0), 10, ink, true, -1, true)
		draw_circle(rail + Vector2(side, 0), 6, tone, true, -1, true)
	if sparks > 0:
		for i in range(11):
			var angle := TAU * i / 11
			var tip := rail + Vector2.from_angle(angle) * (1.0 - sparks) * (23 + i * 3)
			draw_circle(tip, 1.1 + sparks * 2, Color(GOLD, sparks), true, -1, true)
