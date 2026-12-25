extends RefCounted
## Deterministic, bounded scenario evaluator. No physical action or model updates.

const ZONES = [
	{"name":"Pacific coast", "code":"PAC", "ground":Color("#425e60"), "sky":Color("#527290"), "ridge":Color("#243843"), "seed":711, "task":"Inspect weather sensors"},
	{"name":"Desert research basin", "code":"DSR", "ground":Color("#78604c"), "sky":Color("#bb8f72"), "ridge":Color("#4d3d39"), "seed":194, "task":"Survey research stations"},
	{"name":"Alpine observatory", "code":"ALP", "ground":Color("#667276"), "sky":Color("#6d9ab1"), "ridge":Color("#374c5b"), "seed":928, "task":"Verify science equipment"},
	{"name":"Orbital habitat", "code":"ORB", "ground":Color("#303a49"), "sky":Color("#101423"), "ridge":Color("#242e3a"), "seed":547, "task":"Inspect life-support replicas"},
]
const ASSETS = [
	{"name":"IX RELIEF ROVER", "speed":9.0, "drain":0.20, "color":Color("#6bc8bd")},
	{"name":"ATLAS SERVICE MECH", "speed":5.8, "drain":0.27, "color":Color("#d4a16b")},
	{"name":"ZYRA FIELD ANDROID", "speed":7.0, "drain":0.16, "color":Color("#9fbaee")},
]
const STATIONS = [Vector3(-19,0,-24),Vector3(24,0,-38),Vector3(-29,0,19),Vector3(30,0,26)]
const HOME = Vector3(0,0,0)
const MAX_LOG = 120
var zone = 0
var asset = 0
var energy = 100.0
var elapsed = 0.0
var completed: Array[int] = []
var score = 0
var wins = 0
var current_route = 0
var audit: Array[Dictionary] = []
var quality = 2
var slow_ticks = 0
var fast_ticks = 0
var finished = false
var speed_scale = 1.0
var drain_scale = 1.0

func reset(next_zone: int, next_asset: int) -> void:
	zone = posmod(next_zone, ZONES.size())
	asset = posmod(next_asset, ASSETS.size())
	energy = 100
	elapsed = 0
	completed.clear()
	score = 0
	current_route = 0
	finished = false
	record("Scenario ready")

func record(event: String) -> void:
	audit.push_back({"event":event,"zone":ZONES[zone].code,"sim_seconds":round(elapsed * 10) / 10,"energy":round(energy * 10) / 10})
	if audit.size() > MAX_LOG:
		audit.pop_front()

func choose_candidate(distance: float) -> Dictionary:
	var candidate = {"speed":0.0,"cost":0.0,"eta":0.0,"score":-1.0}
	for factor in [0.45,0.65,0.85,1.0]:
		var speed: float = ASSETS[asset].speed * speed_scale * factor
		var eta: float = distance / speed
		var cost: float = distance * ASSETS[asset].drain * drain_scale * (0.7 + factor * factor * 0.3)
		if cost + 8.0 > energy:
			continue
		var value: float = 100.0 - cost - eta * 0.3
		if value > candidate.score:
			candidate = {"speed":speed,"cost":cost,"eta":eta,"score":value}
	return candidate

func advance(dt: float, distance: float) -> void:
	var step = clampf(dt,0,0.25)
	elapsed += step
	energy = clampf(energy - maxf(distance,0) * ASSETS[asset].drain * drain_scale,0,100)

func interact(pos: Vector3) -> String:
	if finished:
		if pos.length() <= 7.0:
			energy = 100
			return "Base recharged · free roam"
		return "Survey complete · continue free roam"
	for i in STATIONS.size():
		if pos.distance_to(STATIONS[i]) <= 6.0:
			if i in completed:
				return "Already inspected"
			if energy < 1:
				return "Return to base for recharge"
			completed.append(i)
			score += 250
			record("Station %d verified" % (i+1))
			return "Station %d verified · %d/4" % [i+1,completed.size()]
	if pos.length() <= 7.0:
		energy = 100
		if completed.size() == STATIONS.size():
			finished = true
			wins += 1
			score += 500
			record("All checks complete; home")
			return "Scenario complete +500"
		record("Base recharge")
		return "Recharged at base"
	return "Move within 6m of a station, or return to base"

func adapt(fps: float) -> bool:
	if fps < 45:
		slow_ticks += 1
		fast_ticks = 0
	elif fps > 75:
		fast_ticks += 1
		slow_ticks = 0
	else:
		slow_ticks = 0
		fast_ticks = 0
	var previous = quality
	if slow_ticks >= 3:
		quality = maxi(0,quality-1)
		slow_ticks = 0
	elif fast_ticks >= 6:
		quality = mini(2,quality+1)
		fast_ticks = 0
	if quality != previous:
		record("Adaptive visual detail %d" % quality)
	return quality != previous

func snapshot() -> Dictionary:
	var assets: Array = []
	for a in ASSETS:
		assets.append({"id":a.name,"kind":"simulated_robot"})
	var nodes: Array = [{"id":"CL1","kind":"simulation"},{"id":"NQ","kind":"deterministic_evaluator"},{"id":"SKYDIVE","kind":"public_data"},{"id":"ZONE-"+ZONES[zone].code,"kind":"fictional_zone"}]
	nodes.append_array(assets)
	var edges = [{"from":"NQ","to":"CL1","type":"evaluates"},{"from":"CL1","to":"ZONE-"+ZONES[zone].code,"type":"contains"},{"from":"SKYDIVE","to":"CL1","type":"informs_display"}]
	for a in assets:
		edges.append({"from":"CL1","to":a.id,"type":"simulates"})
	return {"schema":1,"mode":"simulation","zone":zone,"asset":asset,"energy":energy,"completed":completed.duplicate(),"score":score,"wins":wins,"finished":finished,"audit":audit.duplicate(true),"nodes":nodes,"edges":edges}
