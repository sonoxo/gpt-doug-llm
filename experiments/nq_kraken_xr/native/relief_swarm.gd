extends RefCounted
## A finite, fictional civilian delivery simulation; no real devices or network.
const NQ = preload("res://nq.gd")
const NAMES = ["Aster","Nova","Mica"]
const SERVICES = ["Water sample","Habitat parts","Medical supplies"]
const SPEEDS = [7.5,9.0,6.5]
const DRAINS = [0.42,0.55,0.32]
const PROFILES = ["Conserve","Balanced","Swift"]
const FACTORS = [0.65,0.82,1.0]
const WEIGHTS = [0.15,0.8,2.5]
const PERMUTATIONS = [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]]
const ENERGY_LIMIT = 78.0
var profile = 1
var completed: Array[int] = []
var zone = -1
var active: Dictionary = {}
var elapsed = 0.0

func station_for(region: int,service: int) -> Vector3:
	return NQ.STATIONS[posmod(region+service,NQ.STATIONS.size())]

func evaluate(region: int,mode: int) -> Dictionary:
	if region<0 or region>=4 or mode<0 or mode>=PROFILES.size():
		return {}
	var best: Dictionary = {}
	var evaluations = 0
	var improvements = 0
	# RSI compares bounded candidate plans, never rewrites code or runs external actions.
	for assignment in PERMUTATIONS:
		for factor in FACTORS:
			evaluations += 1
			var rows: Array = []
			var total = 0.0
			var duration = 0.0
			for agent in 3:
				var service: int = assignment[agent]
				var goal = station_for(region,service)
				var distance = 2.0*goal.length()
				var cost = distance*DRAINS[agent]*(0.65+0.35*factor*factor)
				var eta: float = distance/(SPEEDS[agent]*factor)+2.5
				if cost>ENERGY_LIMIT:
					break
				rows.append({"agent":agent,"service":service,"goal":goal,"cost":cost,"eta":eta})
				total += cost
				duration = maxf(duration,eta)
			if rows.size()!=3:
				continue
			var score = total+WEIGHTS[mode]*duration
			if best.is_empty() or score<best.score:
				improvements += 1
				best = {"rows":rows,"cost":total,"duration":duration,"score":score,"factor":factor}
	if not best.is_empty():
		best.evaluations = evaluations
		best.improvements = improvements
	return best

func start(region: int) -> bool:
	if not active.is_empty() or region in completed:
		return false
	var plan = evaluate(region,profile)
	if plan.is_empty():
		return false
	zone = region
	active = plan
	elapsed = 0
	return true

func advance(dt: float) -> void:
	if not active.is_empty() and is_finite(dt) and dt>0:
		elapsed = minf(active.duration,elapsed+minf(dt,0.25))

func ready() -> bool:
	return not active.is_empty() and elapsed>=active.duration

func verify(region: int) -> bool:
	if not ready() or region!=zone or region in completed:
		return false
	completed.append(region)
	cancel()
	return true

func cancel() -> bool:
	var was_active = not active.is_empty()
	zone = -1
	active = {}
	elapsed = 0.0
	return was_active

func pose(agent: int) -> Vector3:
	if active.is_empty() or agent<0 or agent>=3:
		return Vector3.ZERO
	var task = active.rows[agent]
	var leg = (task.eta-2.5)/2.0
	var progress = clampf(elapsed/leg,0,1)
	if elapsed>leg+2.5:
		progress = clampf((task.eta-elapsed)/leg,0,1)
	# Illustrated airborne delivery trip; no physical-world pathfinding.
	var dock = Vector3((agent-1)*2.5,4.5,0)
	return dock.lerp(task.goal+Vector3(0,4.5+agent,0),progress)

func summary(region: int) -> String:
	var count = completed.size()*3
	var text = "NQ SWARM / SIM ONLY  ·  %d/12 deliveries  ·  %d pts" % [count,count*100]
	if region in completed:
		return text+"\nRegional relief verified."
	var plan = active if not active.is_empty() else evaluate(region,profile)
	if plan.is_empty():
		return text+"\nNo eligible plan."
	text += "\n%s · %d candidates · %.1fs · %.0f energy units" % [PROFILES[profile],plan.evaluations,plan.duration,plan.cost]
	for row in plan.rows:
		var state = "PLAN"
		if not active.is_empty():
			state = "RETURNED" if elapsed>=row.eta else ("DELIVERING" if elapsed>=(row.eta-2.5)/2 and elapsed<=(row.eta+2.5)/2 else "IN TRANSIT")
		text += "\n%s / %s · %s"%[NAMES[row.agent],SERVICES[row.service],state]
	if not active.is_empty():
		text += "\nVERIFICATION READY" if ready() else "\n%.1f / %.1fs"%[elapsed,plan.duration]
	return text

func checkpoint() -> Dictionary:
	return {"completed":completed.duplicate()}

func restore_checkpoint(value: Variant) -> bool:
	if not value is Dictionary or not value.get("completed") is Array or value.completed.size()>4:
		return false
	var verified: Array[int] = []
	for v in value.completed:
		if not (v is int or v is float) or not is_finite(float(v)) or v!=floor(v) or v<0 or v>=4 or int(v) in verified:
			return false
		verified.append(int(v))
	completed.assign(verified)
	cancel()
	return true

func ontology() -> Dictionary:
	var nodes: Array = [{"id":"sim:swarm:relief","type":"SimulatedReliefFleet","properties":{"completed_deliveries":completed.size()*3,"scope":"fictional local game only","candidate_count":18}}]
	var links: Array = [{"type":"hasReliefFleet","from":"sim:world:super-reality","to":"sim:swarm:relief"}]
	for a in 3:
		var id = "sim:swarm:agent:%d"%a
		nodes.append({"id":id,"type":"FictionalServiceAgent","properties":{"name":NAMES[a]}})
		links.append({"type":"hasSimulatedAgent","from":"sim:swarm:relief","to":id})
	for r in 4:
		for s in 3:
			var id = "sim:swarm:delivery:%d:%d"%[r,s]
			nodes.append({"id":id,"type":"FictionalReliefDelivery","properties":{"name":SERVICES[s],"verified":r in completed}})
			links.append({"type":"coordinates","from":"sim:swarm:relief","to":id})
			links.append({"type":"servesRegion","from":id,"to":"sim:research:region:%d"%r})
	return {"objects":nodes,"links":links}
