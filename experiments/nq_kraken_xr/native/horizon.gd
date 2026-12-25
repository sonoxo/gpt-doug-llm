extends Node3D
const NQ = preload("res://nq.gd")
const World = preload("res://world.gd")
const Feeds = preload("res://telemetry.gd")
const NavMap = preload("res://navmap.gd")
const SAVE_PATH = "user://horizon-progress.json"

var engine = NQ.new()
var terrain = World.new()
var feed = Feeds.new()
var pilot: Node3D
var camera: Camera3D
var xr_origin: XROrigin3D
var xr_camera: XRCamera3D
var left: XRController3D
var right: XRController3D
var xr_hud: Label3D
var vr = false
var view = 0
var orbit = 0.0
var target = 0
var auto_route = false
var paused = false
var toast = "Inspect four fictional science stations, then return to base."
var navmap: Control
var status: Label
var meter: ProgressBar
var mission: Label
var feeds_label: Label
var message: Label
var screen: CanvasLayer
var ui_timer = 0.0
var quality_timer = 0.0
var vr_x_latched = false
var vr_y_latched = false
var advisories: Dictionary = {}
var advisory_requests: Array[HTTPRequest] = []
var advisory: Label
var elapsed_world = 0.0
var run_generation = 0

func _ready() -> void:
	add_child(terrain)
	add_child(feed)
	camera = Camera3D.new()
	camera.fov = 66
	camera.far = 300
	add_child(camera)
	camera.current = true
	setup_xr()
	build_ui()
	load_zone(0,0)
	update_hud()
	if OS.get_cmdline_user_args().has("--self-test"):
		call_deferred("self_test")

func setup_xr() -> void:
	xr_origin = XROrigin3D.new()
	add_child(xr_origin)
	xr_camera = XRCamera3D.new()
	xr_camera.far = 280
	xr_origin.add_child(xr_camera)
	left = XRController3D.new()
	left.tracker = &"left_hand"
	xr_origin.add_child(left)
	right = XRController3D.new()
	right.tracker = &"right_hand"
	xr_origin.add_child(right)
	left.button_pressed.connect(_xr_button.bind(false))
	right.button_pressed.connect(_xr_button.bind(true))
	# Small controller indicators and comfortable head-relative text.
	for c in [left,right]:
		terrain.box(c,Vector3(0.04,0.035,0.15),Vector3(0,0,-0.04),Color("#6bc8bd"),0.5,0.35)
	xr_hud = Label3D.new()
	xr_hud.position = Vector3(0,-0.47,-2.0)
	xr_hud.pixel_size = 0.00088
	xr_hud.font_size = 48
	xr_hud.outline_size = 9
	xr_hud.modulate = Color("#c7f5ed")
	xr_camera.add_child(xr_hud)
	var xr = XRServer.find_interface("OpenXR")
	if xr != null and not OS.get_cmdline_user_args().has("--offline"):
		if xr.is_initialized() or xr.initialize():
			vr = true
			get_viewport().use_xr = true
			xr_camera.current = true
			get_viewport().msaa_3d = Viewport.MSAA_2X
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
			toast = "XR mode active. Station selection uses instant teleport."

func build_ui() -> void:
	screen = CanvasLayer.new()
	add_child(screen)
	var root = Control.new()
	screen.add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var top = PanelContainer.new()
	root.add_child(top)
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.offset_left = 16
	top.offset_top = 14
	top.offset_right = -16
	top.add_theme_stylebox_override("panel",panel_style())
	var bar = HBoxContainer.new()
	top.add_child(bar)
	var brand = Label.new()
	brand.text = "XUNIA  /  KRAKEN HORIZON"
	brand.add_theme_font_size_override("font_size",22)
	brand.add_theme_color_override("font_color",Color("#a7eee2"))
	bar.add_child(brand)
	var spacer = Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(spacer)
	status = Label.new()
	status.add_theme_font_size_override("font_size",15)
	bar.add_child(status)
	var side = PanelContainer.new()
	root.add_child(side)
	side.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	side.offset_left = 16
	side.offset_top = 85
	side.offset_bottom = -16
	side.offset_right = 314
	side.add_theme_stylebox_override("panel",panel_style())
	var scroll = ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	side.add_child(scroll)
	var body = VBoxContainer.new()
	body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation",8)
	scroll.add_child(body)
	mission = Label.new()
	mission.custom_minimum_size = Vector2(260,0)
	mission.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	mission.add_theme_font_size_override("font_size",16)
	body.add_child(mission)
	meter = ProgressBar.new()
	meter.custom_minimum_size = Vector2(250,18)
	body.add_child(meter)
	button(body,"Next region   [1]",func(): load_zone(engine.zone+1,engine.asset))
	button(body,"Change digital twin   [2]",func(): load_zone(engine.zone,engine.asset+1))
	button(body,"Choose next station   [Tab]",next_target)
	button(body,"NQ assisted travel   [N]",toggle_route)
	button(body,"Inspect / recharge   [E]",interact)
	button(body,"Switch camera   [C]",func(): view = posmod(view+1,3))
	button(body,"Save progress",save_game)
	button(body,"Resume checkpoint",load_game)
	button(body,"Refresh public feeds",feed.refresh)
	button(body,"Local model advisory",request_advisory)
	button(body,"Export ontology JSON",export_ontology)
	button(body,"Pause / resume   [P]",toggle_pause)
	var bottom = PanelContainer.new()
	root.add_child(bottom)
	bottom.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.offset_left = 330
	bottom.offset_right = -16
	bottom.offset_top = -138
	bottom.offset_bottom = -12
	bottom.add_theme_stylebox_override("panel",panel_style())
	var foot = VBoxContainer.new()
	bottom.add_child(foot)
	message = Label.new()
	message.add_theme_color_override("font_color",Color("#fbd79e"))
	foot.add_child(message)
	feeds_label = Label.new()
	feeds_label.add_theme_font_size_override("font_size",13)
	foot.add_child(feeds_label)
	advisory = Label.new()
	advisory.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	advisory.clip_text = true
	advisory.add_theme_font_size_override("font_size",12)
	foot.add_child(advisory)
	var hint = Label.new()
	hint.text = "WASD / arrows: travel & orbit    E: interact    N: assisted travel    1 / 2: region / twin    C: view    Tab: destination"
	hint.add_theme_font_size_override("font_size",12)
	foot.add_child(hint)
	var map_panel = PanelContainer.new()
	root.add_child(map_panel)
	map_panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	map_panel.offset_left = -224
	map_panel.offset_right = -16
	map_panel.offset_top = 84
	map_panel.add_theme_stylebox_override("panel",panel_style())
	var map_col = VBoxContainer.new()
	map_panel.add_child(map_col)
	var map_title = Label.new()
	map_title.text = "CL1 / LOCAL SECTOR"
	map_title.add_theme_font_size_override("font_size",13)
	map_col.add_child(map_title)
	navmap = NavMap.new()
	map_col.add_child(navmap)
	screen.visible = not vr

func panel_style() -> StyleBoxFlat:
	var p = StyleBoxFlat.new()
	p.bg_color = Color(0.034,0.067,0.08,0.89)
	p.border_color = Color("#436369")
	p.set_border_width_all(1)
	p.content_margin_left = 13
	p.content_margin_right = 13
	p.content_margin_top = 10
	p.content_margin_bottom = 10
	return p

func button(parent: Node,words: String,action: Callable) -> void:
	var b = Button.new()
	b.text = words
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size = Vector2(260,30)
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size",14)
	b.pressed.connect(action)
	parent.add_child(b)

func load_zone(zone: int,asset: int) -> void:
	run_generation += 1
	engine.reset(zone,asset)
	terrain.setup(NQ.ZONES[engine.zone],engine.zone,NQ.STATIONS)
	if is_instance_valid(pilot):
		remove_child(pilot)
		pilot.queue_free()
	pilot = terrain.make_robot(engine.asset,NQ.ASSETS[engine.asset].color)
	add_child(pilot)
	pilot.position = Vector3.ZERO
	target = 0
	auto_route = false
	paused = false
	toast = NQ.ZONES[engine.zone].task
	if vr:
		look_from_station()
	update_hud()
	update_camera(1)

func target_position() -> Vector3:
	return NQ.STATIONS[target] if target < NQ.STATIONS.size() else Vector3.ZERO

func next_target() -> void:
	target = posmod(target+1,NQ.STATIONS.size()+1)
	toast = "Destination: %s" % ("Base" if target == NQ.STATIONS.size() else "Science station %02d" % (target+1))
	if vr:
		vr_teleport()

func toggle_route() -> void:
	if vr:
		vr_teleport()
		return
	if engine.finished:
		toast = "Scenario complete — choose another region"
		return
	auto_route = not auto_route
	toast = "Bounded NQ assisted travel active" if auto_route else "Assisted travel paused"

func interact() -> void:
	if paused:
		toast = "Resume before inspecting"
		return
	toast = engine.interact(pilot.position)
	save_game(false)

func toggle_pause() -> void:
	paused = not paused
	auto_route = false
	toast = "Simulation paused" if paused else "Simulation resumed"

func _unhandled_key_input(event: InputEvent) -> void:
	if vr or not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.keycode:
		KEY_1: load_zone(engine.zone+1,engine.asset)
		KEY_2: load_zone(engine.zone,engine.asset+1)
		KEY_TAB: next_target()
		KEY_N: toggle_route()
		KEY_E: interact()
		KEY_C: view = posmod(view+1,3)
		KEY_P: toggle_pause()
		KEY_ESCAPE: toggle_pause()

func _xr_button(name: StringName,is_right: bool) -> void:
	if not vr:
		return
	match name:
		&"trigger_click":
			if is_right:
				interact()
			else:
				vr_teleport()
		&"grip_click":
			if is_right:
				next_target()
			else:
				toggle_pause()
		&"ax_button":
			if is_right:
				load_zone(engine.zone,engine.asset+1)
			else:
				load_zone(engine.zone+1,engine.asset)
		&"by_button":
			target = NQ.STATIONS.size()
			vr_teleport()

func vr_teleport() -> void:
	# Comfortable discrete virtual movement; never drives a physical device.
	if paused or engine.finished:
		return
	var goal = target_position()
	var distance = pilot.position.distance_to(goal)
	if engine.choose_candidate(distance).speed <= 0 and goal != Vector3.ZERO:
		toast = "Reserve insufficient; select base"
		return
	pilot.position = goal
	engine.advance(0.1,distance)
	look_from_station()
	toast = "Arrived. Right trigger inspects/recharges."

func look_from_station() -> void:
	# A viewing area behind the simulated twin; head motion remains real tracking.
	var pos = pilot.position
	xr_origin.position = pos+Vector3(0,0.0,7)
	xr_origin.rotation.y = 0

func _process(delta: float) -> void:
	if not is_instance_valid(pilot):
		return
	elapsed_world += delta
	if not paused and not engine.finished:
		if not vr:
			var vec = Vector3.ZERO
			if Input.is_physical_key_pressed(KEY_W):
				vec.z -= 1
			if Input.is_physical_key_pressed(KEY_S):
				vec.z += 1
			if Input.is_physical_key_pressed(KEY_A):
				vec.x -= 1
			if Input.is_physical_key_pressed(KEY_D):
				vec.x += 1
			if Input.is_physical_key_pressed(KEY_LEFT):
				orbit += delta*1.3
			if Input.is_physical_key_pressed(KEY_RIGHT):
				orbit -= delta*1.3
			if vec.length_squared() > 0:
				auto_route = false
				vec = vec.normalized().rotated(Vector3.UP,orbit)
			var speed: float = NQ.ASSETS[engine.asset].speed
			if auto_route:
				var diff = target_position()-pilot.position
				if diff.length() < 1.2:
					auto_route = false
					toast = "Arrived. Press E to inspect."
				else:
					var candidate = engine.choose_candidate(diff.length())
					speed = candidate.speed
					if speed <= 0 and target == NQ.STATIONS.size():
						speed = 2.0 # simulated reserve return, no physical control
					elif speed <= 0:
						auto_route = false
						toast = "Reserve insufficient; return to base."
					vec = diff.normalized()
			if engine.energy <= 0:
				speed = 2.0 if auto_route and target == NQ.STATIONS.size() else 0
			var before = pilot.position
			pilot.position += vec*speed*minf(delta,0.1)
			pilot.position.x = clampf(pilot.position.x,-49,49)
			pilot.position.z = clampf(pilot.position.z,-49,49)
			if vec.length_squared() > 0:
				pilot.rotation.y = lerp_angle(pilot.rotation.y,atan2(-vec.x,-vec.z),minf(delta*9,1))
			engine.advance(delta,before.distance_to(pilot.position))
		else:
			engine.advance(delta,0)
			var x = right.get_vector2(&"primary").x
			var y = left.get_vector2(&"primary").y
			if absf(x)>0.7 and not vr_x_latched:
				xr_origin.rotate_y(-signf(x)*PI/6)
				vr_x_latched = true
			elif absf(x)<0.3:
				vr_x_latched = false
			if absf(y)>0.7 and not vr_y_latched:
				next_target()
				vr_y_latched = true
			elif absf(y)<0.3:
				vr_y_latched = false
	terrain.update_world(elapsed_world,engine.completed,engine.quality)
	update_camera(delta)
	ui_timer += delta
	if ui_timer > 0.25:
		ui_timer = 0
		update_hud()
	quality_timer += delta
	if quality_timer > 1.5:
		quality_timer = 0
		if DisplayServer.get_name() != "headless":
			engine.adapt(Engine.get_frames_per_second())

func update_camera(delta: float) -> void:
	if vr or not is_instance_valid(pilot):
		return
	var offset = Vector3(0,8.5,15)
	if view == 1:
		offset = Vector3(0,4.4,7.5)
	elif view == 2:
		offset = Vector3(0,40,23)
	var aim = pilot.position + Vector3(0,1.4,0)
	var desired = aim + offset.rotated(Vector3.UP,orbit)
	camera.position = camera.position.lerp(desired,minf(delta*5,1))
	if camera.position.distance_to(aim) > 0.1:
		camera.look_at(aim)

func update_hud() -> void:
	if status == null:
		return
	status.text = "%s · %s · %.0f FPS" % ["OPENXR" if vr else "DESKTOP",NQ.ZONES[engine.zone].code,Engine.get_frames_per_second()]
	var dest = "BASE" if target == NQ.STATIONS.size() else "STATION %02d" % (target+1)
	var distance = pilot.position.distance_to(target_position()) if is_instance_valid(pilot) else 0.0
	mission.text = "%s\n%s\n\nStations inspected  %d/4\nScore %d · completed runs %d\nDestination %s · %.1fm" % [NQ.ZONES[engine.zone].name,NQ.ASSETS[engine.asset].name,engine.completed.size(),engine.score,engine.wins,dest,distance]
	meter.value = engine.energy
	if is_instance_valid(pilot) and navmap != null:
		navmap.refresh(pilot.position,pilot.rotation.y,target,engine.completed)
	message.text = toast
	feeds_label.text = feed.display() + "  |  Public science data; not live asset tracking."
	xr_hud.text = "%s / %s\n%d/4  ENERGY %.0f%%  %s\n%s\nL stick: next destination · R stick: snap turn\nRight trigger: inspect · Left trigger: teleport\nA/X: twin/region · B/Y: return · grip: pause/next\n%s" % [NQ.ZONES[engine.zone].name,NQ.ASSETS[engine.asset].name,engine.completed.size(),engine.energy,dest,toast,feed.display()]

func save_game(notify: bool = true) -> void:
	var data = engine.snapshot()
	data.pos = [pilot.position.x,pilot.position.y,pilot.position.z]
	data.target = target
	var f = FileAccess.open(SAVE_PATH,FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(data))
		if notify:
			toast = "Local checkpoint saved"
	elif notify:
		toast = "Checkpoint unavailable"

func load_game() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		toast = "No saved checkpoint"
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if not data is Dictionary or data.get("schema") != 1:
		toast = "Invalid checkpoint"
		return
	var zone = int(data.get("zone",0))
	var asset = int(data.get("asset",0))
	var energy = float(data.get("energy",100))
	var saved_pos = data.get("pos",[])
	if zone < 0 or zone >= NQ.ZONES.size() or asset < 0 or asset >= NQ.ASSETS.size() or not saved_pos is Array or saved_pos.size()!=3:
		toast = "Invalid checkpoint values"
		return
	load_zone(zone,asset)
	for i in data.get("completed",[]):
		if int(i)>=0 and int(i)<4 and not int(i) in engine.completed:
			engine.completed.append(int(i))
	engine.energy = clampf(energy,0,100)
	engine.score = engine.completed.size()*250
	engine.wins = maxi(0,int(data.get("wins",0)))
	engine.finished = engine.completed.size()==4 and data.get("finished",false)==true
	if engine.finished:
		engine.score += 500
	pilot.position = Vector3(clampf(float(saved_pos[0]),-49,49),0,clampf(float(saved_pos[2]),-49,49))
	target = clampi(int(data.get("target",0)),0,4)
	if vr:
		look_from_station()
	toast = "Checkpoint loaded"

func export_ontology() -> void:
	var data = engine.snapshot()
	data.public_sources = feed.snapshot()
	var path = "user://horizon-ontology.json"
	var f = FileAccess.open(path,FileAccess.WRITE)
	if not f:
		toast = "Export unavailable"
		return
	f.store_string(JSON.stringify(data,"  "))
	toast = "Ontology JSON saved: "+ProjectSettings.globalize_path(path)

func request_advisory() -> void:
	if OS.has_feature("android") or vr:
		toast = "Local model advisory available on desktop only"
		return
	if advisory_requests.size() > 0:
		toast = "Local model requests already running"
		return
	advisories.clear()
	advisory.text = "Optional local Ollama advisory: requesting two models..."
	var gen = run_generation
	for model in ["qwen2.5:1.5b","gpt-xunia-brain:latest"]:
		var req = HTTPRequest.new()
		req.timeout = 25
		req.max_redirects = 0
		req.body_size_limit = 65536
		add_child(req)
		advisory_requests.append(req)
		req.request_completed.connect(advisory_done.bind(model,req,gen))
		var prompt = "You are reviewing a fictional civilian robotics game. Give one brief tip for conserving simulated battery, with no commands or real-world actions. Battery %.0f percent, inspected %d/4." % [engine.energy,engine.completed.size()]
		var body = JSON.stringify({"model":model,"prompt":prompt,"stream":false,"options":{"num_predict":48,"temperature":0.2}})
		if req.request("http://127.0.0.1:11434/api/generate",["Content-Type: application/json"],HTTPClient.METHOD_POST,body) != OK:
			advisory_done(-1,0,PackedStringArray(),PackedByteArray(),model,req,gen)

func advisory_done(result: int,code: int,_headers: PackedStringArray,body: PackedByteArray,model: String,req: HTTPRequest,gen: int) -> void:
	advisory_requests.erase(req)
	req.queue_free()
	if gen != run_generation:
		return
	var value = "Unavailable (local model not confirmed)"
	if result == HTTPRequest.RESULT_SUCCESS and code == 200:
		var obj = JSON.parse_string(body.get_string_from_utf8())
		if obj is Dictionary and obj.get("response") is String:
			value = str(obj.response).strip_edges().replace("\n"," ").left(160)
	advisories[model] = value
	var lines = PackedStringArray()
	for key in advisories:
		lines.append("%s: %s" % [key,advisories[key]])
	advisory.text = "READ-ONLY ADVICE · "+" / ".join(lines)

func self_test() -> void:
	assert(terrain.station_lamps.size()==4)
	assert(terrain.drones.size()==3)
	assert(engine.choose_candidate(20).speed>0)
	for z in NQ.ZONES.size():
		for a in NQ.ASSETS.size():
			load_zone(z,a)
			assert(pilot.get_child_count()>10)
			assert(terrain.station_lamps.size()==4)
			for p in NQ.STATIONS:
				pilot.position = p
				assert(engine.interact(p).contains("verified"))
				assert(engine.interact(p)=="Already inspected")
			pilot.position = Vector3.ZERO
			assert(engine.interact(pilot.position).contains("complete"))
			assert(engine.score==1500)
			assert(engine.snapshot().nodes.size()==7)
	assert(feed.normalize("NASA EONET",{"events":[{}]})=="1 listed open events (max 100)")
	assert(feed.normalize("NOAA Kp",[["time","kp"],["2026-01-01 12:00:00","4.3"]]).contains("4.3"))
	assert(feed.normalize("NOAA Kp",[[],["x",99]])=="")
	for i in 3:
		engine.adapt(20)
	assert(engine.quality==1)
	print("PASS: all 12 zone/twin combinations; 48 unique inspections; duplicate rejection; scenario completion; source normalization; adaptive detail; ontology")
	get_tree().quit()
