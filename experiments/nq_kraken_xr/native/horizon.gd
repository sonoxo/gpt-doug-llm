extends Node3D
const NQ = preload("res://nq.gd")
const World = preload("res://world.gd")
const Feeds = preload("res://telemetry.gd")
const NavMap = preload("res://navmap.gd")
const Civilization = preload("res://civilization.gd")
const SuperReality = preload("res://super_reality.gd")
const IoT = preload("res://iot.gd")
const Resilience = preload("res://resilience.gd")
const HistoryChart = preload("res://history_chart.gd")
const RPG = preload("res://adventure.gd")
const RPGScene = preload("res://adventure_scene.gd")
const Defense = preload("res://defense_lab.gd")
const VRField = preload("res://vr_field.gd")
const Swarm = preload("res://relief_swarm.gd")
const Motion = preload("res://motion.gd")
const SAVE_PATH = "user://super-reality-adventure-progress.json"
const PRE_RPG_SAVE_PATH = "user://super-reality-progress.json"
const LEGACY_SAVE_PATH = "user://horizon-progress.json"

var engine = NQ.new()
var terrain = World.new()
var feed = Feeds.new()
var feed_page = 0
var catalog_page = -1
var civ = Civilization.new()
var reality = SuperReality.new()
var adventure = RPG.new()
var adventure_scene: Node3D
var adventure_panel: Label
var rpg_view = false
var defense = Defense.new()
var defense_view = false
var defense_dialog: AcceptDialog
var defense_text: Label
var defense_choices: Array[Button] = []
var iot = IoT.new()
var lab = Resilience.new()
var lab_view = false
var lab_metric = 0
var lab_horizon = 1
var lab_region = 0
var lab_policy = 0
var lab_dialog: AcceptDialog
var lab_chart: Control
var lab_results: Label
var lab_rendered_journal: Array = []
var lab_choices: Array[OptionButton] = []
var iot_view = false
var iot_timer = 0.0
var iot_panel: Label
var iot_dialog: AcceptDialog
var iot_details: TextEdit
var civ_panel: Label
var civ_view = false
var civ_root: Node3D
var catalog_dialog: AcceptDialog
var catalog_results: TextEdit
var catalog_search: LineEdit
var pilot: Node3D
var camera: Camera3D
var xr_origin: XROrigin3D
var xr_camera: XRCamera3D
var left: XRController3D
var right: XRController3D
var xr_hud: Label3D
var vr = false
var field_mode = false
var field_blocks: Array[AABB] = []
var motion = Motion.new()
var blocked_seconds = 0.0
var civic_agents: Array[Node3D] = []
var field_marker: MeshInstance3D
var field_beam: MeshInstance3D
var field_timer = 0.0
var swarm = Swarm.new()
var swarm_view = false
var swarm_panel: Label
var view = 0
var orbit = 0.0
var target = 0
var auto_route = false
var paused = false
var toast = "Explore the sector, recover supplies and help your guild."
var navmap: Control
var status: Label
var meter: ProgressBar
var mission: Label
var feeds_label: Label
var message: Label
var screen: CanvasLayer
var hud_visible = true
var ui_timer = 0.0
var quality_timer = 0.0
var vr_x_latched = false
var vr_y_latched = false
var advisories: Dictionary = {}
var advisory_requests: Array[HTTPRequest] = []
var advisory: Label
var elapsed_world = 0.0
var run_generation = 0

var park

func toggle_park():
	if park == null:
		park = preload("res://starfall.gd").new()
		add_child(park)
		park.build(self)
	park.toggle()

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
	elif OS.get_cmdline_user_args().has("--starfall"):
		toggle_park()
	elif FileAccess.file_exists(SAVE_PATH) or FileAccess.file_exists(PRE_RPG_SAVE_PATH) or FileAccess.file_exists(LEGACY_SAVE_PATH):
		load_game()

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
	var ring = TorusMesh.new()
	ring.inner_radius = 0.26
	ring.outer_radius = 0.38
	ring.rings = 16
	ring.ring_segments = 8
	field_marker = terrain.mesh(self,ring,Vector3.ZERO,Color("#a6ffc7"),0.0,0.8)
	field_marker.visible = false
	field_beam = terrain.box(left,Vector3(0.008,0.008,1),Vector3.ZERO,Color("#b4fbd5"),0.0,0.75)
	field_beam.visible = false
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
	brand.text = "XUNIA  /  SUPER REALITY"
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
	button(body,"Choose destination   [Tab]",next_target)
	button(body,"NQ assisted travel   [N]",toggle_route)
	button(body,"Interact / collect   [E]",interact)
	button(body,"Switch camera   [C]",func(): view = posmod(view+1,4))
	adventure_panel = Label.new()
	adventure_panel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	adventure_panel.custom_minimum_size = Vector2(260,0)
	adventure_panel.add_theme_color_override("font_color",Color("#eac989"))
	body.add_child(adventure_panel)
	button(body,"RPG / Next quest destination [G]",quest_destination)
	button(body,"RPG / Workshop destination [B]",workshop_destination)
	button(body,"Save progress",save_game)
	button(body,"Resume checkpoint",load_game)
	button(body,"Refresh public feeds",feed.refresh)
	button(body,"Next feed page",cycle_feed)
	button(body,"SKYDIVE / Browse data catalog",open_catalog)
	civ_panel = Label.new()
	civ_panel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	civ_panel.custom_minimum_size = Vector2(260,0)
	body.add_child(civ_panel)
	button(body,"CIV / Next policy [J]",cycle_policy)
	button(body,"CIV / Advance day [K]",advance_civ)
	button(body,"CIV / Adopt NQ suggestion [L]",choose_recommended)
	iot_panel = Label.new()
	iot_panel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.add_child(iot_panel)
	button(body,"IoT / Inspect local sensor file [I]",open_iot)
	button(body,"Toggle local read-only sensor file",toggle_iot_import)
	button(body,"NQ / Resilience lab [H]",open_lab)
	button(body,"Glass Onion / Defense training [T]",open_defense)
	swarm_panel = Label.new()
	swarm_panel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	swarm_panel.custom_minimum_size = Vector2(260,0)
	swarm_panel.add_theme_color_override("font_color",Color("#9fefc2"))
	body.add_child(swarm_panel)
	button(body,"SWARM / Change plan [U]",swarm_profile)
	button(body,"SWARM / Dispatch or verify [M]",swarm_action)
	button(body,"SWARM / Cancel trip [Z]",swarm_cancel)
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
	message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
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
	hint.text = "WASD / arrows: travel & orbit    E: interact    G: quest    B: workshop    N: assisted travel    1 / 2: region / twin    C: view    F1: HUD"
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
	catalog_dialog = AcceptDialog.new()
	catalog_dialog.title = "SKYDIVE / Public data directory"
	catalog_dialog.min_size = Vector2i(650,500)
	root.add_child(catalog_dialog)
	var directory = VBoxContainer.new()
	directory.custom_minimum_size = Vector2(620,460)
	catalog_dialog.add_child(directory)
	var note = Label.new()
	note.text = "Search portals and access notes. Only aggregate adapters are fetched automatically."
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	directory.add_child(note)
	catalog_search = LineEdit.new()
	catalog_search.placeholder_text = "Search name, topic, access or domain..."
	directory.add_child(catalog_search)
	catalog_results = TextEdit.new()
	catalog_results.editable = false
	catalog_results.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	catalog_results.size_flags_vertical = Control.SIZE_EXPAND_FILL
	directory.add_child(catalog_results)
	catalog_search.text_changed.connect(filter_catalog)
	iot_dialog = AcceptDialog.new()
	iot_dialog.title = "XUNIA / IoT · local file adapter"
	iot_dialog.min_size = Vector2i(580,390)
	root.add_child(iot_dialog)
	var iot_body = VBoxContainer.new()
	iot_body.custom_minimum_size = Vector2(550,350)
	iot_dialog.add_child(iot_body)
	var iot_path = Label.new()
	iot_path.text = "Optional user-owned sensor readings. Never controls devices.
File: "+ProjectSettings.globalize_path(IoT.LOCAL_PATH)
	iot_path.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	iot_body.add_child(iot_path)
	button(iot_body,"Enable / disable file polling",toggle_iot_import)
	iot_details = TextEdit.new()
	iot_details.editable = false
	iot_details.size_flags_vertical = Control.SIZE_EXPAND_FILL
	iot_body.add_child(iot_details)
	lab_dialog = AcceptDialog.new()
	lab_dialog.title = "XUNIA / NQ resilience lab"
	lab_dialog.min_size = Vector2i(655,455)
	root.add_child(lab_dialog)
	var lab_body = VBoxContainer.new()
	lab_body.custom_minimum_size = Vector2(625,410)
	lab_dialog.add_child(lab_body)
	var lab_note = Label.new()
	lab_note.text = "SIMULATED only · History (green) / what-if (amber). No changes applied."
	lab_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lab_body.add_child(lab_note)
	var selectors = HBoxContainer.new()
	lab_body.add_child(selectors)
	for entries in [Civilization.NAMES,IoT.CAPTIONS,["1 day","7 days","14 days","30 days"],Civilization.POLICIES]:
		var choice = OptionButton.new()
		choice.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		for entry in entries:
			choice.add_item(entry)
		selectors.add_child(choice)
		lab_choices.append(choice)
	for choice in lab_choices:
		choice.item_selected.connect(update_lab_selection)
	lab_chart = HistoryChart.new()
	lab_chart.size_flags_vertical = Control.SIZE_EXPAND_FILL
	lab_body.add_child(lab_chart)
	lab_results = Label.new()
	lab_results.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lab_body.add_child(lab_results)
	defense_dialog = AcceptDialog.new()
	defense_dialog.title = "GLASS ONION / Historical reference training"
	defense_dialog.min_size = Vector2i(700,440)
	root.add_child(defense_dialog)
	var defense_body = VBoxContainer.new()
	defense_body.custom_minimum_size = Vector2(660,390)
	defense_dialog.add_child(defense_body)
	defense_text = Label.new()
	defense_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	defense_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	defense_body.add_child(defense_text)
	for i in 3:
		var response = Button.new()
		response.pressed.connect(defense_answer.bind(i))
		defense_body.add_child(response)
		defense_choices.append(response)
	var navigation = HBoxContainer.new()
	defense_body.add_child(navigation)
	button(navigation,"Previous case",func(): defense_move(-1))
	button(navigation,"Next case",func(): defense_move(1))
	screen.visible = not vr

func open_defense() -> void:
	swarm_view = false
	rpg_view = false
	lab_view = false
	iot_view = false
	civ_view = false
	catalog_page = -1
	defense_view = true
	refresh_defense()
	if not vr:
		defense_dialog.popup_centered()

func refresh_defense() -> void:
	defense_text.text = defense.summary(false)+"\nHistorical names and dates only. Synthetic incidents. No system access."
	var options = defense.options(defense.case_index)
	for i in 3:
		defense_choices[i].text = "%d. %s" % [i+1,options[i]]

func defense_move(step: int) -> void:
	defense.choose_case(step)
	refresh_defense()

func defense_answer(choice: int, persist: bool = true) -> void:
	defense.selected = choice
	if defense.submit(defense.case_index,choice) and persist:
		save_game(false)
	refresh_defense()

func open_catalog() -> void:
	swarm_view = false
	defense_view = false
	if vr:
		cycle_catalog()
		return
	filter_catalog(catalog_search.text)
	catalog_dialog.popup_centered()

func filter_catalog(query: String) -> void:
	var matches: Array = Feeds.Catalog.search(query)
	var output = PackedStringArray(["%d matching portals · catalog only entries are NOT connected." % matches.size(),""])
	for entry in matches:
		var state = feed.state_of(entry.name) if feed.sources.has(entry.name) else "CATALOG ONLY"
		output.append("%s | %s | %s" % [entry.name,entry.category,state])
		output.append("%s | Access: %s | Dataset terms vary." % [entry.portal,entry.access])
		if feed.sources.has(entry.name):
			output.append("  "+str(feed.sources[entry.name].value))
		output.append("")
	catalog_results.text = "\n".join(output)

func open_lab() -> void:
	swarm_view = false
	defense_view = false
	rpg_view = false
	lab_view = true
	iot_view = false
	civ_view = false
	catalog_page = -1
	lab_region = engine.zone
	lab_policy = civ.policy
	if not vr:
		lab_choices[0].select(lab_region)
		lab_choices[1].select(lab_metric)
		lab_choices[2].select(lab_horizon)
		lab_choices[3].select(lab_policy)
		refresh_lab()
		lab_dialog.popup_centered()

func update_lab_selection(_index: int) -> void:
	lab_region = lab_choices[0].selected
	lab_metric = lab_choices[1].selected
	lab_horizon = lab_choices[2].selected
	lab_policy = lab_choices[3].selected
	refresh_lab()

func refresh_lab() -> void:
	lab_rendered_journal = civ.checkpoint().journal
	var options = lab.previews(civ,Resilience.HORIZONS[lab_horizon])
	if options.is_empty():
		lab_results.text = "History unavailable"
		lab_chart.refresh([],[],0)
		return
	var t = lab.trend(lab_region,lab_metric)
	var chosen = options[lab_policy]
	var best = lab.best(options)
	lab_chart.refresh(lab.history[lab_region][lab_metric],chosen.series[lab_region][lab_metric],civ.day)
	var lines = PackedStringArray(["%s / %s  ·  current %d  ·  %s  ·  %d-day change %+d" % [Civilization.NAMES[lab_region],IoT.CAPTIONS[lab_metric],t.current,t.state,t.days,t.change],"Read-only preview · %d simulated days · score = 70%% mean + 30%% weakest index" % chosen.steps])
	if best<0:
		lines.append("180-day simulation horizon reached. History is still available.")
	else:
		for candidate in options:
			lines.append("%s%s: %.1f | mean %.1f | weakest %d%s" % ["★ " if candidate.policy==best else "",Civilization.POLICIES[candidate.policy],candidate.score,candidate.average,candidate.weakest,"  (selected preview)" if candidate.policy==lab_policy else ""])
	lab_results.text = "\n".join(lines)

func cycle_lab_metric() -> void:
	lab_metric = posmod(lab_metric+1,IoT.SERVICES.size())

func cycle_lab_horizon() -> void:
	lab_horizon = posmod(lab_horizon+1,Resilience.HORIZONS.size())

func open_iot() -> void:
	swarm_view = false
	defense_view = false
	rpg_view = false
	lab_view = false
	iot_view = true
	civ_view = false
	catalog_page = -1
	if not vr:
		iot_details.text = iot.summary(civ,engine.zone)+"\n\n"+iot.local_summary()
		iot_dialog.popup_centered()

func toggle_iot_import() -> void:
	# No file is read until the player explicitly enables desktop polling.
	if OS.has_feature("android") or vr or OS.get_cmdline_user_args().has("--self-test"):
		toast = "Local sensor file import is desktop-only"
		return
	iot.set_enabled(not iot.enabled)
	iot.refresh()
	toast = "Local sensor file "+("enabled (read-only)" if iot.enabled else "disabled")

func cycle_left_page() -> void:
	if civ_view:
		civ_view = false
		iot_view = true
		catalog_page = -1
	elif iot_view:
		iot_view = false
		lab_view = true
		catalog_page = -1
	elif lab_view:
		lab_view = false
		rpg_view = true
	elif rpg_view:
		rpg_view = false
		defense_view = true
	elif defense_view:
		defense_view = false
		swarm_view = true
	elif swarm_view:
		swarm_view = false
		cycle_catalog()
	elif catalog_page == -1:
		civ_view = true
	else:
		cycle_catalog()

func cycle_policy() -> void:
	swarm_view = false
	defense_view = false
	rpg_view = false
	lab_view = false
	iot_view = false
	civ.policy = posmod(civ.policy+1,Civilization.POLICIES.size())
	civ_view = true

func choose_recommended() -> void:
	swarm_view = false
	defense_view = false
	rpg_view = false
	lab_view = false
	iot_view = false
	civ.policy = int(civ.recommend().policy)
	civ_view = true
	toast = "Suggested policy selected. Advance day to apply."

func advance_civ() -> void:
	swarm_view = false
	defense_view = false
	rpg_view = false
	lab_view = false
	iot_view = false
	civ_view = true
	if civ.advance(civ.policy):
		toast = "Civilization: simulated day %d" % civ.day
		render_settlement()
		save_game(false)
	else:
		toast = "Simulation horizon reached"

func render_settlement() -> void:
	if not is_instance_valid(terrain.zone_root):
		return
	if is_instance_valid(civ_root):
		civ_root.get_parent().remove_child(civ_root)
		civ_root.queue_free()
	civic_agents.clear()
	civ_root = Node3D.new()
	terrain.zone_root.add_child(civ_root)
	civ_root.position = Vector3(14,0,-21)
	var city: Dictionary = civ.settlements[engine.zone]
	terrain.box(civ_root,Vector3(16,0.22,15),Vector3(0,0.1,0),Color("#273d40"),0.4)
	for i in int(city.buildings):
		var x = float(i%4)*3.5-5.25
		var z = float(floori(float(i)/4.0))*3.8-4
		var h = 2.5+float(i%3)*0.9
		terrain.box(civ_root,Vector3(2.4,h,2.6),Vector3(x,h/2+0.2,z),Color("#688c91"),0.5)
		terrain.box(civ_root,Vector3(1.7,0.35,0.05),Vector3(x,h*0.7,z+1.32),Color("#86e8c2"),0,0.7)
	# Original civic districts grow with the player's verified research.
	var research = reality.regional_count(engine.zone)
	var sensor_rows = iot.readings(civ,engine.zone)
	terrain.box(civ_root,Vector3(21,0.18,6),Vector3(0,0.1,10),Color("#21343b"))
	for i in 4:
		var x = -7.5+5.0*i
		var active = research>=3*(i+1)
		var tone = Color("#77e8c1") if active else Color("#52626a")
		terrain.cylinder(civ_root,1.9,0.4,Vector3(x,0.3,10),tone,0.3,0.12 if active else 0)
		if i==0:
			terrain.cylinder(civ_root,0.45,2.6,Vector3(x,1.6,10),Color("#8297a0"),0.6)
			terrain.sphere(civ_root,1.05,Vector3(x,3.0,10),tone,0.3)
		elif i==1:
			var solar = terrain.box(civ_root,Vector3(3.25,0.15,2.0),Vector3(x,1.65,10),tone,0.5)
			solar.rotation_degrees.x = -25
			terrain.cylinder(civ_root,0.25,1.5,Vector3(x,0.85,10),Color("#65757d"))
		elif i==2:
			terrain.sphere(civ_root,1.6,Vector3(x,1.2,10),tone,0.2)
		else:
			terrain.cylinder(civ_root,1.1,2.2,Vector3(x,1.4,10),Color("#8096a0"),0.3)
			terrain.sphere(civ_root,0.85,Vector3(x,2.7,10),tone,0.5)
		terrain.label_at(civ_root,["WATER","SOLAR","BIOSPHERE","ACADEMY"][i]+" / "+("ONLINE" if active else "PLANNED"),Vector3(x,0.9,12.1),tone,0.006)
		var row: Dictionary = sensor_rows[i]
		var indicator = Color("#73edba") if row.state=="NOMINAL" else (Color("#ffc575") if row.state=="WATCH" else Color("#ff827e"))
		terrain.cylinder(civ_root,0.12,2.7,Vector3(x+1.6,1.45,12.3),Color("#8297a0"),0.4)
		terrain.sphere(civ_root,0.19,Vector3(x+1.6,2.9,12.3),indicator,0,0.9)
		terrain.label_at(civ_root,"SIM IoT %02d / %s" % [row.value,row.state],Vector3(x,3.8,12.3),indicator,0.007)
	var ring = TorusMesh.new()
	ring.inner_radius = 3.4
	ring.outer_radius = 3.65
	ring.rings = 24
	ring.ring_segments = 12
	var gateway = terrain.mesh(civ_root,ring,Vector3(0,8.8,-5),Color("#7af2d3") if research==12 else Color("#536f83"),0.5,0.7 if research==12 else 0.05)
	gateway.rotation_degrees.x = 90
	terrain.label_at(civ_root,"%s · POP %d" % [city.name,city.population],Vector3(0,6.6,0),Color("#b4ffe1"),0.011)
	terrain.label_at(civ_root,"RESEARCH GATE / %02d/12" % research,Vector3(0,12.8,-5),Color("#a5e5df"),0.012)
	# Representative civilian service agents, strictly virtual, bounded draw count.
	var metrics = civ.civic_metrics(city)
	for i in mini(8,maxi(2,int(metrics.employment)/6)):
		var worker = Node3D.new()
		worker.add_to_group("civic_dynamic")
		civ_root.add_child(worker)
		terrain.box(worker,Vector3(0.42,0.7,0.32),Vector3(0,0.85,0),Color("#b5b9bf"),0.55)
		terrain.sphere(worker,0.22,Vector3(0,1.39,0),Color("#76cfc2"),0.2,0.35)
		for side in [-1.0,1.0]:
			terrain.box(worker,Vector3(0.17,0.48,0.22),Vector3(side*0.13,0.24,0),Color("#526b77"),0.4)
		civic_agents.append(worker)
	# Deterministic simulated light cycle, never tied to real location or time.
	var phase = float(civ.day%4)/4.0*TAU
	terrain.light.light_energy = 0.85+0.35*cos(phase)
	terrain.light.rotation_degrees = Vector3(-42-15*sin(phase),-28+30*sin(phase),0)
	rebuild_field_blocks()

func cycle_feed() -> void:
	swarm_view = false
	defense_view = false
	rpg_view = false
	lab_view = false
	iot_view = false
	civ_view = false
	catalog_page = -1
	feed_page = posmod(feed_page+1,ceili(float(feed.sources.size())/2.0))

func cycle_catalog() -> void:
	swarm_view = false
	defense_view = false
	rpg_view = false
	lab_view = false
	iot_view = false
	civ_view = false
	var pages: Array = Feeds.Catalog.pages()
	catalog_page += 1
	if catalog_page >= pages.size():
		catalog_page = -1
		civ_view = true

func directory_hud() -> String:
	if swarm_view:
		return swarm.summary(engine.zone)+"\nL grip plan · R grip cancel · R trigger dispatch/verify"
	if defense_view:
		return defense.summary()+"\nL grip next case · R grip select · R trigger submit"
	if rpg_view:
		return adventure.summary(engine.zone,reality.discoveries.size())+"\n"+adventure.workshop_text()
	if lab_view:
		return lab.summary(civ,engine.zone,lab_metric,Resilience.HORIZONS[lab_horizon])
	if iot_view:
		return iot.summary(civ,engine.zone)
	if civ_view:
		return civ.summary(engine.zone)+"\n"+reality.summary(engine.zone)
	if catalog_page < 0:
		return "SKYDIVE · feeds %d/%d · %d portals\n%s" % [feed_page+1,ceili(float(feed.sources.size())/2.0),Feeds.Catalog.ENTRIES.size(),feed.display(feed_page)]
	var pages: Array = Feeds.Catalog.pages()
	var pg: Array = pages[catalog_page]
	return "DIRECTORY %d/%d · %s\n%s" % [catalog_page+1,pages.size(),pg[0],"\n".join(pg[1])]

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
	swarm.cancel()
	field_mode = false
	run_generation += 1
	motion.reset()
	blocked_seconds = 0.0
	engine.reset(zone,asset)
	apply_gear()
	terrain.setup(NQ.ZONES[engine.zone],engine.zone,NQ.STATIONS)
	render_settlement()
	adventure_scene = RPGScene.new()
	terrain.zone_root.add_child(adventure_scene)
	adventure_scene.build(terrain,adventure,engine.zone)
	rebuild_field_blocks()
	if is_instance_valid(pilot):
		remove_child(pilot)
		pilot.queue_free()
	pilot = terrain.make_robot(engine.asset,NQ.ASSETS[engine.asset].color)
	add_child(pilot)
	pilot.position = Vector3.ZERO
	target = 0
	auto_route = false
	paused = false
	toast = NQ.ZONES[engine.zone].task+" · Guild contracts available [G]"
	if vr:
		look_from_station()
	update_hud()
	update_camera(1)

func target_position() -> Vector3:
	return NQ.STATIONS[target] if target < NQ.STATIONS.size() else adventure.position_for(target)

func apply_gear() -> void:
	engine.speed_scale = adventure.speed_scale()
	engine.drain_scale = adventure.drain_scale()

func choose_destination(dest: int) -> void:
	target = clampi(dest,0,RPG.DESTINATIONS-1)
	toast = "Destination: "+adventure.label_for(target)
	if vr:
		vr_teleport()

func next_target() -> void:
	choose_destination(posmod(target+1,RPG.DESTINATIONS))

func quest_destination() -> void:
	var stage = adventure.quest_stage[engine.zone]
	if stage<RPG.QUESTS.size():
		for cache in RPG.QUESTS[stage].required:
			if not adventure.has_cache(engine.zone,cache):
				choose_destination(RPG.CACHE_FIRST+cache)
				return
	choose_destination(RPG.GUILD)

func workshop_destination() -> void:
	choose_destination(RPG.WORKSHOP)

func toggle_route() -> void:
	if vr:
		vr_teleport()
		return
	auto_route = not auto_route
	toast = "Bounded NQ assisted travel active" if auto_route else "Assisted travel paused"

func interact(notify_save: bool = true) -> void:
	if paused:
		toast = "Resume before interacting"
		return
	var dest: int = adventure.nearest(pilot.position)
	var changed = false
	if dest>=RPG.CACHE_FIRST and dest<RPG.GUILD:
		var i = dest-RPG.CACHE_FIRST
		if adventure.has_cache(engine.zone,i):
			toast = "Cache already recovered"
		elif engine.energy<=0:
			toast = "Return to base for recharge"
		elif adventure.collect(engine.zone,i):
			toast = "+3 %s · +25 XP" % RPG.MATERIALS[RPG.CACHE_KIND[i]]
			changed = true
	elif dest==RPG.GUILD:
		var stage = adventure.quest_stage[engine.zone]
		if adventure.deliver(engine.zone):
			var q = RPG.QUESTS[stage]
			toast = "Quest complete: %s · +%d credits / +%d XP" % [q.name,q.credits,q.xp]
			changed = true
		else:
			toast = adventure.quest_text(engine.zone).replace("\n"," · ")
	elif dest==RPG.WORKSHOP:
		var previous_gear = adventure.gear
		if adventure.craft():
			toast = "Crafted: "+RPG.GEAR[previous_gear].name+" · "+RPG.GEAR[previous_gear].effect
			apply_gear()
			changed = true
		else:
			toast = adventure.workshop_text().replace("\n"," · ")
	else:
		var previous = engine.completed.size()
		toast = engine.interact(pilot.position)
		if engine.completed.size()>previous:
			if reality.record(engine.zone,engine.asset,engine.completed.back()):
				toast += " · New research"
				render_settlement()
	if changed and is_instance_valid(adventure_scene):
		adventure_scene.refresh(adventure,engine.zone)
		rebuild_field_blocks()
	if notify_save:
		save_game(false)

func toggle_pause() -> void:
	paused = not paused
	auto_route = false
	toast = "Simulation paused" if paused else "Simulation resumed"

func _unhandled_key_input(event: InputEvent) -> void:
	if vr or not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.keycode==KEY_F6:
		toggle_park()
		return
	if park and park.active:
		match event.keycode:
			KEY_G: park.show_agents()
			KEY_Q: park.pulse(0)
			KEY_E: park.pulse(1)
			KEY_TAB: park.move(1)
			KEY_ESCAPE: toggle_park()
		return
	match event.keycode:
		KEY_1: load_zone(engine.zone+1,engine.asset)
		KEY_2: load_zone(engine.zone,engine.asset+1)
		KEY_TAB: next_target()
		KEY_N: toggle_route()
		KEY_E: interact()
		KEY_C: view = posmod(view+1,4)
		KEY_G: quest_destination()
		KEY_B: workshop_destination()
		KEY_F1:
			hud_visible = not hud_visible
			screen.visible = hud_visible
		KEY_P: toggle_pause()
		KEY_J: cycle_policy()
		KEY_K: advance_civ()
		KEY_L: choose_recommended()
		KEY_I: open_iot()
		KEY_H: open_lab()
		KEY_T: open_defense()
		KEY_U: swarm_profile()
		KEY_M: swarm_action()
		KEY_Z: swarm_cancel()
		KEY_ESCAPE: toggle_pause()

func _xr_button(name: StringName,is_right: bool) -> void:
	if not vr:
		return
	if park and park.active:
		match name:
			&"ax_button": park.move(1 if is_right else -1)
			&"by_button":
				if is_right: toggle_park()
				else: park.show_agents()
			&"trigger_click": park.pulse(int(is_right))
		return
	if name==&"ax_button" and is_right and left.is_button_pressed(&"grip_click"):
		toggle_park()
		return
	match name:
		&"menu_button":
			toggle_pause()
		&"secondary_click":
			if swarm_view or defense_view:
				return
			if rpg_view:
				if is_right: workshop_destination()
				else: quest_destination()
				return
			if lab_view:
				if is_right:
					cycle_lab_horizon()
				else:
					cycle_lab_metric()
				return
			if is_right:
				advance_civ()
			else:
				cycle_policy()
		&"primary_click":
			if is_right:
				cycle_feed()
			else:
				cycle_left_page()
		&"trigger_click":
			if is_right and swarm_view:
				swarm_action()
				return
			if is_right and defense_view:
				defense_answer(defense.selected)
				return
			if is_right:
				interact()
			else:
				if field_mode:
					field_blink()
				else:
					vr_teleport()
		&"grip_click":
			if swarm_view:
				if is_right: swarm_cancel()
				else: swarm_profile()
				return
			if defense_view:
				if is_right:
					defense.selected = posmod(defense.selected+1,3)
				else:
					defense_move(1)
				return
			if rpg_view:
				if is_right: workshop_destination()
				else: quest_destination()
				return
			if lab_view:
				if is_right:
					cycle_lab_horizon()
				else:
					cycle_lab_metric()
				return
			if civ_view:
				if is_right:
					advance_civ()
				else:
					cycle_policy()
				return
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
			if is_right:
				target = NQ.STATIONS.size()
				vr_teleport()
			else:
				toggle_field()


func swarm_profile() -> void:
	if not swarm.active.is_empty():
		toast = "Complete or cancel the current simulated trip before changing plans."
		return
	swarm.profile = posmod(swarm.profile+1,Swarm.PROFILES.size())
	toast = "Swarm plan: "+Swarm.PROFILES[swarm.profile]

func swarm_cancel() -> void:
	if swarm.cancel():
		toast = "Simulated fleet recalled. No credit awarded."

func swarm_action(persist: bool = true) -> void:
	if paused:
		toast = "Resume before dispatching."
		return
	if pilot.position.length()>7:
		toast = "Return to the operations hub to dispatch or verify."
		return
	if swarm.active.is_empty():
		if swarm.start(engine.zone):
			toast = "Three simulated relief agents dispatched."
		else:
			toast = "Regional relief already verified or no eligible plan."
	elif swarm.verify(engine.zone):
		toast = "Three deliveries verified. +300 swarm points."
		if persist:
			save_game(false)
	else:
		toast = "Wait for all three simulated agents to return."

func rebuild_field_blocks() -> void:
	field_blocks.clear()
	if not is_instance_valid(terrain.zone_root):
		return
	# Approximate clearance against visible virtual props, not real-world obstacles.
	for item in terrain.zone_root.find_children("*","MeshInstance3D",true,false):
		var m = item as MeshInstance3D
		if not m.is_visible_in_tree() or not (m.mesh is BoxMesh or m.mesh is CylinderMesh or m.mesh is SphereMesh):
			continue
		var ancestor: Node = m
		var dynamic = false
		while ancestor!=terrain.zone_root and ancestor!=null:
			if ancestor in terrain.drones or ancestor.is_in_group("civic_dynamic"):
				dynamic = true
				break
			ancestor = ancestor.get_parent()
		if dynamic:
			continue
		var box: AABB = m.global_transform*m.get_aabb()
		if box.end.y>0.45 and box.position.y<2.0:
			field_blocks.append(box)

func field_anchor(point: Vector3) -> Variant:
	for off in [Vector3.ZERO,Vector3(0,0,3.5),Vector3(3.5,0,0),Vector3(0,0,-3.5),Vector3(-3.5,0,0)]:
		var candidate: Vector3 = point+off
		if VRField.clear(candidate,field_blocks):
			return candidate
	return null

func can_blink(distance: float) -> bool:
	return is_finite(distance) and distance>=0 and engine.energy>=distance*NQ.ASSETS[engine.asset].drain*engine.drain_scale+8.0

func toggle_field() -> void:
	if paused:
		return
	if not field_mode:
		var anchor = field_anchor(pilot.position)
		if anchor==null:
			toast = "No clear field anchor. Select a station first."
			return
		if anchor!=pilot.position and not can_blink(pilot.position.distance_to(anchor)):
			toast = "Recharge at base before entering field view."
			return
		engine.advance(0.1,pilot.position.distance_to(anchor))
		pilot.position = anchor
		field_mode = true
	else:
		field_mode = false
	look_from_station()
	toast = "FIELD VIEW · point left controller at ground, trigger to blink" if field_mode else "STATION VIEW · left stick selects destination"

func field_target() -> Dictionary:
	if not field_mode or paused or not left.get_is_active():
		return {}
	var hit = VRField.landing(left.global_position,-left.global_basis.z,pilot.position,field_blocks)
	if not hit.is_empty() and not can_blink(hit.distance):
		return {}
	return hit

func update_field_pointer() -> void:
	var hit = field_target()
	field_marker.visible = not hit.is_empty()
	field_beam.visible = not hit.is_empty()
	if not hit.is_empty():
		field_marker.global_position = hit.point+Vector3(0,0.13,0)
		field_beam.scale.z = hit.ray_length
		field_beam.position.z = -hit.ray_length/2

func field_blink() -> void:
	# Recompute the result on the actual trigger press; no cached teleport target.
	var hit = field_target()
	if hit.is_empty():
		toast = "Point at a clear spot within 12m; check energy reserve."
		return
	pilot.position = hit.point
	engine.advance(0.1,hit.distance)
	look_from_station()
	toast = "Field move complete. Right trigger interacts."

func vr_teleport() -> void:
	# Comfortable discrete virtual movement; never drives a physical device.
	if paused:
		return
	var goal = target_position()
	var returning = target==NQ.STATIONS.size()
	if field_mode:
		var anchor = field_anchor(goal)
		if anchor==null:
			toast = "No clear landing. Select a different destination."
			return
		goal = anchor
	var distance = pilot.position.distance_to(goal)
	if not can_blink(distance) and not returning:
		toast = "Reserve insufficient; select base"
		return
	pilot.position = goal
	engine.advance(0.1,distance)
	look_from_station()
	toast = "Arrived: "+adventure.label_for(target)+" · Right trigger interacts."

func look_from_station() -> void:
	# A viewing area behind the simulated twin; head motion remains real tracking.
	var pos = pilot.position
	pilot.visible = not field_mode
	if field_mode:
		VRField.center_on(xr_origin,xr_camera,pos)
	else:
		xr_origin.position = pos+Vector3(0,0.0,7)
		xr_origin.rotation.y = 0

func _process(delta: float) -> void:
	if park and park.active:
		park.tick(delta)
		return
	if not is_instance_valid(pilot):
		return
	elapsed_world += delta
	if iot.enabled:
		iot_timer += delta
		if iot_timer>=5.0:
			iot_timer = 0.0
			iot.refresh()
	if not paused:
		swarm.advance(delta)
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
			var speed: float = NQ.ASSETS[engine.asset].speed * engine.speed_scale
			if auto_route:
				var diff = target_position()-pilot.position
				if diff.length() < 3.0:
					auto_route = false
					toast = "Arrived: "+adventure.label_for(target)+" · Press E."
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
			var radius = [1.7,0.9,0.65][engine.asset]
			var remaining_energy = engine.energy / maxf(0.001,NQ.ASSETS[engine.asset].drain*engine.drain_scale)
			if not (auto_route and target == NQ.STATIONS.size()):
				speed = minf(speed,remaining_energy/maxf(0.001,minf(delta,0.1)))
			pilot.position = motion.move(before,vec,speed,delta,field_blocks,radius)
			if auto_route and before.distance_to(pilot.position)<0.01:
				blocked_seconds += delta
				if blocked_seconds>1.5:
					auto_route = false
					motion.reset()
					toast = "Virtual obstacle ahead · use manual travel."
			else:
				blocked_seconds = 0.0
			if vec.length_squared() > 0:
				pilot.rotation.y = lerp_angle(pilot.rotation.y,atan2(-vec.x,-vec.z),minf(delta*9,1))
			engine.advance(delta,before.distance_to(pilot.position))
		else:
			engine.advance(delta,0)
			var x = right.get_vector2(&"primary").x
			var y = left.get_vector2(&"primary").y
			if absf(x)>0.7 and not vr_x_latched:
				VRField.snap_turn(xr_origin,xr_camera,-signf(x)*PI/6)
				vr_x_latched = true
			elif absf(x)<0.3:
				vr_x_latched = false
			if not field_mode and absf(y)>0.7 and not vr_y_latched:
				next_target()
				vr_y_latched = true
			elif absf(y)<0.3:
				vr_y_latched = false
	else:
		motion.reset()
	terrain.update_world(elapsed_world,engine.completed,engine.quality)
	for i in civic_agents.size():
		var worker = civic_agents[i]
		if not is_instance_valid(worker):
			continue
		var phase = elapsed_world*0.13+float(i)*TAU/maxi(1,civic_agents.size())
		# Perimeter walkway prevents crossing structures.
		worker.position = Vector3(8.5*cos(phase),0.18,7.6*sin(phase))
		worker.rotation.y = atan2(sin(phase),-cos(phase))
	if not swarm.active.is_empty():
		for i in terrain.drones.size():
			terrain.drones[i].position = swarm.pose(i)
	if vr:
		field_timer += delta
		if field_timer>=0.08:
			field_timer = 0
			update_field_pointer()
	if is_instance_valid(adventure_scene):
		adventure_scene.animate(pilot.position,target_position(),elapsed_world)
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
	pilot.visible = view!=3
	if view==3:
		var height = [2.55,4.8,3.9][engine.asset]
		var eye = pilot.position+Vector3(0,height,0)
		var forward = Vector3(0,-0.04,-1).rotated(Vector3.UP,orbit)
		camera.position = eye
		camera.look_at(eye+forward)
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
	var dest = adventure.label_for(target).to_upper()
	var distance = pilot.position.distance_to(target_position()) if is_instance_valid(pilot) else 0.0
	mission.text = "%s\n%s\n\nStations inspected  %d/4\nScore %d · completed runs %d\nDestination %s · %.1fm" % [NQ.ZONES[engine.zone].name,NQ.ASSETS[engine.asset].name,engine.completed.size(),engine.score,engine.wins,dest,distance]
	meter.value = engine.energy
	if is_instance_valid(pilot) and navmap != null:
		navmap.refresh(pilot.position,pilot.rotation.y,target,engine.completed,adventure,engine.zone)
	message.text = toast
	adventure_panel.text = adventure.summary(engine.zone,reality.discoveries.size())+"\n"+adventure.workshop_text()
	civ_panel.text = civ.summary(engine.zone)+"\n\n"+reality.summary(engine.zone)
	iot_panel.text = iot.summary(civ,engine.zone)
	swarm_panel.text = swarm.summary(engine.zone)
	if is_instance_valid(lab_dialog) and lab_dialog.visible and civ.checkpoint().journal!=lab_rendered_journal:
		refresh_lab()
	if is_instance_valid(iot_dialog) and iot_dialog.visible:
		var details = iot.summary(civ,engine.zone)+"\n\n"+iot.local_summary()
		if iot_details.text != details:
			iot_details.text = details
	feeds_label.text = "SKYDIVE / %d portals · feed page %d/%d\n%s" % [Feeds.Catalog.ENTRIES.size(),feed_page+1,ceili(float(feed.sources.size())/2.0),feed.display(feed_page)]
	xr_hud.text = "%s / %s\n%d/4  ENERGY %.0f%%  %s\n%s\nY: field/station view · B: base · R stick: snap turn\nL trigger: blink / station travel · R trigger: interact\nL grip + A: Starfall · A/X: twin/region · Menu: pause · L stick: station select\nClick L/R stick: CIV/IoT/LAB/RPG/DEF/SWARM/catalog vs feeds\nCIV: L grip policy · R day | RPG: L quest · R shop\n%s" % [NQ.ZONES[engine.zone].name,NQ.ASSETS[engine.asset].name,engine.completed.size(),engine.energy,dest,toast,directory_hud()]

func checkpoint_data() -> Dictionary:
	var data = engine.snapshot()
	data.pos = [pilot.position.x,pilot.position.y,pilot.position.z]
	data.target = target
	data.civilization = civ.checkpoint()
	data.super_reality = reality.checkpoint()
	data.adventure = adventure.checkpoint()
	data.defense = defense.checkpoint()
	data.swarm = swarm.checkpoint()
	return data

func save_game(notify: bool = true, path: String = SAVE_PATH) -> bool:
	var temp_path = path+".tmp"
	var f = FileAccess.open(temp_path,FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(checkpoint_data()))
		f.flush()
		var write_error = f.get_error()
		f.close()
		if write_error==OK and DirAccess.rename_absolute(ProjectSettings.globalize_path(temp_path),ProjectSettings.globalize_path(path))==OK:
			if notify:
				toast = "Super Reality checkpoint saved"
			return true
	toast = "Checkpoint unavailable; previous save kept"
	return false

func checkpoint_number(value: Variant, minimum: float, maximum: float, integer: bool = false) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value>=minimum and value<=maximum and (not integer or value==floor(value))

func load_game() -> void:
	var path = SAVE_PATH if FileAccess.file_exists(SAVE_PATH) else (PRE_RPG_SAVE_PATH if FileAccess.file_exists(PRE_RPG_SAVE_PATH) else LEGACY_SAVE_PATH)
	if not FileAccess.file_exists(path):
		toast = "No saved checkpoint"
		return
	read_checkpoint(path,path==LEGACY_SAVE_PATH)

func read_checkpoint(path: String, legacy: bool = false) -> bool:
	var f = FileAccess.open(path,FileAccess.READ)
	if not f or f.get_length()>1048576:
		toast = "Unreadable or oversized checkpoint"
		return false
	var data = JSON.parse_string(f.get_as_text())
	f.close()
	if not restore_data(data,legacy):
		toast = "Invalid checkpoint; current progress retained"
		return false
	toast = "Super Reality checkpoint loaded"
	return true

func restore_data(data: Variant, legacy: bool = false) -> bool:
	if not data is Dictionary or data.get("schema")!=1:
		return false
	var zone = data.get("zone")
	var asset = data.get("asset")
	var energy = data.get("energy")
	var saved_pos = data.get("pos")
	var saved_target = data.get("target")
	var saved_wins = data.get("wins",0)
	var finished = data.get("finished",false)
	var completed = data.get("completed")
	if not checkpoint_number(zone,0,NQ.ZONES.size()-1,true) or not checkpoint_number(asset,0,NQ.ASSETS.size()-1,true) or not checkpoint_number(energy,0,100) or not checkpoint_number(saved_target,0,RPG.DESTINATIONS-1,true) or not checkpoint_number(saved_wins,0,1000000000,true):
		return false
	if not saved_pos is Array or saved_pos.size()!=3 or not completed is Array or completed.size()>4 or not finished is bool:
		return false
	for n in saved_pos:
		if not checkpoint_number(n,-10000,10000):
			return false
	var station_ids: Array[int] = []
	for item in completed:
		if not checkpoint_number(item,0,3,true) or int(item) in station_ids:
			return false
		station_ids.append(int(item))
	if finished and station_ids.size()!=4:
		return false
	var next_civ = Civilization.new()
	var next_reality = SuperReality.new()
	if data.has("civilization") or data.has("super_reality"):
		if not next_civ.restore_checkpoint(data.get("civilization")) or not next_reality.restore_checkpoint(data.get("super_reality")):
			return false
		for station_id in station_ids:
			if not "%d:%d:%d" % [int(zone),int(asset),station_id] in next_reality.discoveries:
				return false
	elif legacy:
		for station_id in station_ids:
			next_reality.record(int(zone),int(asset),station_id)
	else:
		return false
	var next_adventure = RPG.new()
	if data.has("adventure"):
		if not next_adventure.restore_checkpoint(data.adventure):
			return false
	elif int(saved_target)>NQ.STATIONS.size():
		return false
	var next_defense = Defense.new()
	if data.has("defense") and not next_defense.restore_checkpoint(data.defense):
		return false
	var next_swarm = Swarm.new()
	if data.has("swarm") and not next_swarm.restore_checkpoint(data.swarm):
		return false
	# No state is changed until all checkpoint fields are validated.
	civ = next_civ
	reality = next_reality
	adventure = next_adventure
	defense = next_defense
	swarm = next_swarm
	refresh_defense()
	load_zone(int(zone),int(asset))
	engine.completed.assign(station_ids)
	engine.energy = float(energy)
	engine.score = engine.completed.size()*250
	engine.wins = int(saved_wins)
	engine.finished = finished
	if engine.finished:
		engine.score += 500
	pilot.position = Vector3(clampf(float(saved_pos[0]),-49,49),0,clampf(float(saved_pos[2]),-49,49)).limit_length(Motion.FIELD_RADIUS)
	motion.reset()
	target = int(saved_target)
	if vr:
		look_from_station()
	return true

func unified_ontology() -> Dictionary:
	var graph = civ.ontology()
	graph.schema = "xunia.super-reality.v6"
	var swarm_graph = swarm.ontology()
	graph.objects.append_array(swarm_graph.objects)
	graph.links.append_array(swarm_graph.links)
	var defense_graph = defense.ontology()
	graph.objects.append_array(defense_graph.objects)
	graph.links.append_array(defense_graph.links)
	var world_graph = reality.ontology()
	graph.objects.append_array(world_graph.objects)
	graph.links.append_array(world_graph.links)
	var rpg_graph = adventure.ontology(reality.discoveries.size())
	graph.objects.append_array(rpg_graph.objects)
	graph.links.append_array(rpg_graph.links)
	var iot_graph = iot.ontology(civ)
	graph.objects.append_array(iot_graph.objects)
	graph.links.append_array(iot_graph.links)
	var lab_graph = lab.ontology(civ)
	graph.objects.append_array(lab_graph.objects)
	graph.links.append_array(lab_graph.links)
	graph.objects.append({"id":"registry:skydive","type":"ReferenceCatalog","properties":{"name":"SKYDIVE","scope":"Public reference and aggregate observations only"}})
	graph.links.append({"type":"hasReferenceCatalog","from":"sim:civilization:xunia","to":"registry:skydive"})
	for entry in Feeds.Catalog.search():
		var id: String = "source:"+str(entry.name).sha256_text().left(24)
		var props: Dictionary = entry.duplicate(true)
		props.status = feed.state_of(entry.name) if feed.sources.has(entry.name) else "CATALOG ONLY"
		graph.objects.append({"id":id,"type":"DataSource","properties":props})
		graph.links.append({"type":"registers","from":"registry:skydive","to":id})
		if feed.sources.has(entry.name):
			var source: Dictionary = feed.sources[entry.name]
			if source.fetched>0:
				var obs_id = id+":observation:"+str(source.fetched)
				graph.objects.append({"id":obs_id,"type":"PublicAggregateObservation","properties":{"value":source.value,"retrieved_at_unix":source.fetched,"state":props.status,"endpoint":source.source,"scope":"reference only; not simulation input"}})
				graph.links.append({"type":"hasObservation","from":id,"to":obs_id})
	return graph

func export_ontology() -> void:
	var data = engine.snapshot()
	data.public_sources = feed.snapshot()
	data.public_catalog = Feeds.Catalog.search()
	data.civilization = civ.ontology()
	data.ontology = unified_ontology()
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
	var park_before = camera.transform
	toggle_park()
	assert(park.active and not park.crew.active.is_empty())
	park.show_agents()
	park.pulse(1)
	park.tick(0.1)
	assert(park.board.visible and park.packet.visible and park.progress==0 and park.signal_text=="Retry sequence")
	park.show_agents()
	for slot in 4:
		for tap in range(3+slot):
			park.pulse((slot+tap+tap/2)%2)
		park.move(1)
	park.tick(0.02)
	assert(park.repaired==15 and park.sparks[0].visible)
	toggle_park()
	assert(camera.transform==park_before and not park.active)
	print("PASS Starfall park crew, pads, fireworks and return")
	var driver = Motion.new()
	var walls: Array[AABB] = [AABB(Vector3(2,0,-2),Vector3(1,3,4))]
	var point = Vector3.ZERO
	for i in 120:
		point = driver.move(point,Vector3.RIGHT,9,1.0/60.0,walls)
	assert(point.x>0.5 and point.x<1.46)
	assert(driver.velocity.x==0)
	driver.reset()
	var clear_blocks: Array[AABB] = []
	point = driver.move(Vector3.ZERO,Vector3.RIGHT,9,1.0/60.0,clear_blocks)
	assert(point.x>0 and point.x<0.03)
	for i in 600:
		point = driver.move(point,Vector3.RIGHT,9,1.0/60.0,clear_blocks)
	assert(point.length()<=Motion.FIELD_RADIUS)
	var daisy_civ = Civilization.new()
	var before_daisy = daisy_civ.checkpoint()
	var report = daisy_civ.recommend()
	assert(report.verified and report.evaluations==9)
	assert(daisy_civ.checkpoint()==before_daisy)
	assert(Civilization.Daisy.run("COMPARE\nEXEC anything\nREPORT",daisy_civ).is_empty())
	assert(daisy_civ.advance(6) and daisy_civ.advance(7))
	var restored_daisy = Civilization.new()
	assert(restored_daisy.restore_checkpoint(daisy_civ.checkpoint()))
	assert(restored_daisy.settlements==daisy_civ.settlements)
	assert(daisy_civ.civic_metrics(daisy_civ.settlements[0]).employment>0)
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
	assert(feed.offline)
	assert(feed.sources.size()==6)
	assert(Feeds.Catalog.ENTRIES.size()>=80)
	assert(Feeds.Catalog.search("crossref").size()==1)
	assert(Feeds.Catalog.search("zz-no-data-zz").is_empty())
	assert(feed.normalize("USGS earthquakes",{"metadata":{"count":12},"features":[{"geometry":{"coordinates":[1,2,3]}}]})=="12 global M4.5+ events / last 7 days")
	assert(feed.normalize("USGS earthquakes",{"metadata":{"count":-1}})=="")
	assert(feed.normalize("NASA Exoplanet Archive","count(pl_name)\n6000\n").contains("6000"))
	assert(feed.normalize("NASA Exoplanet Archive","count(pl_name)\nabc")=="")
	assert(feed.normalize("World Bank population",[{},[{"date":"2023","countryiso3code":"WLD","value":8000000000}]]).contains("8.000"))
	assert(feed.normalize("World Bank population",[{},[{"date":"2024","countryiso3code":"WLD","value":8000000000}]])=="")
	assert(feed.normalize("Crossref works",{"message":{"total-results":12345}}).contains("12345"))
	assert(feed.normalize("Crossref works",{"message":{"total-results":-1}})=="")
	feed.refresh()
	for key in feed.sources:
		assert(feed.sources[key].state=="OFFLINE")
	var seen: Dictionary = {}
	for row in Feeds.Catalog.search():
		assert(not seen.has(row.name))
		assert(row.portal.begins_with("https://"))
		seen[row.name] = true
		if row.integration=="aggregate adapter":
			assert(feed.sources.has(row.name))
	for key in feed.sources:
		assert(seen.has(key))
	var test_civ = Civilization.new()
	var same = Civilization.new()
	var starting = test_civ.ontology()
	assert(starting.objects.size()==25)
	assert(starting.links.size()==24)
	assert(not test_civ.advance(-1))
	assert(test_civ.day==0)
	for i in 180:
		var suggestion = int(test_civ.recommend().policy)
		assert(test_civ.advance(suggestion))
		assert(same.advance(suggestion))
		assert(test_civ.settlements==same.settlements)
		for city in test_civ.settlements:
			assert(city.population>=1 and city.population<=city.housing)
			assert(city.reserve>=0 and city.reserve<=100)
			for r in ["water","energy","food","education","wellbeing"]:
				assert(city[r]>=0 and city[r]<=100)
	assert(not test_civ.advance(0))
	assert(test_civ.day==180)
	assert(test_civ.ontology().objects.size()==205)
	var graph = unified_ontology()
	assert(graph.objects.size()==116+16+1+Defense.CASES.size()+Defense.CONTROLS.size()+Feeds.Catalog.ENTRIES.size())
	var restored_civ = Civilization.new()
	assert(restored_civ.restore_checkpoint(JSON.parse_string(JSON.stringify(test_civ.checkpoint()))))
	assert(restored_civ.settlements==test_civ.settlements and restored_civ.audit==test_civ.audit)
	assert(not restored_civ.restore_checkpoint({"policy":0,"journal":[1.5]}))
	assert(restored_civ.day==180)
	var all = SuperReality.new()
	for z in 4:
		for a in 3:
			for i in 4:
				assert(all.record(z,a,i))
				assert(not all.record(z,a,i))
		assert(all.regional_count(z)==12)
	assert(not all.record(4,0,0))
	assert(all.tier()=="CONSTELLATION")
	var replay = SuperReality.new()
	assert(replay.restore_checkpoint(JSON.parse_string(JSON.stringify(all.checkpoint()))))
	assert(replay.discoveries==all.discoveries)
	assert(not replay.restore_checkpoint({"discoveries":["0:0:0","0:0:0"]}))
	assert(not replay.restore_checkpoint({"discoveries":["4:0:0"]}))
	assert(replay.discoveries.size()==48)
	reality = replay
	render_settlement()
	assert(civ_root.get_child_count()>20)
	var expanded = unified_ontology()
	assert(expanded.objects.size()==graph.objects.size()+48)
	for item in expanded.objects:
		assert(item.id.begins_with("sim:") or item.id.begins_with("source:") or item.id.begins_with("registry:"))
	graph = expanded
	civ = restored_civ
	var fixture = "user://super-reality-selftest-%d.json" % OS.get_process_id()
	assert(save_game(false,fixture))
	assert(save_game(false,fixture))
	var invalid = checkpoint_data()
	invalid.completed = [0,0]
	assert(not restore_data(invalid))
	assert(civ.day==180 and reality.discoveries.size()==48)
	civ = Civilization.new()
	reality = SuperReality.new()
	assert(read_checkpoint(fixture))
	assert(civ.day==180 and reality.discoveries.size()==48 and engine.finished)
	assert(DirAccess.remove_absolute(ProjectSettings.globalize_path(fixture))==OK)
	var ids: Dictionary = {}
	for item in graph.objects:
		assert(not ids.has(item.id))
		ids[item.id] = true
	for link in graph.links:
		assert(ids.has(link.from) and ids.has(link.to))
	assert(graph.external_connection=="NONE")
	# Sensor indices are derived deterministically from each simulated service.
	for region in 4:
		var readings = iot.readings(civ,region)
		assert(readings.size()==4)
		for row in readings:
			assert(row.value==civ.settlements[region][row.service])
			assert(row.mode=="SIMULATED")
	# Independent local file import: strict schema, timestamps, bounds and mode.
	var now = 2000000000
	var payload = {"schema":IoT.SCHEMA,"mode":"DEMO","readings":[{"alias":"test_room","metric":"temperature_c","value":21.5,"sampled_at":now}]}
	var fixture_iot = "user://iot-selftest-%d.json" % OS.get_process_id()
	var output = FileAccess.open(fixture_iot,FileAccess.WRITE)
	assert(output!=null)
	output.store_string(JSON.stringify(payload))
	output.close()
	var local = IoT.new()
	local.refresh(now,fixture_iot)
	assert(local.local_readings.is_empty())
	local.set_enabled(true)
	local.refresh(now,fixture_iot)
	assert(local.local_readings.size()==1 and local.local_readings[0].mode=="DEMO")
	local.refresh(now+121,fixture_iot)
	assert(local.local_readings[0].state=="STALE")
	assert(local.validate(payload,now-6)==null)
	var malformed = payload.duplicate(true)
	malformed.readings[0].metric = "location"
	assert(local.validate(malformed,now)==null)
	malformed = payload.duplicate(true)
	malformed.readings[0].value = 99999
	assert(local.validate(malformed,now)==null)
	malformed = payload.duplicate(true)
	malformed.readings.append(malformed.readings[0])
	assert(local.validate(malformed,now)==null)
	var detached = local.ontology(civ)
	assert(detached.objects.size()==23)
	assert(detached.links.back().from=="local:iot:import")
	output = FileAccess.open(fixture_iot,FileAccess.WRITE)
	output.store_string("{invalid")
	output.close()
	local.refresh(now,fixture_iot)
	assert(local.local_state=="REJECTED" and local.local_readings.is_empty())
	assert(DirAccess.remove_absolute(ProjectSettings.globalize_path(fixture_iot))==OK)
	local.refresh(now,fixture_iot)
	assert(local.local_state=="NO FILE" and local.local_readings.is_empty())
	cycle_left_page()
	assert(civ_view)
	cycle_left_page()
	assert(iot_view and directory_hud().contains("SIMULATED"))
	cycle_left_page()
	assert(not iot_view and lab_view)
	var lab_before = civ.checkpoint()
	cycle_lab_metric()
	cycle_lab_horizon()
	assert(civ.checkpoint()==lab_before and directory_hud().contains("SIM ONLY"))
	cycle_left_page()
	assert(not lab_view and rpg_view and directory_hud().contains("ADVENTURER"))
	cycle_left_page()
	assert(not rpg_view and defense_view and directory_hud().contains("TRAINING ONLY"))
	cycle_left_page()
	assert(not defense_view and swarm_view and directory_hud().contains("NQ SWARM"))
	cycle_left_page()
	assert(not swarm_view and catalog_page==0)
	# Full historical replay, bounded multi-policy predictions, no live-state mutation.
	var model = Resilience.new()
	assert(model.sync(civ) and model.history[0][0].size()==181)
	for region in 4:
		for m in 4:
			var series = model.history[region][m]
			assert(series.size()==181)
			assert(series.back()==civ.settlements[region][IoT.SERVICES[m]])
			for value in series:
				assert(value>=0 and value<=100)
	assert(model.best(model.previews(civ,30))==-1)
	var early = Civilization.new()
	for i in 12:
		assert(early.advance(i%Civilization.POLICIES.size()))
	var before = early.checkpoint()
	var forecast = model.previews(early,7)
	assert(forecast.size()==Civilization.POLICIES.size() and model.best(forecast)>=0 and model.history[0][0].size()==13)
	var repeat = model.previews(early,7)
	assert(repeat==forecast)
	for candidate in forecast:
		var clone = Civilization.new()
		assert(clone.restore_checkpoint(before))
		for i in 7:
			assert(clone.advance(candidate.policy))
		for region in 4:
			for m in 4:
				assert(candidate.series[region][m].size()==8)
				assert(candidate.series[region][m].back()==clone.settlements[region][IoT.SERVICES[m]])
		assert(candidate.score>=0 and candidate.score<=100)
	assert(early.checkpoint()==before and early.day==12)
	assert(model.previews(early,999).is_empty())
	assert(model.trend(0,0).days==7)
	var export = model.ontology(early)
	assert(export.objects.size()==17+Civilization.POLICIES.size())
	# A preview must never alias the cache.
	forecast[0].series[0][0][0] = -1
	assert(model.previews(early,7)[0].series[0][0][0]>=0)
	assert(early.advance(0))
	assert(model.sync(early) and model.history[0][0].size()==14)
	var near_end = Civilization.new()
	for i in 178:
		assert(near_end.advance(0))
	assert(model.previews(near_end,30)[0].steps==2)
	var saved_world = civ
	civ = early
	lab_region = 2
	lab_metric = 1
	lab_horizon = 1
	lab_policy = 3
	refresh_lab()
	assert(lab_chart.history.size()==14 and lab_chart.future.size()==8)
	assert(lab_results.text.contains("NORTHSTAR ALPINE") and lab_results.text.contains("selected preview"))
	assert(lab_chart.first_day==0 and lab_chart.total_day==13)
	assert(civ.day==13)
	civ = saved_world
	# RPG loop: test actual scene interactions, all finite quests, crafted gear and save replay.
	var old_rpg = RPG.new()
	assert(old_rpg.restore_checkpoint({"journal":[]}))
	assert(not old_rpg.deliver(0) and not old_rpg.craft())
	assert(not old_rpg.collect(4,0) and not old_rpg.collect(0,4))
	assert(not old_rpg.restore_checkpoint({"journal":["quest:0:0"]}))
	assert(not old_rpg.restore_checkpoint({"journal":["cache:0:0","cache:0:0"]}))
	adventure = RPG.new()
	for region in 4:
		load_zone(region,0)
		assert(adventure_scene.cache_payloads.size()==4)
		assert(not adventure_scene.relief.visible)
		quest_destination()
		assert(target==RPG.CACHE_FIRST)
		assert(target_position()==RPG.CACHE_POS[0])
		pilot.position = Vector3(45,0,45)
		var before_rpg = adventure.checkpoint()
		interact(false)
		assert(adventure.checkpoint()==before_rpg)
		for i in 4:
			pilot.position = RPG.CACHE_POS[i]
			interact(false)
			assert(adventure.has_cache(region,i))
			assert(not adventure_scene.cache_payloads[i].visible)
			var collected_state = adventure.checkpoint()
			interact(false)
			assert(adventure.checkpoint()==collected_state)
			if i==1:
				quest_destination()
				assert(target==RPG.GUILD)
				pilot.position = RPG.GUILD_POS
				interact(false)
				assert(adventure.quest_stage[region]==1)
		pilot.position = RPG.GUILD_POS
		interact(false)
		assert(adventure.quest_stage[region]==2 and adventure_scene.relief.visible)
		var done = adventure.checkpoint()
		interact(false)
		assert(adventure.checkpoint()==done)
		load_zone(region,1)
		assert(not adventure_scene.cache_payloads[0].visible and adventure_scene.relief.visible)
	assert(adventure.completed_quests()==8 and adventure.collected.size()==16)
	assert(adventure.inventory==[8,4,4] and adventure.credits==800)
	assert(adventure.xp==1600)
	pilot.position = RPG.WORKSHOP_POS
	interact(false)
	assert(adventure.gear==1 and engine.drain_scale==0.75)
	interact(false)
	assert(adventure.gear==2 and engine.speed_scale==1.2)
	assert(adventure.inventory==[3,1,1] and adventure.credits==560)
	assert(adventure.journal.size()==RPG.LIMIT)
	var completed_rpg = adventure.checkpoint()
	interact(false)
	assert(adventure.checkpoint()==completed_rpg)
	var rpg_copy = RPG.new()
	assert(rpg_copy.restore_checkpoint(JSON.parse_string(JSON.stringify(completed_rpg))))
	assert(rpg_copy.inventory==adventure.inventory and rpg_copy.credits==560 and rpg_copy.level()==adventure.level())
	assert(not rpg_copy.restore_checkpoint({"journal":["craft:0"]}))
	assert(rpg_copy.checkpoint()==completed_rpg)
	var base_cost = engine.energy
	engine.finished = true
	engine.advance(0.1,10)
	assert(is_equal_approx(engine.energy,base_cost-10*NQ.ASSETS[engine.asset].drain*0.75))
	engine.finished = false
	assert(engine.interact(Vector3.ZERO)=="Recharged at base")
	view = 3
	update_camera(1)
	assert(not pilot.visible and camera.position.y>2)
	view = 0
	update_camera(1)
	assert(pilot.visible)
	target = RPG.WORKSHOP
	var rpg_fixture = "user://adventure-selftest-%d.json" % OS.get_process_id()
	assert(save_game(false,rpg_fixture))
	var rpg_invalid = checkpoint_data()
	rpg_invalid.adventure = {"journal":["cache:9:0"]}
	assert(not restore_data(rpg_invalid))
	assert(adventure.checkpoint()==completed_rpg)
	adventure = RPG.new()
	assert(read_checkpoint(rpg_fixture))
	assert(target==RPG.WORKSHOP and adventure.checkpoint()==completed_rpg and engine.speed_scale==1.2)
	assert(DirAccess.remove_absolute(ProjectSettings.globalize_path(rpg_fixture))==OK)
	var rpg_graph = unified_ontology()
	var rpg_ids: Dictionary = {}
	for item in rpg_graph.objects:
		assert(not rpg_ids.has(item.id))
		rpg_ids[item.id] = true
	for link in rpg_graph.links:
		assert(rpg_ids.has(link.from) and rpg_ids.has(link.to))
	# A pre-RPG checkpoint is still accepted, with a fresh adventure journal.
	var prior = checkpoint_data()
	prior.erase("adventure")
	prior.target = 4
	assert(restore_data(prior))
	assert(adventure.journal.is_empty() and engine.speed_scale==1.0)
	# Tabletop exercises are deterministic, never alter the underlying simulation,
	# and award each historical reference exactly once.
	assert(Defense.CASES.size()==23 and Defense.CONTROLS.size()==8)
	var clean_defense_state = checkpoint_data()
	for i in Defense.CASES.size():
		defense.case_index = i
		assert(defense.options(i).size()==3)
		defense_answer(posmod(i+1,3),false)
		assert(defense.completed.size()==i)
		defense_answer(i%3,false)
		assert(defense.completed.size()==i+1)
		defense_answer(i%3,false)
		assert(defense.completed.size()==i+1)
	assert(not defense.submit(-1,0) and not defense.submit(0,3))
	var completed_defense_state = checkpoint_data()
	var finished_defense = defense.checkpoint()
	var unrelated = completed_defense_state.duplicate(true)
	unrelated.defense = clean_defense_state.defense
	assert(unrelated==clean_defense_state)
	var bad_defense = completed_defense_state.duplicate(true)
	bad_defense.defense = {"completed":[0,0]}
	assert(not restore_data(bad_defense) and defense.checkpoint()==finished_defense)
	assert(restore_data(completed_defense_state) and defense.checkpoint()==finished_defense)
	var earlier_defense = completed_defense_state.duplicate(true)
	earlier_defense.erase("defense")
	assert(restore_data(earlier_defense) and defense.completed.is_empty())
	var defense_ids: Dictionary = {}
	var defense_ontology = unified_ontology()
	for node in defense_ontology.objects:
		assert(not defense_ids.has(node.id))
		defense_ids[node.id] = true
	for edge in defense_ontology.links:
		assert(defense_ids.has(edge.from) and defense_ids.has(edge.to))
	# VR field geometry and head-centred snap turn, independent of tracked hardware.
	var no_blocks: Array[AABB] = []
	var blocked: Array[AABB] = [AABB(Vector3(1,0,-3),Vector3(2,2,2))]
	var ray_origin = Vector3(2,2,0)
	var ray_direction = Vector3(0,-1,-1)
	var ray_hit = VRField.landing(ray_origin,ray_direction,Vector3.ZERO,no_blocks)
	assert(not ray_hit.is_empty() and ray_hit.point.is_equal_approx(Vector3(2,0,-2)))
	assert(VRField.landing(ray_origin,ray_direction,Vector3.ZERO,blocked).is_empty())
	assert(VRField.landing(ray_origin,Vector3.UP,Vector3.ZERO,no_blocks).is_empty())
	assert(VRField.landing(ray_origin,ray_direction,Vector3(30,0,0),no_blocks).is_empty())
	assert(VRField.landing(Vector3(49,2,0),ray_direction,Vector3(49,0,0),no_blocks).is_empty())
	var test_origin = Node3D.new()
	add_child(test_origin)
	var test_head = Node3D.new()
	test_origin.add_child(test_head)
	test_head.position = Vector3(0.7,1.6,-0.5)
	var head_before = test_head.global_position
	VRField.snap_turn(test_origin,test_head,PI/6)
	assert(test_head.global_position.is_equal_approx(head_before))
	VRField.center_on(test_origin,test_head,Vector3(4,0,2))
	assert(test_head.global_position.is_equal_approx(Vector3(4,1.6,2)))
	test_origin.queue_free()
	var isolated = Swarm.new()
	assert(isolated.start(0))
	isolated.advance(0.25)
	assert(isolated.cancel() and not isolated.cancel())
	assert(isolated.completed.is_empty() and not isolated.verify(0))
	for region in 4:
		for mode in 3:
			var plan = isolated.evaluate(region,mode)
			assert(plan==isolated.evaluate(region,mode) and plan.evaluations==18 and plan.rows.size()==3)
			var assigned: Array = []
			for task in plan.rows:
				assert(task.cost<=Swarm.ENERGY_LIMIT and not task.service in assigned)
				assigned.append(task.service)
		assert(isolated.start(region) and not isolated.start(region))
		assert(not isolated.verify(region))
		isolated.advance(-5)
		assert(isolated.elapsed==0)
		for i in 500:
			isolated.advance(0.25)
		assert(isolated.ready() and isolated.verify(region) and not isolated.verify(region))
		assert(not isolated.start(region))
	assert(isolated.completed.size()==4)
	var swarm_state = checkpoint_data()
	load_zone(0,0)
	swarm_action(false)
	assert(not swarm.active.is_empty())
	swarm_action(false)
	assert(swarm.completed.is_empty())
	for i in 500:
		swarm.advance(0.25)
	pilot.position = Vector3(20,0,0)
	swarm_action(false)
	assert(swarm.completed.is_empty())
	pilot.position = Vector3.ZERO
	swarm_action(false)
	assert(swarm.completed==[0])
	var swarm_done = checkpoint_data()
	var swarm_bad = swarm_done.duplicate(true)
	swarm_bad.swarm = {"completed":[0,0]}
	assert(not restore_data(swarm_bad) and swarm.completed==[0])
	assert(restore_data(swarm_done) and swarm.completed==[0])
	assert(restore_data(swarm_state) and swarm.completed.is_empty())
	var swarm_ids: Dictionary = {}
	var swarm_ontology = unified_ontology()
	for item in swarm_ontology.objects:
		assert(not swarm_ids.has(item.id))
		swarm_ids[item.id] = true
	for edge in swarm_ontology.links:
		assert(swarm_ids.has(edge.from) and swarm_ids.has(edge.to))
	for i in 3:
		engine.adapt(20)
	assert(engine.quality==1)
	print("PASS: all 12 zone/twin combinations; 48 unique inspections; duplicate rejection; scenario completion; source normalization; adaptive detail; ontology; SKYDIVE six adapters; catalog coverage and offline guards; deterministic 180-day civilization; object/link integrity; Super Reality 48 persistent discoveries, four research districts per region, full deterministic replay, atomic checkpoint write/read and invalid checkpoint rejection; IoT 16 simulated sensors / 4 gateways, read-only file validation, freshness, separation and VR page routing; 181-day historian, eight policy previews; DAISY bounded verify/replay; acceleration, braking and collision bounds; civilian service indicators, replay consistency, forecast clipping and no live state mutation; RPG 16 persistent caches, 8 guild quests, 2 crafted gear effects, resource accounting, free roam, first-person camera, deterministic journal replay, backward compatibility and ontology validation; Glass Onion 23 historical reference drills, eight control topics, duplicate rejection, isolation, checkpoint migration and graph integrity; VR field bounds, obstacle rejection, head-centred turns; 12 simulated swarm deliveries, 18 candidate plans, return verification, persistence and ontology integrity")
	get_tree().quit()
