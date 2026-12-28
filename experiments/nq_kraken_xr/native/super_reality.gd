extends RefCounted
## A finite, persistent, fictional multiregion exploration ledger.
const Topics = ["Hydrology","Renewable energy","Ecology","Habitat science"]
const Tiers = ["PIONEER","EXPLORER","PATHFINDER","WORLD ARCHITECT","CONSTELLATION"]
const REGION_COUNT = 4
const TWIN_COUNT = 3
const STATION_COUNT = 4
const TOTAL = REGION_COUNT*TWIN_COUNT*STATION_COUNT
var discoveries: Array[String] = []

func record(zone: int, twin: int, station: int) -> bool:
	if zone<0 or zone>=REGION_COUNT or twin<0 or twin>=TWIN_COUNT or station<0 or station>=STATION_COUNT:
		return false
	var key = "%d:%d:%d" % [zone,twin,station]
	if key in discoveries:
		return false
	discoveries.append(key)
	return true

func regional_count(zone: int) -> int:
	var count = 0
	for key in discoveries:
		if key.begins_with(str(zone)+":"):
			count += 1
	return count

func tier() -> String:
	return Tiers[mini(4, discoveries.size()/12)]

func summary(zone: int) -> String:
	return "SUPER REALITY · %s\nResearch %02d/48 · sector %02d/12\n%s" % [tier(),discoveries.size(),regional_count(zone),"All observatories commissioned" if discoveries.size()==TOTAL else "Inspect stations with all three twins"]

func checkpoint() -> Dictionary:
	return {"discoveries":discoveries.duplicate()}

func restore_checkpoint(data: Variant) -> bool:
	if not data is Dictionary or not data.get("discoveries") is Array or data.discoveries.size()>TOTAL:
		return false
	var candidate: Array[String] = []
	for key in data.discoveries:
		if not key is String or key in candidate:
			return false
		var valid = false
		for z in REGION_COUNT:
			for t in TWIN_COUNT:
				for s in STATION_COUNT:
					if key=="%d:%d:%d" % [z,t,s]:
						valid = true
		if not valid:
			return false
		candidate.append(key)
	discoveries.assign(candidate)
	return true

func ontology() -> Dictionary:
	var objects: Array = [{"id":"sim:world:super-reality","type":"SimulatedWorld","properties":{"name":"SUPER REALITY","rank":tier(),"discovery_count":discoveries.size(),"scope":"fictional"}}]
	var links: Array = [{"type":"hasWorld","from":"sim:civilization:xunia","to":"sim:world:super-reality"}]
	for z in REGION_COUNT:
		var region = "sim:research:region:%d" % z
		objects.append({"id":region,"type":"ResearchRegion","properties":{"index":z,"discoveries":regional_count(z)}})
		links.append({"type":"containsRegion","from":"sim:world:super-reality","to":region})
		links.append({"type":"hostsSettlement","from":region,"to":"sim:city:%d" % z})
		for t in TWIN_COUNT:
			var scenario = "sim:research:scenario:%d:%d" % [z,t]
			objects.append({"id":scenario,"type":"ExplorationScenario","properties":{"region":z,"twin":t}})
			links.append({"type":"hostsScenario","from":region,"to":scenario})
			for s in STATION_COUNT:
				var key = "%d:%d:%d" % [z,t,s]
				if key in discoveries:
					var id = "sim:research:discovery:"+key
					objects.append({"id":id,"type":"Discovery","properties":{"topic":Topics[s],"region":z,"twin":t,"station":s,"mode":"SIMULATED"}})
					links.append({"type":"hasDiscovery","from":scenario,"to":id})
	return {"objects":objects,"links":links}
