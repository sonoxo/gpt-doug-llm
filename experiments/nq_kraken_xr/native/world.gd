extends Node3D
## Original procedural terrain and robotic assets. All coordinates are fictional.

const REGION_RADIUS = 108.0
var mats: Dictionary = {}
var light: DirectionalLight3D
var env: WorldEnvironment
var detail_nodes: Array[Node3D] = []
var station_lamps: Array[MeshInstance3D] = []
var drones: Array[Node3D] = []
var zone_root: Node3D
var ground_color: Color
var ground_textures: Dictionary = {}

func material(color: Color, metallic: float = 0.0, glow: float = 0.0) -> StandardMaterial3D:
	var key = "%s/%s/%s" % [color,metallic,glow]
	if mats.has(key):
		return mats[key]
	var m = StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metallic
	m.roughness = 0.58
	if glow > 0:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = glow
	mats[key] = m
	return m

func mesh(parent: Node3D, shape: Mesh, pos: Vector3, color: Color, metallic: float = 0, glow: float = 0) -> MeshInstance3D:
	var node = MeshInstance3D.new()
	node.mesh = shape
	node.material_override = material(color,metallic,glow)
	node.position = pos
	parent.add_child(node)
	return node

func box(parent: Node3D, size: Vector3, pos: Vector3, color: Color, metallic: float = 0, glow: float = 0) -> MeshInstance3D:
	var shape = BoxMesh.new()
	shape.size = size
	return mesh(parent,shape,pos,color,metallic,glow)

func cylinder(parent: Node3D, radius: float, height: float, pos: Vector3, color: Color, metallic: float = 0, glow: float = 0) -> MeshInstance3D:
	var shape = CylinderMesh.new()
	shape.top_radius = radius
	shape.bottom_radius = radius
	shape.height = height
	shape.radial_segments = 12
	return mesh(parent,shape,pos,color,metallic,glow)

func sphere(parent: Node3D, radius: float, pos: Vector3, color: Color, metallic: float = 0, glow: float = 0) -> MeshInstance3D:
	var shape = SphereMesh.new()
	shape.radius = radius
	shape.height = radius * 2
	shape.radial_segments = 12
	shape.rings = 6
	return mesh(parent,shape,pos,color,metallic,glow)

func label_at(parent: Node3D, words: String, pos: Vector3, tint: Color = Color("#9dece3"), px: float = 0.012) -> Label3D:
	var entry = Label3D.new()
	entry.text = words
	entry.position = pos
	entry.pixel_size = px
	entry.font_size = 36
	entry.outline_size = 5
	entry.modulate = tint
	entry.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	parent.add_child(entry)
	return entry

func setup(zone: Dictionary, index: int, stations: Array) -> void:
	if is_instance_valid(zone_root):
		remove_child(zone_root)
		zone_root.queue_free()
	detail_nodes.clear()
	station_lamps.clear()
	drones.clear()
	zone_root = Node3D.new()
	add_child(zone_root)
	ground_color = zone.ground
	var rng = RandomNumberGenerator.new()
	rng.seed = zone.seed
	lighting(zone,index)
	terrain(zone,rng,index)
	base()
	for i in stations.size():
		station(stations[i],i)
		road(Vector3.ZERO,stations[i])
	# A set of distant original structures, never representing actual facilities.
	for i in 12:
		var angle = TAU * float(i) / 12
		var pos = Vector3(sin(angle),0,cos(angle))*62
		var tower = Node3D.new()
		tower.position = pos
		zone_root.add_child(tower)
		habitat(tower,rng,3 + i % 4)
	for i in 3:
		var d = Node3D.new()
		zone_root.add_child(d)
		box(d,Vector3(1.9,0.35,1.05),Vector3.ZERO,Color("#354a52"),0.7)
		box(d,Vector3(0.8,0.18,0.5),Vector3(0,0.15,0),Color("#64cbc6"),0.5,0.8)
		for x in [-1.15,1.15]:
			cylinder(d,0.42,0.13,Vector3(x,0,0),Color("#acb7ba"),0.6)
			cylinder(d,0.32,0.14,Vector3(x,0.06,0),Color("#22383e"),0.6)
		label_at(d,"SERVICE / %02d" % (i+1),Vector3(0,0.7,0),Color("#9dece3"),0.007)
		drones.append(d)

func lighting(zone: Dictionary,index: int) -> void:
	if not is_instance_valid(env):
		env = WorldEnvironment.new()
		add_child(env)
		light = DirectionalLight3D.new()
		add_child(light)
		light.shadow_enabled = true
		light.directional_shadow_max_distance = 65
		light.rotation_degrees = Vector3(-42,-28,0)
	var sky_mat = ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = zone.sky.darkened(0.48)
	sky_mat.sky_horizon_color = zone.sky.lightened(0.2)
	sky_mat.ground_bottom_color = zone.ground.darkened(0.6)
	sky_mat.ground_horizon_color = zone.ground.lightened(0.35)
	var sky = Sky.new()
	sky.sky_material = sky_mat
	var e = Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = zone.sky.lightened(0.4)
	e.ambient_light_energy = 0.8
	e.fog_enabled = index != 3
	e.fog_light_color = zone.sky
	e.fog_density = 0.006
	env.environment = e
	light.light_color = Color("#ffe6bf") if index != 3 else Color("#c0dbff")
	light.light_energy = 1.2

func terrain(zone: Dictionary,rng: RandomNumberGenerator,index: int) -> void:
	# Flat central travel area and contoured geometry around the horizon.
	var surface = SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n = 60
	var stride = 4.0
	for ix in range(n):
		for iz in range(n):
			var x = (ix-n/2.0)*stride
			var z = (iz-n/2.0)*stride
			var a = land_height(x,z,zone.seed)
			var b = land_height(x+stride,z,zone.seed)
			var c = land_height(x,z+stride,zone.seed)
			var d = land_height(x+stride,z+stride,zone.seed)
			for p in [Vector3(x,a,z),Vector3(x+stride,b,z),Vector3(x,c,z+stride),Vector3(x+stride,b,z),Vector3(x+stride,d,z+stride),Vector3(x,c,z+stride)]:
				var value = rng.randf_range(-0.045,0.045)
				var tint: Color = zone.ground.lightened(maxf(value,0)).darkened(maxf(-value,0))
				surface.set_color(tint)
				surface.set_uv(Vector2(p.x,p.z)*0.18)
				surface.add_vertex(p)
	surface.generate_normals()
	var ground = MeshInstance3D.new()
	ground.mesh = surface.commit()
	var mt = StandardMaterial3D.new()
	mt.vertex_color_use_as_albedo = true
	mt.roughness = 1
	mt.albedo_texture = ground_texture(index)
	mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	ground.material_override = mt
	zone_root.add_child(ground)
	# Instancing keeps the surrounding environment bounded and inexpensive.
	for group in 3:
		var s = CylinderMesh.new()
		s.top_radius = 0.12 if group == 0 else 0.7
		s.bottom_radius = 1.0 if group == 0 else 1.8
		s.height = 3.6 if group==0 else 1.0
		s.radial_segments = 6
		s.material = material(zone.ridge.lightened(group*0.09))
		var mm = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = s
		mm.instance_count = 90
		for i in 90:
			var ang = rng.randf_range(0,TAU)
			var r = rng.randf_range(49,102)
			var x = cos(ang)*r
			var z = sin(ang)*r
			var scale_factor = rng.randf_range(0.45,2.0)
			var p = Vector3(x,land_height(x,z,zone.seed)+0.5*scale_factor,z)
			var basis = Basis(Vector3.UP,ang).scaled(Vector3.ONE*scale_factor)
			mm.set_instance_transform(i,Transform3D(basis,p))
		var inst = MultiMeshInstance3D.new()
		inst.multimesh = mm
		inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		zone_root.add_child(inst)
		detail_nodes.append(inst)
	if index == 3:
		# Artistic celestial scenery, not an astronomical reconstruction.
		sphere(zone_root,18,Vector3(-53,48,-105),Color("#698fb3"),0.2,0.25)
		var ring = TorusMesh.new()
		ring.inner_radius = 23
		ring.outer_radius = 24
		ring.rings = 32
		ring.ring_segments = 12
		var rr = mesh(zone_root,ring,Vector3(-53,48,-105),Color("#bbc1d5"),0,0.15)
		rr.rotation_degrees = Vector3(21,0,32)

func ground_texture(index: int) -> ImageTexture:
	# Four small seamless original material tiles, generated locally and cached.
	if ground_textures.has(index):
		return ground_textures[index]
	var image = Image.create(128,128,false,Image.FORMAT_RGB8)
	var random = RandomNumberGenerator.new()
	random.seed = 1821+index
	for y in 128:
		for x in 128:
			var u = TAU*float(x)/128
			var v = TAU*float(y)/128
			var grains = 0.83+0.08*sin(u*7+cos(v*5))+0.04*cos(v*13+sin(u*11))+random.randf_range(-0.05,0.05)
			if index==3 and (x%32<2 or y%32<2):
				grains *= 0.65
			image.set_pixel(x,y,Color(grains,grains,grains))
	image.generate_mipmaps()
	var texture = ImageTexture.create_from_image(image)
	ground_textures[index] = texture
	return texture

func land_height(x: float,z: float,seed: int) -> float:
	var r = Vector2(x,z).length()
	var scale = smoothstep(49.0,103.0,r)
	return scale*(4.0 + sin(x*0.07+seed)*3.0 + cos(z*0.09)*3.1 + sin((x+z)*0.13)*1.5)

func road(a: Vector3,b: Vector3) -> void:
	var mid = (a+b)/2
	var segment = box(zone_root,Vector3(5.8,0.07,a.distance_to(b)),mid+Vector3(0,0.035,0),Color("#29363d"))
	segment.rotation.y = atan2(b.x-a.x,b.z-a.z)
	for side in [-1.0,1.0]:
		var rim = box(zone_root,Vector3(0.16,0.10,a.distance_to(b)),mid+Vector3(0,0.08,0)+Vector3(side*2.77,0,0).rotated(Vector3.UP,segment.rotation.y),Color("#627b80"),0.35)
		rim.rotation.y = segment.rotation.y
	for i in range(1,9):
		var p = a.lerp(b,i/9.0)
		var stripe = box(zone_root,Vector3(0.09,0.025,1.5),p+Vector3(0,0.09,0),Color("#b6bfaa"),0,0.16)
		stripe.rotation.y = segment.rotation.y

func base() -> void:
	cylinder(zone_root,8,0.2,Vector3.ZERO,Color("#253139"),0.5)
	cylinder(zone_root,6.8,0.12,Vector3(0,0.14,0),Color("#3a535a"),0.35)
	for i in 12:
		var a = TAU*i/12.0
		box(zone_root,Vector3(0.15,0.09,1),Vector3(sin(a)*7.1,0.2,cos(a)*7.1),Color("#d1f6d8"),0,0.5).rotation.y = a
	label_at(zone_root,"XUNIA / OPERATIONS HUB",Vector3(0,3.8,0),Color("#a9f0d3"),0.016)
	for x in [-8.0,8.0]:
		box(zone_root,Vector3(1,4,1),Vector3(x,2,1),Color("#293e48"),0.6)
		box(zone_root,Vector3(0.2,3,0.15),Vector3(x,2,1.56),Color("#73d9e6"),0.2,0.8)
	box(zone_root,Vector3(17,0.7,1.3),Vector3(0,4,1),Color("#354951"),0.65)

func station(p: Vector3,i: int) -> void:
	var node = Node3D.new()
	node.position = p
	zone_root.add_child(node)
	cylinder(node,4.6,0.15,Vector3(0,0.07,0),Color("#253941"),0.4)
	cylinder(node,2.2,0.4,Vector3(0,0.3,0),Color("#58656b"),0.6)
	for x in [-1.3,1.3]:
		box(node,Vector3(0.8,2.4,0.9),Vector3(x,1.4,0),Color("#889b9d"),0.5)
		box(node,Vector3(0.16,1.4,0.2),Vector3(x,1.5,0.5),Color("#73ccdd"),0.4,0.6)
	box(node,Vector3(3.3,0.5,1.3),Vector3(0,2.6,0),Color("#334850"),0.5)
	var lamp = sphere(node,0.39,Vector3(0,3.15,0),Color("#f8bf6c"),0,1.4)
	station_lamps.append(lamp)
	label_at(node,"SCIENCE STATION %02d" % (i+1),Vector3(0,4.0,0))
	for x in [-2.9,2.9]:
		var panel = box(node,Vector3(1.6,0.10,2.4),Vector3(x,1.05,0),Color("#243e69"),0.6)
		panel.rotation_degrees.z = 23
		cylinder(node,0.15,1,Vector3(x,0.5,0),Color("#8a989a"),0.5)

func habitat(node: Node3D,rng: RandomNumberGenerator,levels: int) -> void:
	var h = levels*2.5
	var c = Color("#405965").lightened(rng.randf_range(0,0.16))
	box(node,Vector3(5,h,4),Vector3(0,h/2,0),c,0.4)
	box(node,Vector3(5.6,0.35,4.6),Vector3(0,h+0.2,0),Color("#b0a795"),0.3)
	for floor in levels:
		box(node,Vector3(4.2,0.5,0.05),Vector3(0,floor*2.5+1.2,2.03),Color("#274650"),0.2,0.45)
		box(node,Vector3(0.06,0.5,3.2),Vector3(2.53,floor*2.5+1.2,0),Color("#274650"),0.2,0.45)
	cylinder(node,0.12,2.2,Vector3(0,h+1,0),Color("#94a3ad"),0.5)
	sphere(node,0.17,Vector3(0,h+2.1,0),Color("#a2f1d8"),0,1.0)

func update_world(seconds: float,completed: Array[int],quality: int) -> void:
	for i in station_lamps.size():
		station_lamps[i].material_override = material(Color("#74f4ba") if i in completed else Color("#f8bf6c"),0,1.4)
	for i in drones.size():
		var a = seconds*0.17+i*TAU/3
		drones[i].position = Vector3(cos(a)*18,5.5+sin(a*3)*0.6,sin(a)*18)
		drones[i].rotation.y = -a
	for i in detail_nodes.size():
		detail_nodes[i].visible = i <= quality
	light.shadow_enabled = quality > 0

func make_robot(index: int,color: Color) -> Node3D:
	var root = Node3D.new()
	var dark = Color("#223039")
	var alloy = Color("#9ba7ae")
	var luminous = color.lightened(0.35)
	if index == 0:
		box(root,Vector3(3.1,0.9,4.3),Vector3(0,0.94,0),color,0.6)
		box(root,Vector3(2.2,0.65,2.2),Vector3(0,1.66,0.4),alloy,0.6)
		var glass = box(root,Vector3(2.0,0.5,1.3),Vector3(0,1.88,-0.45),Color("#193647"),0.55)
		glass.rotation_degrees.x = -10
		for x in [-1.57,1.57]:
			for z in [-1.45,1.45]:
				var wheel = cylinder(root,0.74,0.57,Vector3(x,0.70,z),dark,0.1)
				wheel.rotation_degrees.z = 90
				var hub = cylinder(root,0.34,0.61,Vector3(x,0.70,z),alloy,0.7)
				hub.rotation_degrees.z = 90
			box(root,Vector3(0.13,0.22,3.4),Vector3(x,1.22,0),luminous,0,0.45)
		box(root,Vector3(2.8,0.22,0.2),Vector3(0,1.0,-2.2),luminous,0,0.75)
		cylinder(root,0.1,0.8,Vector3(0,2.25,0.75),alloy,0.5)
		sphere(root,0.22,Vector3(0,2.72,0.75),luminous,0.2,0.8)
	else:
		var tall = 1.35 if index == 1 else 1.0
		var w = 1.0 if index == 1 else 0.74
		for x in [-0.52,0.52]:
			var p = x*w
			box(root,Vector3(0.66,0.27,0.94)*w,Vector3(p,0.15,0),alloy,0.75)
			box(root,Vector3(0.52,0.85*tall,0.58)*w,Vector3(p,0.70*tall,0.12),color,0.6)
			sphere(root,0.31*w,Vector3(p,1.17*tall,0.03),dark,0.6)
			box(root,Vector3(0.61,0.87*tall,0.61)*w,Vector3(p,1.62*tall,0.04),alloy,0.7)
		box(root,Vector3(1.45*w,0.40,0.74),Vector3(0,2.04*tall,0),dark,0.5)
		box(root,Vector3(1.65*w,1.0*tall,0.85),Vector3(0,2.65*tall,0),color,0.7)
		for rib in 4:
			box(root,Vector3(1.32*w,0.07,0.13),Vector3(0,(2.25+rib*0.19)*tall,-0.48),alloy,0.6)
		sphere(root,0.27,Vector3(0,2.72*tall,-0.52),luminous,0.3,0.8)
		for x in [-1.02,1.02]:
			sphere(root,0.39*w,Vector3(x*w,2.93*tall,0),alloy,0.7)
			box(root,Vector3(0.46,0.72*tall,0.49)*w,Vector3(x*w,2.46*tall,0.03),color,0.6)
			sphere(root,0.22*w,Vector3(x*w,2.08*tall,0),dark,0.5)
			box(root,Vector3(0.48,0.63*tall,0.5)*w,Vector3(x*w,1.71*tall,-0.07),alloy,0.7)
			box(root,Vector3(0.36,0.25,0.38)*w,Vector3(x*w,1.23*tall,-0.07),dark,0.5)
		cylinder(root,0.19*w,0.21,Vector3(0,3.21*tall,0),dark,0.5)
		box(root,Vector3(0.79*w,0.61*tall,0.7),Vector3(0,3.58*tall,0),alloy,0.65)
		box(root,Vector3(0.63*w,0.17,0.12),Vector3(0,3.63*tall,-0.39),luminous,0.3,1.0)
		box(root,Vector3(0.53*w,0.20,0.10),Vector3(0,3.36*tall,-0.40),dark,0.6)
	return root
