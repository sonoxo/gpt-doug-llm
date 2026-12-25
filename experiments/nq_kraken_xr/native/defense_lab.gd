extends RefCounted
## Glass Onion: offline tabletop training using only synthetic incidents.
## Names and publication dates transcribed from the user-supplied index.
const SOURCE = "User-supplied Vault 7: Projects index (2017); claims not independently verified"
const SOURCE_SHA256 = "a6457ce3eb21b6d9e7e56f877579005e0aa399803f411f64c1ae945b36cfa6f7"
const CASES = [
	["Protego","2017-09-07",0], ["Angelfire","2017-08-31",1],
	["ExpressLane","2017-08-24",2], ["CouchPotato","2017-08-10",2],
	["Dumbo","2017-08-03",3], ["Imperial","2017-07-27",4],
	["UCL / Raytheon","2017-07-19",4], ["Highrise","2017-07-13",2],
	["BothanSpy","2017-07-06",5], ["OutlawCountry","2017-06-30",6],
	["Elsa","2017-06-28",2], ["Brutal Kangaroo","2017-06-22",7],
	["Cherry Blossom","2017-06-15",6], ["Pandemic","2017-06-01",4],
	["Athena","2017-05-19",1], ["AfterMidnight","2017-05-12",1],
	["Archimedes","2017-05-05",6], ["Scribbles","2017-04-28",2],
	["Weeping Angel","2017-04-21",2], ["Hive","2017-04-14",6],
	["Grasshopper","2017-04-07",4], ["Marble Framework","2017-03-31",3],
	["Dark Matter","2017-03-23",1]
]
const CONTROLS = [
	["Integrity assurance","A fictional research controller reports inconsistent verification results.","Pause simulated processing and request an integrity review."],
	["Platform integrity","A fictional workstation fails its expected integrity check.","Mark the asset for isolation and trusted recovery review."],
	["Privacy protection","A fictional service reports unexpected handling of private records.","Restrict simulated access and notify the privacy review team."],
	["Evidence preservation","A fictional incident record is missing from an audit trail.","Preserve remaining records and request an independent review."],
	["Supply-chain assurance","A fictional software package has no verified provenance.","Hold the simulated release until provenance is verified."],
	["Identity protection","A fictional account reports an unexpected authentication event.","Request identity review and authorized account recovery."],
	["Network assurance","A fictional service reports an unexplained connection change.","Flag the simulated service for containment and configuration review."],
	["Removable-media hygiene","A fictional lab receives unapproved portable media.","Keep the simulated media unconnected and request an authorized review."]
]
var completed: Array[int] = []
var case_index = 0
var selected = 0
var feedback = ""

func choose_case(step: int) -> void:
	case_index = posmod(case_index+step,CASES.size())
	selected = 0
	feedback = ""

func options(index: int) -> Array[String]:
	if index<0 or index>=CASES.size():
		return []
	var answers: Array[String] = ["Defer the report without review.","Mark the fictional asset healthy without verification."]
	answers.insert(index%3,CONTROLS[CASES[index][2]][2])
	return answers

func submit(index: int, choice: int) -> bool:
	if index<0 or index>=CASES.size() or choice<0 or choice>=3:
		return false
	if choice!=index%3:
		feedback = "RETRY: Verify and escalate the concern before declaring it resolved."
		return false
	if index in completed:
		feedback = "ALREADY COMPLETE: No additional score."
		return false
	completed.append(index)
	feedback = "VERIFIED: Correct simulated defensive response. +100 training points."
	return true

func summary(include_options: bool = true) -> String:
	var entry = CASES[case_index]
	var control = CONTROLS[entry[2]]
	var lines = PackedStringArray(["GLASS ONION / TRAINING ONLY  %d/%d  ·  %d pts" % [completed.size(),CASES.size(),completed.size()*100],
		"%s · %s · Case %d/%d%s" % [entry[0],entry[1],case_index+1,CASES.size()," · COMPLETE" if case_index in completed else ""],
		control[0],control[1]])
	if include_options:
		var choices = options(case_index)
		for i in choices.size():
			lines.append(("%s %d. " % [">" if i==selected else " ",i+1])+choices[i])
	lines.append(feedback)
	return "\n".join(lines)

func checkpoint() -> Dictionary:
	return {"completed":completed.duplicate()}

func restore_checkpoint(data: Variant) -> bool:
	if not data is Dictionary or not data.get("completed") is Array or data.completed.size()>CASES.size():
		return false
	var checked: Array[int] = []
	for value in data.completed:
		if not (value is int or value is float) or not is_finite(float(value)) or value!=floor(value) or value<0 or value>=CASES.size() or int(value) in checked:
			return false
		checked.append(int(value))
	completed.assign(checked)
	return true

func ontology() -> Dictionary:
	var objects: Array = [{"id":"sim:glass-onion:training","type":"DefensiveTrainingLab","properties":{"scope":"fictional tabletop only","source":SOURCE,"source_sha256":SOURCE_SHA256,"completed":completed.size(),"points":completed.size()*100}}]
	var links: Array = [{"type":"hasTrainingLab","from":"sim:world:super-reality","to":"sim:glass-onion:training"}]
	for i in CONTROLS.size():
		var id = "sim:glass-onion:control:%d"%i
		objects.append({"id":id,"type":"DefensiveControlTopic","properties":{"name":CONTROLS[i][0]}})
		links.append({"type":"teachesControl","from":"sim:glass-onion:training","to":id})
	for i in CASES.size():
		var entry = CASES[i]
		var id = "sim:glass-onion:case:%d"%i
		objects.append({"id":id,"type":"HistoricalReferenceTrainingCase","properties":{"reference":entry[0],"publication_date":entry[1],"complete":i in completed,"scope":"synthetic scenario; historical name only"}})
		links.append({"type":"offersTraining","from":"sim:glass-onion:training","to":id})
		links.append({"type":"teaches","from":id,"to":"sim:glass-onion:control:%d"%entry[2]})
	return {"objects":objects,"links":links}
