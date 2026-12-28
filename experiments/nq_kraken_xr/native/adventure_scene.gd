extends Node3D
## Decorative, original quest locations. No real-world facilities.
const RPG = preload("res://adventure.gd")
const COLORS = [Color("#e0bb7d"),Color("#91dafa"),Color("#8febae")]
var markers: Array[Node3D] = []
var cache_labels: Array[Label3D] = []
var cache_payloads: Array[Node3D] = []
var steward_label: Label3D
var shop_label: Label3D
var relief: Node3D
var waypoint: Node3D
var steward: Node3D
var beacon: MeshInstance3D

func build(terrain: Node,adventure: RefCounted,zone: int) -> void:
	for i in 4:
		var node = Node3D.new()
		node.position = RPG.CACHE_POS[i]
		add_child(node)
		markers.append(node)
		var tone = COLORS[RPG.CACHE_KIND[i]]
		terrain.cylinder(node,2.0,0.17,Vector3(0,0.1,0),Color("#29404a"),0.45)
		terrain.cylinder(node,1.5,0.13,Vector3(0,0.23,0),tone,0.5,0.28)
		var payload = Node3D.new()
		node.add_child(payload)
		cache_payloads.append(payload)
		terrain.box(payload,Vector3(1.8,1.25,1.25),Vector3(0,0.9,0),Color("#62717c"),0.5)
		for x in [-0.65,0.65]:
			terrain.box(payload,Vector3(0.14,1.3,1.3),Vector3(x,0.9,0),tone,0.5,0.4)
		terrain.box(payload,Vector3(1.1,0.18,0.07),Vector3(0,1.03,0.66),tone,0,0.8)
		var ring = TorusMesh.new()
		ring.inner_radius = 0.33
		ring.outer_radius = 0.46
		ring.ring_segments = 10
		ring.rings = 16
		terrain.mesh(payload,ring,Vector3(0,2.1,0),tone,0.3,0.8)
		cache_labels.append(terrain.label_at(node,"",Vector3(0,3,0),tone,0.011))
	var guild = Node3D.new()
	guild.position = RPG.GUILD_POS
	add_child(guild)
	terrain.cylinder(guild,3.6,0.18,Vector3.ZERO,Color("#35464d"),0.4)
	terrain.box(guild,Vector3(5,0.45,3),Vector3(0,3.5,-0.8),Color("#577e80"),0.4)
	for x in [-2.2,2.2]:
		terrain.box(guild,Vector3(0.3,3.3,0.35),Vector3(x,1.7,-1.7),Color("#91cdb6"),0.4)
	steward = terrain.make_robot(2,Color("#e8c17f"))
	steward.position = Vector3(0,0,0)
	guild.add_child(steward)
	steward_label = terrain.label_at(guild,"",Vector3(0,4.55,0),Color("#ffdda0"),0.012)
	var shop = Node3D.new()
	shop.position = RPG.WORKSHOP_POS
	add_child(shop)
	terrain.box(shop,Vector3(5.6,0.18,5),Vector3(0,0.12,0),Color("#29404a"),0.4)
	for x in [-2.3,2.3]:
		terrain.box(shop,Vector3(0.3,2.8,0.4),Vector3(x,1.45,-1.8),Color("#8195b0"),0.5)
	terrain.box(shop,Vector3(5.2,0.35,2.4),Vector3(0,2.9,-1.3),Color("#40566a"),0.6)
	terrain.box(shop,Vector3(2.1,0.8,1.1),Vector3(0,0.6,-0.8),Color("#748c9e"),0.5)
	terrain.sphere(shop,0.42,Vector3(0,1.55,-0.8),Color("#9fc5ff"),0.4,0.9)
	shop_label = terrain.label_at(shop,"",Vector3(0,3.6,0),Color("#9fc5ff"),0.012)
	# Contract completion commissions a visible fictional resource depot.
	relief = Node3D.new()
	relief.position = Vector3(34,0,-15)
	add_child(relief)
	terrain.box(relief,Vector3(6,0.2,7),Vector3(0,0.1,0),Color("#324a4e"),0.4)
	for x in [-1.6,1.6]:
		terrain.box(relief,Vector3(2.5,2.0,5),Vector3(x,1.1,0),Color("#749e99"),0.4)
		terrain.box(relief,Vector3(2.35,0.23,4.8),Vector3(x,2.2,0),Color("#367e7a"),0.45)
		terrain.box(relief,Vector3(0.75,1.4,0.1),Vector3(x,0.9,2.54),Color("#91d7aa"),0.2,0.3)
	terrain.label_at(relief,"COMMUNITY RELIEF DEPOT",Vector3(0,3.2,0),Color("#abefd0"),0.013)
	waypoint = Node3D.new()
	add_child(waypoint)
	var halo = TorusMesh.new()
	halo.inner_radius = 0.7
	halo.outer_radius = 0.9
	halo.rings = 24
	halo.ring_segments = 8
	beacon = terrain.mesh(waypoint,halo,Vector3(0,6,0),Color("#fce6a2"),0.2,0.85)
	refresh(adventure,zone)

func refresh(adventure: RefCounted,zone: int) -> void:
	for i in 4:
		var taken: bool = adventure.has_cache(zone,i)
		cache_payloads[i].visible = not taken
		cache_labels[i].text = ("RECOVERED" if taken else adventure.cache_name(i).to_upper())
	steward_label.text = ["GUILD STEWARD / FIELD SUPPLIES","GUILD STEWARD / RENEWAL","GUILD STEWARD / COMPLETE"][adventure.quest_stage[zone]]
	shop_label.text = "WORKSHOP / "+("GEAR COMPLETE" if adventure.gear>=RPG.GEAR.size() else RPG.GEAR[adventure.gear].name.to_upper())
	relief.visible = adventure.quest_stage[zone]>=2

func animate(position: Vector3,goal: Vector3,seconds: float) -> void:
	waypoint.position = goal
	beacon.position.y = 6.5+sin(seconds*2)*0.25
	beacon.rotation.y = seconds*1.1
	var diff = position-steward.global_position
	if diff.length()<16 and diff.length()>0.1:
		steward.rotation.y = atan2(-diff.x,-diff.z)
