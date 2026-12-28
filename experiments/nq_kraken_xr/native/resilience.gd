extends RefCounted
## Deterministic historian and bounded what-if evaluator for fictional services.
const Civ = preload("res://civilization.gd")
const IoT = preload("res://iot.gd")
const HORIZONS = [1,7,14,30]
const METRICS = IoT.SERVICES
var history: Array = []
var journal: Array = []
var state: Array = []
var day = -1
var cache: Dictionary = {}

func empty_series() -> Array:
	var result: Array = []
	for region in 4:
		var row: Array = []
		for metric in METRICS:
			row.append([])
		result.append(row)
	return result

func append_state(series: Array, cities: Array) -> void:
	for region in 4:
		for m in METRICS.size():
			series[region][m].append(int(cities[region][METRICS[m]]))

func sync(civ) -> bool:
	var next_journal: Array = civ.checkpoint().journal
	if day==civ.day and next_journal==journal and state==civ.settlements and not history.is_empty():
		return true
	var replay = Civ.new()
	var next = empty_series()
	append_state(next,replay.settlements)
	if next_journal.size()>Civ.LIMIT or next_journal.size()!=civ.day:
		invalidate()
		return false
	for step in next_journal:
		if not replay.advance(step):
			invalidate()
			return false
		append_state(next,replay.settlements)
	if replay.settlements!=civ.settlements:
		invalidate()
		return false
	day = replay.day
	history = next
	journal = next_journal.duplicate()
	state = replay.settlements.duplicate(true)
	cache.clear()
	return true

func invalidate() -> void:
	day = -1
	history.clear()
	journal.clear()
	state.clear()
	cache.clear()

func score(cities: Array) -> Dictionary:
	var sum = 0.0
	var weakest = 100
	for city in cities:
		for metric in METRICS:
			var value = int(city[metric])
			sum += value
			weakest = mini(weakest,value)
	var average = sum/16.0
	return {"average":average,"weakest":weakest,"score":0.7*average+0.3*weakest}

func previews(civ, horizon: int) -> Array:
	if not horizon in HORIZONS or not sync(civ):
		return []
	if cache.has(horizon):
		return cache[horizon].duplicate(true)
	var steps = mini(horizon,Civ.LIMIT-day)
	var options: Array = []
	for i in Civ.POLICIES.size():
		var cities = state.duplicate(true)
		var series = empty_series()
		append_state(series,cities)
		for step in steps:
			for region in 4:
				cities[region] = civ.transition(cities[region],i)
			append_state(series,cities)
		var result = score(cities)
		result.policy = i
		result.steps = steps
		result.series = series
		result.mode = "SIMULATED WHAT-IF"
		options.append(result)
	cache[horizon] = options
	return options.duplicate(true)

func best(options: Array) -> int:
	if options.is_empty() or options[0].steps==0:
		return -1
	var selected = 0
	for i in options.size():
		if options[i].score>options[selected].score:
			selected = i
	return selected

func trend(region: int, metric: int) -> Dictionary:
	if day<0 or region<0 or region>=4 or metric<0 or metric>=METRICS.size():
		return {}
	var series: Array = history[region][metric]
	var previous = series[maxi(0,series.size()-8)]
	var current = int(series.back())
	var delta = current-int(previous)
	return {"current":current,"change":delta,"days":mini(day,7),"state":"LOW" if current<35 else ("DECLINING" if delta<=-10 else ("WATCH" if current<60 else "NOMINAL"))}

func sparkline(values: Array) -> String:
	var out = ""
	var symbols = " .:-=+*#%@"
	for i in range(maxi(0,values.size()-16),values.size()):
		out += symbols[clampi(int(float(values[i])*9/100),0,9)]
	return out

func summary(civ, region: int, metric: int, horizon: int) -> String:
	var options = previews(civ,horizon)
	if options.is_empty():
		return "RESILIENCE LAB · history unavailable"
	var t = trend(region,metric)
	var recommendation = best(options)
	var series: Array = history[region][metric]
	var next = options[civ.policy]
	var result = "%s / %s · SIM ONLY\nDay %03d · index %d · %s\nLast %d days: %+d · [%s]\n" % [civ.settlements[region].name,IoT.CAPTIONS[metric],day,t.current,t.state,t.days,t.change,sparkline(series)]
	if recommendation<0:
		return result+"Simulation horizon reached"
	return result+"What-if %d days · selected %d → %d\nNQ best: %s (%.1f/100)\nL/R grips: metric / horizon; no apply" % [next.steps,t.current,next.series[region][metric].back(),Civ.POLICIES[recommendation],options[recommendation].score]

func ontology(civ) -> Dictionary:
	var objects: Array = []
	var links: Array = []
	if not sync(civ):
		return {"objects":objects,"links":links}
	objects.append({"id":"sim:resilience:lab","type":"SimulationResilienceLab","properties":{"day":day,"mode":"SIMULATED","scope":"read-only history and what-if; no physical forecasts","score_formula":"0.7 * mean all 16 indices + 0.3 * weakest index"}})
	links.append({"type":"hasResilienceLab","from":"sim:world:super-reality","to":"sim:resilience:lab"})
	for region in 4:
		for m in METRICS.size():
			var sensor = "sim:iot:%d:%s" % [region,METRICS[m]]
			var id = sensor+":history"
			objects.append({"id":id,"type":"SimulatedSensorHistory","properties":{"start_day":0,"end_day":day,"unit":"sim index / 100","samples":history[region][m].duplicate(),"mode":"SIMULATED"}})
			links.append({"type":"hasHistory","from":sensor,"to":id})
	for option in previews(civ,7):
		var id = "sim:resilience:preview:%d" % option.policy
		objects.append({"id":id,"type":"SimulatedPolicyPreview","properties":{"policy":Civ.POLICIES[option.policy],"base_day":day,"preview_days":option.steps,"mean_index":option.average,"weakest_index":option.weakest,"score":option.score,"mode":"SIMULATED WHAT-IF"}})
		links.append({"type":"evaluatesPreview","from":"sim:resilience:lab","to":id})
	return {"objects":objects,"links":links}
