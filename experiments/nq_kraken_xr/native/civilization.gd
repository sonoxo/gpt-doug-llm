extends RefCounted
## Fictional civilization: deterministic, local-only, bounded resource planning.
## All units are game units, not a real-world forecast or decision service.
const NAMES = ["AURORA COAST","SOLSTICE BASIN","NORTHSTAR ALPINE","ORBITAL GARDEN"]
const Daisy = preload("res://daisy.gd")
const POLICIES = ["Balanced","Water stewardship","Renewable energy","Food resilience","Housing","Education","Infrastructure maintenance","Resource sharing"]
const RESOURCES = ["water","energy","food","housing","education"]
const LIMIT = 180
var day = 0
var policy = 0
var settlements: Array[Dictionary] = []
var audit: Array[Dictionary] = []

func _init() -> void:
	for i in NAMES.size():
		settlements.append({"id":"sim:city:%d" % i,"name":NAMES[i],"population":60+i*12,"water":78-i*5,"energy":72+i*4,"food":76-i*3,"housing":110+i*12,"education":45+i*5,"wellbeing":70,"reserve":40,"buildings":4})

func transition(original: Dictionary, selected: int) -> Dictionary:
	var c = original.duplicate(true)
	var demand = int(ceil(float(c.population)/18.0))
	# Production and consumption are strictly nonnegative and bounded.
	for r in ["water","energy","food"]:
		c[r] = clampi(int(c[r])+6-demand,0,100)
	c.reserve = mini(100,int(c.reserve)+5)
	var target = RESOURCES[selected-1] if selected>0 and selected<=RESOURCES.size() else ""
	if c.reserve>=10 and not target.is_empty():
		c.reserve -= 10
		if target=="housing":
			c.housing = mini(300,int(c.housing)+10)
			c.buildings = mini(12,int(c.buildings)+1)
		else:
			c[target] = mini(100,int(c[target])+9)
	elif c.reserve>=5 and selected==0:
		c.reserve -= 5
		for r in ["water","energy","food","education"]:
			c[r] = mini(100,int(c[r])+2)
	# New policies leave historical policy IDs and their arithmetic unchanged.
	if selected==6 and c.reserve>=10:
		c.reserve -= 10
		for r in ["water","energy","food"]:
			c[r] = mini(100,int(c[r])+3)
		c.education = mini(100,int(c.education)+2)
	elif selected==7 and c.reserve>=5:
		# Conservation: shift up to 5 existing units from surplus to scarce service.
		c.reserve -= 5
		var low = "water"
		var high = "water"
		for r in ["energy","food"]:
			if c[r]<c[low]:
				low = r
			if c[r]>c[high]:
				high = r
		var transfer = mini(5,int(c[high]-c[low])/2)
		c[high] -= transfer
		c[low] += transfer
	var service = mini(100,int(float(c.housing)/float(c.population)*100))
	c.wellbeing = clampi(int((c.water+c.energy+c.food+c.education+service)/5.0),0,100)
	if c.wellbeing>=75 and c.population<c.housing:
		c.population = mini(int(c.housing),int(c.population)+2)
	elif c.wellbeing<35:
		c.population = maxi(1,int(c.population)-1)
	return c

func evaluate(selected: int) -> Dictionary:
	if selected<0 or selected>=POLICIES.size():
		return {}
	var result: Array[Dictionary] = []
	var score = 0
	for c in settlements:
		var next = transition(c,selected)
		result.append(next)
		score += int(next.wellbeing)*2 + mini(int(next.water),mini(int(next.energy),int(next.food))) + int(next.reserve)/4
	return {"policy":selected,"score":score,"settlements":result}

func recommend() -> Dictionary:
	return Daisy.run("COMPARE\nVERIFY\nREPORT",self)

func civic_metrics(c: Dictionary) -> Dictionary:
	# Derived indicators in simulation units; no real economic predictions.
	var supply = mini(int(c.water),mini(int(c.energy),int(c.food)))
	var jobs = mini(int(c.population),int(c.buildings)*6+int(c.education)/3)
	return {"employment":jobs,"service_index":supply,"output_index":clampi(int((c.energy+c.food+c.education)/3),0,100),"surplus":maxi(0,int(c.food)-int(c.population)/2)}

func advance(selected: int) -> bool:
	if day>=LIMIT:
		return false
	var next = evaluate(selected)
	if next.is_empty():
		return false
	settlements.assign(next.settlements)
	day += 1
	policy = selected
	audit.append({"id":"sim:decision:%d" % day,"day":day,"policy":POLICIES[selected],"score":next.score,"mode":"SIMULATED"})
	return true

func summary(region: int) -> String:
	var c: Dictionary = settlements[posmod(region,settlements.size())]
	var best = recommend()
	var metrics = civic_metrics(c)
	return "%s / DAY %03d · SIM\nPop %d · wellbeing %d%% · homes %d\nWATER %d  ENERGY %d  FOOD %d\nEDU %d · reserve %d · buildings %d\nSelected: %s\nJobs %d · output %d · surplus %d\nDAISY verified: %s" % [c.name,day,c.population,c.wellbeing,c.housing,c.water,c.energy,c.food,c.education,c.reserve,c.buildings,POLICIES[policy],metrics.employment,metrics.output_index,metrics.surplus,POLICIES[best.policy]]

func ontology() -> Dictionary:
	var objects: Array = [{"id":"sim:civilization:xunia","type":"Civilization","properties":{"name":"XUNIA","day":day,"scope":"fictional"}}]
	var links: Array = []
	for c in settlements:
		objects.append({"id":c.id,"type":"Settlement","properties":c.duplicate(true).merged(civic_metrics(c))})
		links.append({"type":"contains","from":"sim:civilization:xunia","to":c.id})
		for r in RESOURCES:
			var id: String = c.id+":"+r
			objects.append({"id":id,"type":"CivilService","properties":{"name":r,"value":c[r],"unit":"simulation units"}})
			links.append({"type":"provides","from":c.id,"to":id})
	for row in audit:
		objects.append({"id":row.id,"type":"SimulationDecision","properties":row.duplicate(true)})
		links.append({"type":"appliedSimulationDecision","from":"sim:civilization:xunia","to":row.id})
	return {"schema":"xunia.civilization.v1","mode":"SIMULATED","objects":objects,"links":links,"action_types":[{"name":"PreviewPolicy","scope":"local simulation only"},{"name":"AdvanceSimulatedDay","scope":"explicit player input only"}],"external_connection":"NONE","export_note":"Portable object/link records; not a deployed Foundry or Maven ontology."}

func checkpoint() -> Dictionary:
	var journal: Array = []
	for row in audit:
		journal.append(POLICIES.find(row.policy))
	return {"policy":policy,"journal":journal}

func restore_checkpoint(data: Variant) -> bool:
	if not data is Dictionary or not data.get("journal") is Array or data.journal.size()>LIMIT:
		return false
	var selected = data.get("policy",-1)
	if not valid_policy(selected):
		return false
	var candidate = get_script().new()
	for step in data.journal:
		if not valid_policy(step) or not candidate.advance(int(step)):
			return false
	day = candidate.day
	policy = int(selected)
	settlements.assign(candidate.settlements)
	audit.assign(candidate.audit)
	return true

func valid_policy(value: Variant) -> bool:
	return (value is int or value is float) and value>=0 and value<POLICIES.size() and value==floor(value)
