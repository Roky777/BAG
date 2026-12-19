extends Node2D

const Courier = preload("res://courier.gd")
const CharacterStudy = preload("res://performance.gd")
const BACKDROP = preload("res://art/tower.webp")
const VOICES = {
	"grip": preload("res://art/grip.wav"), "launch": preload("res://art/launch.wav"),
	"miss": preload("res://art/miss.wav"), "signal": preload("res://art/signal.wav")
}
const CREAM := Color("#fcebc8")
const AMBER := Color("#ffc675")
const TEAL := Color("#84ddca")
const TEXT_DIM := Color("#bbbfcc")
const RAIL_X := [468.0, 578.0, 429.0, 561.0, 397.0, 543.0, 465.0]
const FLOOR_Y := 483.0
const RAIL_GAP := 132.0
const CENTER := 480.0

var courier: Courier
var audio: AudioStreamPlayer
var state := "ready"
var altitude := 0.0
var position_player := Vector2(CENTER, FLOOR_Y)
var speed := Vector2.ZERO
var next_rail := 0
var grip_offset := 0.0
var grip_settle := 0.0
var launch_target := CENTER
var time := 0.0
var run_time := 0.0
var best := 0.0
var time_in_state := 0.0
var shake := 0.0
var jump_clock := 0.0
var apex_base := FLOOR_Y
var mode := "normal"
var test_route := "miss"
var test_flags := {}
var test_done := false
var particles: Array[Dictionary] = []
var font: Font = ThemeDB.fallback_font
var best_path := "user://relay-best.txt"
var show_help := true
var mute := false
var paused_game := false
var overlay: Node2D


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if "--toolkit-character" in args:
		mode = "character"
		set_physics_process(false)
		add_child(CharacterStudy.new())
		return
	for candidate in ["poses", "playtest", "capture"]:
		if "--toolkit-" + candidate in args:
			mode = candidate
	if mode != "normal":
		best_path = "user://relay-toolkit-test.txt"
		if FileAccess.file_exists(best_path):
			DirAccess.remove_absolute(best_path)
	best = load_time()
	for input in [
		["grip", [KEY_SPACE, KEY_UP], [JOY_BUTTON_A]],
		["left", [KEY_A, KEY_LEFT], [JOY_BUTTON_DPAD_LEFT]],
		["right", [KEY_D, KEY_RIGHT], [JOY_BUTTON_DPAD_RIGHT]],
		["retry", [KEY_R, KEY_ENTER], [JOY_BUTTON_X]],
		["toggle_pause", [KEY_ESCAPE, KEY_P], [JOY_BUTTON_START]],
		["mute", [KEY_M], []]
	]:
		add_action(input[0], input[1], input[2])
	courier = Courier.new()
	add_child(courier)
	courier.z_index = 2
	overlay = Node2D.new()
	overlay.z_index = 4
	add_child(overlay)
	overlay.draw.connect(draw_overlay)
	audio = AudioStreamPlayer.new()
	audio.volume_db = -6.0
	add_child(audio)
	test_flags.launch = true
	if mode == "poses":
		verify_poses.call_deferred()


func add_action(action: String, keys: Array, buttons: Array) -> void:
	if InputMap.has_action(action):
		return
	InputMap.add_action(action)
	for key in keys:
		var item := InputEventKey.new()
		item.physical_keycode = key
		InputMap.action_add_event(action, item)
	for button in buttons:
		var item := InputEventJoypadButton.new()
		item.button_index = button
		InputMap.action_add_event(action, item)


func verify_poses() -> void:
	var mesh_ok := courier.arm.get_bone_count() == 2
	for vertex in range(courier.arm.polygon.size()):
		mesh_ok = mesh_ok and absf(courier.arm.get_bone_weights(0)[vertex] + courier.arm.get_bone_weights(1)[vertex] - 1.0) < 0.001
	var target := Vector2(30, -68)
	courier.pose("hang", 0.45, 0.0, target, 0.0)
	var near := courier.current_hand.distance_to(target) < 1.0
	var steadiness := true
	for frame in range(1, 13):
		var shifted := target + Vector2(frame * 0.25, sin(frame * 0.3) * 1.6)
		courier.pose("hang", 0.45 + frame / 60.0, 0.0, shifted, 0.0)
		steadiness = steadiness and courier.current_hand.distance_to(shifted) < 1.0
	courier.pose("fall", 0.63, -220.0, Vector2(33, -40), 0.0)
	var recovering := courier.current_hand.distance_to(target) > 12 and courier.eye_height > 1
	courier.pose("brace", 0.8, 0, target, 0)
	var planted := absf(courier.left_boot.position.y + 8) < 0.1 and absf(courier.right_boot.position.y + 8) < 0.1
	report([check("weighted_mesh", mesh_ok, "Two native bones, with each mesh vertex normalized."),
		check("reach", near, "The glove reaches the anchor within one game pixel."),
		check("moving_grip", steadiness, "The glove stays planted through 12 changing points on the rail."),
		check("planted_brace", planted, "Both boots stay on the deck as the hips drop."),
		check("recovery", recovering, "The glove retracts and the eyes widen on a miss.")])


func load_time() -> float:
	if not FileAccess.file_exists(best_path):
		return 0.0
	return FileAccess.get_file_as_string(best_path).to_float()


func save_time() -> void:
	if best > 0.0 and run_time >= best:
		return
	best = run_time
	var file := FileAccess.open(best_path, FileAccess.WRITE)
	if file:
		file.store_string(str(best))
		file.close()


func bar(index: int) -> Vector2:
	var offset := 0.0 if index == 0 else sin(time * (1.16 + index * 0.10) + index * 0.97) * (30 + index * 4)
	return Vector2(RAIL_X[index] + offset, FLOOR_Y - (index + 1) * RAIL_GAP)


func set_state(value: String) -> void:
	if state != value:
		state = value
		time_in_state = 0.0


func cue(key: String) -> void:
	if mute or mode in ["poses", "playtest"]:
		return
	audio.stream = VOICES[key]
	audio.play()


func take_off() -> void:
	launch_target = bar(next_rail).x
	apex_base = position_player.y
	jump_clock = 0.0
	speed = Vector2(clampf((launch_target - position_player.x) * 3.2, -300, 300), -604)
	set_state("air")
	show_help = false
	cue("launch")


func reset_route() -> void:
	if state == "failed" and mode == "playtest":
		test_flags.retry = true
	next_rail = 0
	altitude = 0.0
	position_player = Vector2(CENTER, FLOOR_Y)
	speed = Vector2.ZERO
	jump_clock = 0.0
	run_time = 0.0
	show_help = true
	particles.clear()
	set_state("ready")


func set_input(action: String, pressing: bool) -> void:
	if pressing and not Input.is_action_pressed(action):
		Input.action_press(action)
	elif not pressing and Input.is_action_pressed(action):
		Input.action_release(action)


func simulate_play() -> void:
	if mode in ["playtest", "capture"] and test_route == "miss":
		if state == "failed":
			if mode == "capture" and time_in_state < 0.5:
				return
			test_flags.failure = true
			test_route = "retry"
			set_input("grip", false)
			set_input("left", false)
			set_input("retry", true)
		elif state == "ready":
			set_input("grip", time > (0.85 if mode == "capture" else 0.25))
		else:
			set_input("grip", false)
			set_input("left", true)
		return
	if mode in ["playtest", "capture"] and test_route == "retry":
		set_input("retry", false)
		test_route = "climb"
	if state == "ready":
		set_input("grip", time_in_state > (0.85 if mode == "capture" else 0.08))
	elif state == "hang":
		set_input("grip", time_in_state < (0.27 if mode == "capture" else 0.2))
	elif state == "air":
		set_input("grip", jump_clock > 0.11)
		var x := bar(next_rail).x - position_player.x
		set_input("left", x < -22)
		set_input("right", x > 22)
	else:
		set_input("grip", false)
		set_input("left", false)
		set_input("right", false)


func check(id: String, passed: bool, detail: String) -> Dictionary:
	return {"id": id, "passed": passed, "detail": detail}


func report(checks: Array) -> void:
	print("TOOLKIT_RESULT " + JSON.stringify({"checks": checks}))
	get_tree().quit()


func finish_test() -> void:
	if test_done:
		return
	test_done = true
	report([
		check("launch", test_flags.get("launch", false), "Main scene started and built the playable rig."),
		check("contact", test_flags.get("contact", false), "Held grip entered the rail contact state."),
		check("failure", test_flags.get("failure", false), "A route without a grip failed."),
		check("retry", test_flags.get("retry", false), "Normal retry input returned to the launch deck."),
		check("finish", state == "win" and next_rail == RAIL_X.size(), "The input route reached the final relay."),
		check("save", state == "win" and load_time() > 0.0, "The finish wrote a best-time record that can be read back.")
	])


func _physics_process(delta: float) -> void:
	if mode == "poses" or test_done:
		return
	time += delta
	time_in_state += delta
	if Input.is_action_just_pressed("toggle_pause"):
		paused_game = not paused_game
	if Input.is_action_just_pressed("mute"):
		mute = not mute
		if mute:
			audio.stop()
	if paused_game:
		queue_redraw()
		overlay.queue_redraw()
		return
	if mode != "normal":
		simulate_play()
	var steering := Input.get_axis("left", "right")
	var grip := Input.is_action_pressed("grip")
	if Input.is_action_just_pressed("retry"):
		reset_route()
	if state == "ready" and Input.is_action_just_pressed("grip"):
		set_state("brace")
	elif state == "brace" and time_in_state >= 0.075:
		take_off()
	elif state == "hang":
		var anchor := bar(next_rail - 1)
		grip_settle = lerpf(grip_settle, 0.0, 1.0 - exp(-17.0 * delta))
		grip_offset = lerpf(grip_offset, clampf(grip_offset, -50, 22), 1.0 - exp(-14.0 * delta))
		position_player = anchor + Vector2(grip_offset, 68 + grip_settle)
		if not grip:
			take_off()
	elif state == "air":
		jump_clock += delta
		var steering_target := steering * 292
		if absf(steering) < 0.1:
			steering_target = clampf((launch_target - position_player.x) * 2.7, -165, 165)
		speed.x = move_toward(speed.x, steering_target, 860 * delta)
		speed.y += 1000 * delta
		position_player += speed * delta
		position_player.x = clampf(position_player.x, 190, 770)
		var target := bar(next_rail)
		if grip and absf(position_player.x - target.x) < 74 and absf(position_player.y - 68 - target.y) < 12:
			catch_rail(target)
		elif position_player.y > apex_base + 116.0:
			speed = Vector2.ZERO
			set_state("failed")
			cue("miss")
	elif state == "win":
		grip_settle = lerpf(grip_settle, 0.0, 1.0 - exp(-17.0 * delta))
		grip_offset = lerpf(grip_offset, clampf(grip_offset, -50, 22), 1.0 - exp(-14.0 * delta))
		position_player = bar(next_rail - 1) + Vector2(grip_offset, 68 + grip_settle)

	if state in ["air", "hang"]:
		run_time += delta
		var camera_target := maxf(0, 366 - position_player.y)
		altitude = lerpf(altitude, camera_target, 1.0 - exp(-6.0 * delta))
	var shift := Vector2(sin(time * 116.0), cos(time * 98.0)) * shake
	shake = move_toward(shake, 0, 26 * delta)
	courier.position = position_player + Vector2(0, altitude) + shift
	var looking := bar(mini(next_rail, RAIL_X.size() - 1)) - position_player
	if state in ["win", "hang"]:
		var anchor := bar(next_rail - 1)
		anchor.x += clampf(grip_offset + 31.0, -52, 52)
		looking = anchor - position_player
	courier.pose("fall" if state == "failed" or (state == "air" and speed.y > 190) else state,
		time, speed.x, looking, clampf(absf(speed.y) / 740, 0, 1))
	for effect in particles:
		effect.point += effect.velocity * delta
		effect.velocity.y += 85 * delta
		effect.life -= delta
	particles = particles.filter(func(effect): return effect.life > 0.0)
	queue_redraw()
	overlay.queue_redraw()
	if mode == "playtest" and (state == "win" or time > 19):
		finish_test()


func catch_rail(target: Vector2) -> void:
	grip_offset = position_player.x - target.x
	grip_settle = clampf(position_player.y - target.y - 68.0, -6, 6)
	speed = Vector2.ZERO
	next_rail += 1
	test_flags.contact = true
	shake = 3.4
	for index in range(19):
		var angle := TAU * index / 19.0
		particles.append({"point": target, "velocity": Vector2.from_angle(angle) * (35 + index * 6),
			"life": 0.20 + (index % 5) * 0.075})
	if next_rail == RAIL_X.size():
		set_state("win")
		save_time()
		cue("signal")
	else:
		set_state("hang")
		cue("grip")


func text_at(value: String, point: Vector2, size: int, color: Color) -> void:
	overlay.draw_string(font, point, value, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)


func glow(point: Vector2, radius: float, tint: Color) -> void:
	for ring in range(8, 0, -1):
		draw_circle(point, radius * ring / 8.0, Color(tint, 0.017 + (8 - ring) * 0.004), true, -1, true)


func _draw() -> void:
	if mode == "character":
		return
	var viewport := get_viewport_rect().size
	draw_texture_rect(BACKDROP, Rect2(Vector2(0, -20 + fposmod(altitude * 0.04, 19)), viewport + Vector2(0, 20)), false)
	draw_rect(Rect2(Vector2.ZERO, viewport), Color("#10131e", 0.26))
	for layer in range(20):
		var point := Vector2(fposmod(layer * 211.0 + time * (17 + layer % 6), 960),
			fposmod(layer * 131.0 + time * (2 + layer % 5) + altitude * 0.13, 540))
		draw_line(point, point + Vector2(-18 - layer % 6, 3), Color("#a4acbd", 0.10), 1, true)
	var deck_y := FLOOR_Y + altitude
	if deck_y < 580.0:
		draw_rect(Rect2(317, deck_y, 326, 13), Color("#775244"))
		draw_line(Vector2(317, deck_y), Vector2(643, deck_y), Color("#c38755"), 3, true)
		for i in range(6):
			var x := 328.0 + i * 57
			draw_line(Vector2(x, deck_y + 13), Vector2(x - 34, deck_y + 56), Color("#4d3440"), 6, true)
			draw_circle(Vector2(x, deck_y + 7), 2.4, Color("#c19362"))
	for index in range(RAIL_X.size()):
		var anchor := bar(index) + Vector2(0, altitude)
		if anchor.y < -72 or anchor.y > 600:
			continue
		var active := index == next_rail
		var lit := index < next_rail
		var color := TEAL if lit else AMBER if active else Color("#6a6672")
		var point := Vector2(174, anchor.y + 52) if index % 2 == 0 else Vector2(785, anchor.y + 52)
		draw_line(point, anchor, Color("#29323e"), 9, true)
		draw_line(point, anchor, Color("#4f4d5a"), 2, true)
		draw_line(anchor + Vector2(-55, 2), anchor + Vector2(55, 2), Color("#181a23"), 17, true)
		draw_line(anchor + Vector2(-55, 0), anchor + Vector2(55, 0), Color("#51434a"), 12, true)
		draw_line(anchor + Vector2(-53, -2), anchor + Vector2(53, -2), color, 4, true)
		draw_line(anchor + Vector2(-46, 3), anchor + Vector2(46, 3), Color("#22202a"), 2, true)
		for edge in [-56,56]:
			draw_circle(anchor + Vector2(edge, 0), 7.5, Color("#211c25"), true, -1, true)
			draw_circle(anchor + Vector2(edge, 0), 5.6, color, true, -1, true)
			draw_circle(anchor + Vector2(edge, 0), 2.5, Color("#574253"), true, -1, true)
		if active or lit:
			glow(anchor, 72 if active else 42, color)
		if active and (state != "win"):
			var guide := anchor + Vector2(0, -25 + sin(time * 5.1) * 2)
			draw_polyline(PackedVector2Array([guide + Vector2(-7, -5), guide, guide + Vector2(7, -5)]), AMBER, 2, true)
		if index == RAIL_X.size() - 1:
			var lamp := anchor + Vector2(0, -45)
			draw_rect(Rect2(lamp - Vector2(10, 13), Vector2(20, 26)), Color("#3b2a37"))
			draw_circle(lamp, 6 if state == "win" else 3, color)
			if state == "win":
				glow(lamp, 135, TEAL)
	for effect in particles:
		draw_circle(effect.point + Vector2(0, altitude), 1.5 + effect.life, Color(AMBER, effect.life + 0.25))


func draw_overlay() -> void:
	overlay.draw_rect(Rect2(0, 0, 960, 74), Color("#14131e", 0.58))
	text_at("SKYLINE RELAY", Vector2(28, 43), 22, CREAM)
	text_at("TOWER 01", Vector2(29, 62), 11, TEXT_DIM)
	for index in range(RAIL_X.size()):
		var point := Vector2(689 + index * 26, 42)
		overlay.draw_circle(point, 5, TEAL if index < next_rail else AMBER if index == next_rail else Color("#505262"))
	text_at("%02d / %02d" % [next_rail, RAIL_X.size()], Vector2(877, 47), 14, CREAM)
	if show_help and state == "ready":
		overlay.draw_rect(Rect2(287, 98, 386, 100), Color("#101622", 0.84))
		text_at("Bring the tower back online", Vector2(312, 131), 25, CREAM)
		text_at("Hold SPACE to grab the rail. Release to spring.", Vector2(313, 158), 15, AMBER)
		text_at("A / D  Steer     ·     M  Sound     ·     P  Pause", Vector2(313, 181), 13, TEXT_DIM)
	if state == "hang":
		var point := bar(next_rail - 1) + Vector2(0, altitude)
		text_at("RELEASE", point + Vector2(-29, 94), 13, TEAL)
	if state in ["failed", "win"] or paused_game:
		overlay.draw_rect(Rect2(0, 79, 960, 461), Color("#11101b", 0.54))
		overlay.draw_rect(Rect2(264, 176, 432, 156), Color("#171725", 0.98))
		var title := "Beacon online" if state == "win" else "Missed the rail"
		if paused_game:
			title = "Paused"
		text_at(title, Vector2(304, 233), 40, CREAM)
		var instruction := "R  ·  Retry the climb"
		if state == "win":
			instruction = "%.1fs  ·  Best %.1fs     R  Run again" % [run_time, best]
		if paused_game:
			instruction = "P  ·  Return to the tower"
		text_at(instruction, Vector2(307, 277), 18, AMBER)
