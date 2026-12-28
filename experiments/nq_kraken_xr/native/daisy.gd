extends RefCounted
## DAISY: local declarative policy evaluation, not a general-purpose shell.
## No network, external calls, code evaluation or automatic application.
const MAX_COMMANDS = 16

static func run(recipe: String, civ: RefCounted) -> Dictionary:
	if recipe.length()>512:
		return {}
	var lines = recipe.strip_edges().split("\n",false)
	if lines.is_empty() or lines.size()>MAX_COMMANDS:
		return {}
	var candidate = {}
	var evaluations = 0
	var verified = false
	for index in lines.size():
		var line = lines[index]
		match line.strip_edges():
			"COMPARE":
				if evaluations!=0:
					return {}
				for i in civ.POLICIES.size():
					var c: Dictionary = civ.evaluate(i)
					if c.is_empty():
						return {}
					evaluations += 1
					if candidate.is_empty() or c.score>candidate.score:
						candidate = c
			"VERIFY":
				if candidate.is_empty() or verified or candidate!=civ.evaluate(candidate.policy):
					return {}
				verified = true
			"REPORT":
				if not verified or index!=lines.size()-1:
					return {}
				return {"policy":candidate.policy,"score":candidate.score,"evaluations":evaluations+1,"mode":"SIMULATED","verified":true}
			_:
				return {}
	return {}
