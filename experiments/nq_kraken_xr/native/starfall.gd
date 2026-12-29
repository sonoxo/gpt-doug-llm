extends Node3D
## Station-based view keeps the headset still while rides move.
const Crew = preload("res://relief_swarm.gd")
const NQ = preload("res://nq.gd")
const GOLD = Color("#ffbc58")
const BLUE = Color("#49dcff")
const STEEL = Color("#242344")
const PEARL = Color("#d2c9ee")
const NAMES = ["Pip","Vega","Sol","Echo"]
const PADS = [Vector3(0,0,14), Vector3(-14,0,2), Vector3(14,0,2), Vector3(0,0,-8)]
var crew = Crew.new()
var quality = NQ.new()
var robots = []
var helpers = []
var lamps = []
var wheel = Node3D.new()
var carousel = Node3D.new()
var sparks = []
var station = 0
var progress = 0
var repaired = 0
var elapsed = 0.0
var sample = 0.0
var host
var hud = Label3D.new()
var old = {}
var hidden_nodes = []
var sky_env = Environment.new()
var active = false

func group(p,at):
	var obj = Node3D.new()
	p.add_child(obj)
	obj.position = at
	return obj

func build(h):
	host = h
	var m = host.terrain
	sky_env.background_mode = Environment.BG_SKY
	sky_env.sky = Sky.new()
	var sky = ProceduralSkyMaterial.new()
	sky.sky_top_color = Color("#111444")
	sky.sky_horizon_color = Color("#f59380")
	sky.ground_horizon_color = sky.sky_horizon_color
	sky_env.sky.sky_material = sky
	sky_env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	sky_env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var sun = DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees = Vector3(-25,-36,0)
	sun.light_color = Color("#ffcc97")
	sun.light_energy = 1.8
	sun.shadow_enabled = not host.vr
	var floor_tile = m.box(self,Vector3(140,0.2,140),Vector3(0,-0.11,0),STEEL,0.35)
	var tile = floor_tile.material_override.duplicate()
	tile.roughness = 0.24
	var stone = FastNoiseLite.new()
	stone.frequency = 0.045
	var tex = NoiseTexture2D.new()
	tex.noise = stone
	tex.seamless = true
	tex.as_normal_map = true
	tile.normal_enabled = true
	tile.normal_texture = tex
	tile.normal_scale = 0.3
	tile.uv1_scale = Vector3(16,16,16)
	floor_tile.material_override = tile
	for s in [-1,1]:
		m.box(self,Vector3(0.09,0.03,56),Vector3(s*4,0,0),GOLD,0.5,2)
		for j in 8:
			var p = Vector3(s*5,0,17-j*5)
			m.cylinder(self,0.08,3,p+Vector3.UP*1.5,STEEL,0.7)
			m.sphere(self,0.24,p+Vector3.UP*3,GOLD,0,4)
			if j%2==0:
				var lamp = OmniLight3D.new()
				add_child(lamp)
				lamp.position = p+Vector3.UP*3
				lamp.light_color = GOLD
				lamp.omni_range = 6
				lamps.append(lamp)
	for i in range(-3,4):
		var height = 22-abs(i)*4
		var p = Vector3(i*4,0,-29+abs(i)*2)
		m.cylinder(self,2.6,height,p+Vector3.UP*height*0.5,PEARL,0.2)
		var roof = m.cylinder(self,3,8,p+Vector3.UP*(height+4),STEEL,0.65)
		roof.mesh.top_radius = 0.03
		m.cylinder(self,2.78,0.25,p+Vector3.UP*height,GOLD,0.6,2)
		m.sphere(self,0.25,p+Vector3.UP*(height+8),GOLD,0,5)
		for j in range(3,height,4):
			m.box(self,Vector3(0.8,2,0.4),p+Vector3(0,j,2.5),GOLD,0,2)
	m.label_at(self,"✦   S T A R F A L L   ✦",Vector3(0,6,-18),GOLD,0.022)
	add_child(wheel)
	wheel.position = Vector3(-19,10,-14)
	m.cylinder(self,0.5,10,wheel.position+Vector3(0,-5,-1),STEEL,0.6)
	var rim = TorusMesh.new()
	rim.inner_radius = 8.8
	rim.outer_radius = 9.1
	m.mesh(wheel,rim,Vector3.ZERO,BLUE,0.5,2).rotation.x = PI/2
	add_child(carousel)
	carousel.position = Vector3(19,0,-14)
	m.cylinder(carousel,6,0.5,Vector3.UP*0.25,STEEL,0.4)
	var canopy = m.cylinder(carousel,6.4,3,Vector3.UP*7,GOLD,0.6)
	canopy.mesh.top_radius = 0.2
	for i in 12:
		var angle = i*TAU/12
		var arm = group(wheel,Vector3.ZERO)
		arm.rotation.z = angle
		m.box(arm,Vector3(0.1,9,0.1),Vector3.UP*4.5,PEARL,0.3)
		m.sphere(arm,0.58,Vector3.UP*9,GOLD,0,2)
		var post = Vector3(sin(angle)*5,3,cos(angle)*5)
		m.cylinder(carousel,0.08,5.5,post,GOLD,0.5,1)
		m.sphere(carousel,0.6,post-Vector3.UP,BLUE,0.7,0.4)
	for i in 4:
		var bot = group(self,PADS[i]+Vector3(0,1.35,-3))
		robots.append(bot)
		m.sphere(bot,0.42,Vector3.ZERO,PEARL,0.6)
		m.sphere(bot,0.32,Vector3(0,0,0.18),STEEL,0.7)
		for s in [-1,1]:
			m.sphere(bot,0.058,Vector3(s*0.13,0,0.47),BLUE,0,3)
			m.sphere(bot,0.12,Vector3(s*0.46,-0.22,0),GOLD,0.7)
		m.cylinder(bot,0.22,0.35,Vector3.DOWN*0.44,STEEL,0.5)
		m.label_at(bot,NAMES[i],Vector3.UP*0.65,BLUE,0.004)
	for i in 3:
		helpers.append(m.sphere(self,0.32,Vector3.ZERO,BLUE,0.3,3))
	for i in 60:
		sparks.append(m.sphere(self,0.13,Vector3.ZERO,[GOLD,BLUE,Color.HOT_PINK][i%3],0,6))
	build_board(m)
	hud.font_size = 42
	hud.pixel_size = 0.0009
	hud.position = Vector3(0,-0.39,-1.8)
	hud.modulate = Color("#ffedbb")
	visible = false

func toggle():
	var cam = host.xr_camera if host.vr else host.camera
	var rig = host.xr_origin if host.vr else host.camera
	if active:
		active = false
		visible = false
		cam.remove_child(hud)
		add_child(hud)
		for obj in hidden_nodes:
			if is_instance_valid(obj): obj.show()
		hidden_nodes.clear()
		rig.transform = old.pose
		host.terrain.env.environment = old.env
		host.screen.visible = old.screen
		host.xr_hud.visible = old.xr
		return
	old = {"pose":rig.transform,"env":host.terrain.env.environment,"screen":host.screen.visible,"xr":host.xr_hud.visible}
	for obj in host.get_children():
		if obj is Node3D and obj!=self and obj!=host.xr_origin and obj!=host.camera and obj.visible:
			hidden_nodes.append(obj)
			obj.hide()
	host.screen.hide()
	host.xr_hud.hide()
	host.terrain.env.environment = sky_env
	if hud.get_parent(): hud.get_parent().remove_child(hud)
	cam.add_child(hud)
	active = true
	visible = true
	move(0)
	if crew.active.is_empty() and crew.completed.is_empty(): crew.start(0)

func move(step):
	station = posmod(station+step,4)
	board.position = PADS[station]+Vector3(0,1.65,-2.1)
	phase = 3.0
	signal_text = "Online" if repaired & (1<<station) else "Waiting for a pulse"
	progress = 0
	var rig = host.xr_origin if host.vr else host.camera
	rig.transform = Transform3D(Basis.IDENTITY,PADS[station]+(Vector3.ZERO if host.vr else Vector3.UP*1.65))

func pulse(side):
	if repaired & (1<<station): return
	phase = 0.0
	signal_text = "L accepted" if side==0 else "R accepted"
	if side != ((station+progress+progress/2)%2):
		signal_text = "Retry sequence"
		progress = 0
		return
	progress += 1
	if progress==3+station:
		signal_text = "Online"
		repaired |= 1<<station
		progress = 0
		robots[station].get_child(-1).text = NAMES[station]+"  ONLINE"

func tick(dt):
	phase += dt
	update_board()
	elapsed += dt
	sample += dt
	if sample>=1:
		sample = 0
		quality.adapt(Engine.get_frames_per_second())
		for i in lamps.size(): lamps[i].visible = i%3<=quality.quality
	wheel.rotation.z = elapsed*0.18
	carousel.rotation.y = elapsed*0.4
	crew.advance(dt)
	if crew.ready(): crew.verify(0)
	for i in 3:
		helpers[i].position = crew.pose(i)*0.25+Vector3(0,4,-5) if not crew.active.is_empty() else Vector3((i-1)*3,5+sin(elapsed+i),-6)
	for i in 4: robots[i].position.y = 1.35+0.1*sin(elapsed*2+i)
	for i in sparks.size():
		sparks[i].visible = repaired==15 and i<30+15*quality.quality
		if sparks[i].visible:
			var f = fmod(elapsed+i%3,3.0)/3.0
			sparks[i].position = Vector3((i%3-1)*11,17,-22)+Vector3(sin(i*2.3),cos(i*2.3),sin(i))*f*10-Vector3.UP*f*f*6
	var code = ""
	for j in range(progress,3+station):
		code += "L " if (station+j+j/2)%2==0 else "R "
	if repaired & (1<<station): code = "ONLINE"
	if repaired==15: code = "FINALE  /  all robots online"
	hud.text = "STARFALL    %s    %s\n%s" % [NAMES[station],code,"Triggers L/R • A next • Y agents • B exit" if host.vr else "Q/E pulses • Tab next • G agents • F6 exit"]

func _exit_tree():
	if is_instance_valid(hud) and hud.get_parent()==null: hud.free()

# Fixed signal path. Input determines state transitions, never agent identity.
const ROLES = ["SKYDIVE","DOUG","CHAOS","HIVE"]
const JOBS = ["Sense","Route","Check","Relay"]
var board
var beacons = []
var packet
var readout
var phase = 0.0
var signal_text = "Waiting for a pulse"

func build_board(m):
	board = group(self,Vector3.ZERO)
	m.box(board,Vector3(3.48,1.08,0.04),Vector3.ZERO,Color("#081227"),0)
	m.label_at(board,"GPT-DOUG  /  NQ    +    SIGNAL PATH",Vector3(0,0.39,0.04),GOLD,0.0028)
	m.box(board,Vector3(2.46,0.009,0.01),Vector3(0,0.1,0.04),BLUE,0,1)
	for i in 4:
		var x = (i-1.5)*0.82
		beacons.append(m.sphere(board,0.052,Vector3(x,0.1,0.1),BLUE,0,2))
		m.label_at(board,ROLES[i]+"\n"+JOBS[i],Vector3(x,-0.115,0.05),PEARL,0.0027)
	packet = m.sphere(board,0.065,Vector3.ZERO,GOLD,0,2)
	readout = m.label_at(board,"",Vector3(0,-0.39,0.05),GOLD,0.0025)
	board.hide()

func show_agents():
	board.visible = not board.visible
	update_board()

func update_board():
	if not board.visible: return
	var t = minf(phase*2.0,3.0)
	packet.visible = phase<2.1
	packet.position = Vector3((t-1.5)*0.82,0.1,0.19)
	for i in 4:
		beacons[i].scale = Vector3.ONE*(1.4 if packet.visible and roundi(t)==i else 1.0)
	readout.text = NAMES[station]+"  /  "+signal_text+"  /  "+str(3+station if repaired & (1<<station) else progress)+" of "+str(3+station)
