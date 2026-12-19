extends Node2D

const HELMET = preload("res://art/courier-helmet-v2.png")
const COAT = preload("res://art/courier-coat-v2.png")
const BOOT = preload("res://art/courier-boot-v2.png")
const GLOVE = preload("res://art/courier-glove-v2.png")
const GRIP = preload("res://art/courier-grip-v2.png")
const SLEEVE = preload("res://art/courier-sleeve-v2.png")
const UPPER := 21.0
const LOWER := 20.0
const SHOULDER := Vector2(12, -40)

var skeleton: Skeleton2D
var upper: Bone2D
var lower: Bone2D
var arm: Polygon2D
var glove: Sprite2D
var head: Sprite2D
var coat: Sprite2D
var left_boot: Sprite2D
var right_boot: Sprite2D
var face: Node2D
var eyes := Vector2.ZERO
var eye_height := 1.0
var expression := "ready"
var scarf := PackedVector2Array()
var hips := Vector2(0, -23)
var head_lean := 0.0
var wind := 0.0
var strain := 0.0
var movement_state := ""
var state_start := 0.0
var glove_size := Vector2(18, 17)
var free_glove: Sprite2D
var palette_shadow := Color("#20252c")
var current_hand := Vector2.ZERO
var time := 0.0


func sprite(texture: Texture2D, dimensions: Vector2) -> Sprite2D:
	var part := Sprite2D.new()
	part.texture = texture
	part.scale = dimensions / texture.get_size()
	add_child(part)
	return part


func _ready() -> void:
	left_boot = sprite(BOOT, Vector2(24, 16))
	right_boot = sprite(BOOT, Vector2(24, 16))
	free_glove = sprite(GLOVE, Vector2(14, 13))
	coat = sprite(COAT, Vector2(51, 42))
	head = sprite(HELMET, Vector2(68, 64))
	face = Node2D.new()
	add_child(face)
	face.draw.connect(_draw_face)

	skeleton = Skeleton2D.new()
	skeleton.name = "CourierSkeleton"
	add_child(skeleton)
	upper = Bone2D.new()
	upper.name = "UpperArm"
	upper.set_autocalculate_length_and_angle(false)
	upper.length = UPPER
	upper.position = SHOULDER
	upper.rest = upper.transform
	skeleton.add_child(upper)
	lower = Bone2D.new()
	lower.name = "Forearm"
	lower.set_autocalculate_length_and_angle(false)
	lower.position = Vector2(UPPER, 0)
	lower.length = LOWER
	lower.rest = lower.transform
	upper.add_child(lower)

	arm = Polygon2D.new()
	arm.name = "WeightedSleeve"
	arm.skeleton = NodePath("../CourierSkeleton")
	arm.color = Color.WHITE
	var points := PackedVector2Array()
	var weights_upper := PackedFloat32Array()
	var weights_lower := PackedFloat32Array()
	var texcoords := PackedVector2Array()
	var widths := [5.7, 5.9, 5.3, 4.8, 4.0]
	for i in range(5):
		points.append(SHOULDER + Vector2(i * 10.0, -widths[i]))
		var weight := 1.0 - smoothstep(10.0, 30.0, i * 10.0)
		weights_upper.append(weight)
		weights_lower.append(1.0 - weight)
		texcoords.append(Vector2(i * 39.5, 0))
	for i in range(4, -1, -1):
		points.append(SHOULDER + Vector2(i * 10.0, widths[i]))
		var weight := 1.0 - smoothstep(10.0, 30.0, i * 10.0)
		weights_upper.append(weight)
		weights_lower.append(1.0 - weight)
		texcoords.append(Vector2(i * 39.5, 47))
	arm.polygon = points
	var strips: Array[PackedInt32Array] = []
	for i in range(4):
		strips.append(PackedInt32Array([i, i + 1, 8 - i, 9 - i]))
	arm.polygons = strips
	arm.texture = SLEEVE
	arm.uv = texcoords
	add_child(arm)
	arm.add_bone(NodePath("UpperArm"), weights_upper)
	arm.add_bone(NodePath("UpperArm/Forearm"), weights_lower)
	glove = sprite(GLOVE, glove_size)
	glove.z_index = 1
	pose("ready", 0.0, 0.0, Vector2(27, -23), 0.0)


func pose(state: String, clock: float, movement: float, target: Vector2, tension: float) -> void:
	var delta := clampf(clock - time, 0.0, 0.08)
	time = clock
	if movement_state != state:
		movement_state = state
		state_start = clock
	var elapsed := clock - state_start
	var held := state in ["hang", "win"]
	var airborne := state == "air"
	var dropping := state == "fall"
	var crouching := state == "brace"
	var retrying := state == "ready" and elapsed < 0.25
	expression = state
	var lean := clampf(movement / 270.0, -1.0, 1.0)
	var lift := smoothstep(0.03, 0.21, elapsed) if airborne else 0.0
	var recoil := exp(-elapsed * 10.0) * sin(elapsed * 24.0) if held else 0.0
	var effort := smoothstep(0.27, 0.75, tension)
	var breath := sin(clock * 4.7) * 0.8
	var compress := 8.0 if crouching else 4.9 * exp(-elapsed * 10.0) if retrying else 0.0
	var follow := sin(elapsed * 10.0) * exp(-elapsed * 3.5)
	hips = Vector2(lean * 5.0, -25 + compress + (2.3 if held else 0.0))
	coat.position = hips + Vector2(0, -6 + breath * 0.35 + recoil * 3.0)
	coat.rotation = lean * 0.17 + recoil * 0.08 - (0.13 if dropping else 0.0)
	coat.scale = Vector2(51.0 * (1.0 + compress * 0.009), 42.0 * (1.0 - compress * 0.008)) / COAT.get_size()
	head.position = Vector2(lean * 7.0 + recoil * 2.0, -65 + compress + breath + recoil * 3.8)
	var head_target := clampf(target.x / 180.0, -0.28, 0.28) * 0.37 + lean * 0.11
	head_lean = lerpf(head_lean, head_target + recoil * 0.11 - (0.13 if dropping else 0.0), 1.0 - exp(-delta * 13))
	head.rotation = head_lean
	face.position = head.position
	face.rotation = head.rotation
	eyes = eyes.lerp(Vector2(clampf(target.x / 15.0, -2.9, 3.2), clampf(target.y / 36.0, -2.2, 1.7)),
		1.0 - exp(-delta * 31.0))
	var blink := absf(fmod(clock + 0.61, 3.72) - 0.075)
	var opening := 0.81 + effort * 0.22 if airborne else 1.16 if dropping else 0.90
	if held:
		opening = 0.87 + exp(-elapsed * 8.0) * 0.29
	eye_height = lerpf(0.08, opening, smoothstep(0.0, 0.075, blink)) if not dropping else 1.17
	strain = effort if airborne else 0.7 * exp(-elapsed * 6.0) if held else 0.0

	var feet_raise := 0.0
	var right_raise := 0.0
	if airborne:
		feet_raise = lift * (9.0 + follow * 6.0)
		right_raise = lift * (14.0 + follow * 5.5)
	elif dropping:
		feet_raise = smoothstep(0.0, 0.27, elapsed) * 6.0
		right_raise = feet_raise + 6.0
	elif held:
		feet_raise = 8.0 + recoil * 5.0
		right_raise = 12.0 - recoil * 6.0
	left_boot.position = Vector2(-12 - lean * 6 + recoil * 4.0, -8 - feet_raise)
	right_boot.position = Vector2(12 - lean * 4 - recoil * 3.0, -8 - right_raise)
	left_boot.rotation = -0.19 - lean * 0.33 if airborne or held else 0.0
	right_boot.rotation = 0.18 - lean * 0.19 if airborne or held else 0.0
	free_glove.position = Vector2(-17 - absf(lean) * 7.0 + recoil * 4.0,
		-26 - lift * 5.0 + compress - (9.0 if dropping else 0.0))
	free_glove.rotation = -0.56 * lean + recoil * 0.35

	upper.position = SHOULDER + Vector2(lean * 3.0, compress + recoil * 2.1)
	var hand_goal := Vector2(22 + lean * 3.0, -15 + compress)
	if held:
		hand_goal = target
	elif airborne:
		hand_goal = Vector2(20 - lean * 15.0, -27 - follow * 4.0)
		var approach := lift * (1.0 - smoothstep(21.0, 113.0, absf(target.y + 66.0)))
		hand_goal = hand_goal.lerp(Vector2(clampf(target.x + 10.0, -17, 35), clampf(target.y, -81, -49)), approach)
	elif dropping:
		hand_goal = Vector2(26 + sin(elapsed * 13.0) * 3.8, -35 - 5.0 * follow)
	var reach := hand_goal - upper.position
	var distance := clampf(reach.length(), 5.0, UPPER + LOWER - 0.5)
	var bend := 1.0
	var elbow := bend * acos(clampf((distance * distance - UPPER * UPPER - LOWER * LOWER) / (2.0 * UPPER * LOWER), -1.0, 1.0))
	var angle := reach.angle() - atan2(LOWER * sin(elbow), UPPER + LOWER * cos(elbow))
	upper.rotation = angle
	lower.rotation = elbow
	current_hand = upper.position + Vector2.from_angle(angle) * UPPER + Vector2.from_angle(angle + elbow) * LOWER
	glove.texture = GRIP if held else GLOVE
	glove.scale = glove_size / glove.texture.get_size()
	glove.position = current_hand
	glove.rotation = -0.08 if held else (angle + elbow) * 0.52
	wind = lerpf(wind, lean * 15.0 + tension * 19.0, 1.0 - exp(-delta * 5.0))
	scarf = PackedVector2Array()
	var origin := Vector2(-12, -49 + compress + recoil * 3.0)
	for i in range(18):
		var f := i / 17.0
		scarf.append(origin + Vector2(-f * (35.0 + wind * 0.6),
			f * (8.0 - wind * 0.35) + sin(clock * 7.2 - f * 7.9) * f * (5.0 + absf(wind) * 0.2)))
	queue_redraw()
	face.queue_redraw()


func _draw() -> void:
	if scarf.size() > 2:
		var silk := PackedVector2Array()
		var highlights := PackedVector2Array()
		for i in range(scarf.size()):
			var t := float(i) / float(scarf.size() - 1)
			var width := lerpf(4.0, 1.1, t) + sin(t * PI) * 1.75
			silk.append(scarf[i] - Vector2(0, width))
			highlights.append(scarf[i] - Vector2(0, width * 0.55))
		for i in range(scarf.size() - 1, -1, -1):
			var t := float(i) / float(scarf.size() - 1)
			silk.append(scarf[i] + Vector2(0, lerpf(4.0, 1.1, t) + sin(t * PI) * 1.75))
		draw_colored_polygon(silk, Color("#a54732"))
		var rim := silk.duplicate()
		rim.append(silk[0])
		draw_polyline(rim, Color("#5e2c2b"), 1.3, true)
		draw_polyline(highlights, Color("#d27850"), 1.2, true)
	if left_boot and right_boot:
		for index in range(2):
			var shoe: Sprite2D = left_boot if index == 0 else right_boot
			var direction := -1 if index == 0 else 1
			var hip := hips + Vector2(8 * direction, -1)
			var ankle := shoe.position - Vector2(2, 4)
			var knee := hip.lerp(ankle, 0.5) + Vector2(4.1 * direction, 0)
			var line := PackedVector2Array([hip, knee, ankle])
			draw_polyline(line, palette_shadow, 9.0, true)
			draw_polyline(line, Color("#52645c") if index else Color("#394c4d"), 5.9, true)


func _draw_face() -> void:
	for index in range(2):
		var center := Vector2(3.8 if index == 0 else 17.1, 2.7 if index == 0 else 3.1)
		var right_eye := 1.0 if index == 0 else 0.82
		face.draw_set_transform(center, -0.08, Vector2(right_eye, maxf(0.09, eye_height)))
		face.draw_circle(Vector2(0, 0.4), 4.9, Color("#1c171b"), true, -1, true)
		face.draw_circle(Vector2.ZERO, 4.35, Color("#ffebbd"), true, -1, true)
		face.draw_circle(eyes * 0.68, 2.55, Color("#211d23"), true, -1, true)
		face.draw_circle(eyes * 0.68 + Vector2(-0.6, -0.8), 0.82, Color("#fff5de"), true, -1, true)
		face.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
		var rise: float = (2.0 if expression == "fall" else -strain) + (0.55 if index == 0 else 0)
		face.draw_line(center + Vector2(-3.7, -6.5 - rise), center + Vector2(3.7, -7.4 - rise + strain * 1.4),
			Color("#e3ab70"), 1.3, true)
	if expression == "fall":
		face.draw_circle(Vector2(10.1, 13.4), 2.5, Color("#1d161a"), true, -1, true)
		face.draw_arc(Vector2(10.1, 13.4), 2.5, 0.07, 2.95, 14, Color("#be885c"), 1.05, true)
	elif expression == "win" or expression == "relief":
		face.draw_arc(Vector2(10.3, 11.9), 4.2, 0.05, 2.95, 18, Color("#ecc28b"), 1.25, true)
	else:
		face.draw_line(Vector2(8.4, 13.3), Vector2(12.5, 13.4 - strain * 1.4), Color("#c69066"), 1.0, true)
