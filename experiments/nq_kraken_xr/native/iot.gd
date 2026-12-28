extends RefCounted
## Read-only IoT digital twins and optional local measurement-file adapter.
## No device discovery, control commands, pairing, remote endpoints or geolocation.
const SERVICES = ["water","energy","food","education"]
const CAPTIONS = ["WATER","SOLAR","BIOSPHERE","ACADEMY"]
const MEASURES = {"temperature_c":{"min":-80,"max":100,"unit":"°C"},"humidity_pct":{"min":0,"max":100,"unit":"%"},"power_w":{"min":0,"max":10000,"unit":"W"}}
const LOCAL_PATH = "user://iot-observations.json"
const MAX_BYTES = 16384
const MAX_RECORDS = 24
const STALE_SECONDS = 120
const SCHEMA = "xunia.iot.readings.v1"

var enabled = false
var local_state = "DISABLED"
var local_readings: Array[Dictionary] = []

func readings(civ, region: int) -> Array[Dictionary]:
	var city: Dictionary = civ.settlements[region]
	var result: Array[Dictionary] = []
	for i in SERVICES.size():
		var metric = SERVICES[i]
		var value = int(city[metric])
		result.append({"id":"sim:iot:%d:%s" % [region,metric],"region":region,"service":metric,"label":CAPTIONS[i],"value":value,"unit":"sim index / 100","day":civ.day,"state":"LOW" if value<35 else ("WATCH" if value<60 else "NOMINAL"),"mode":"SIMULATED"})
	return result

func exact_keys(obj: Dictionary, names: Array) -> bool:
	if obj.size()!=names.size():
		return false
	for name in names:
		if not obj.has(name):
			return false
	return true

func number_in(value: Variant, lo: float, hi: float) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value>=lo and value<=hi

func valid_alias(value: Variant) -> bool:
	if not value is String or value.length()<1 or value.length()>24:
		return false
	for character in value:
		if not character in "abcdefghijklmnopqrstuvwxyz0123456789_-":
			return false
	return true

func validate(payload: Variant, now: int) -> Variant:
	if not payload is Dictionary or not exact_keys(payload,["schema","mode","readings"]):
		return null
	if payload.schema!=SCHEMA or not payload.mode in ["DEMO","LOCAL_UNVERIFIED"] or not payload.readings is Array or payload.readings.size()>MAX_RECORDS:
		return null
	var items: Array[Dictionary] = []
	var seen: Dictionary = {}
	for row in payload.readings:
		if not row is Dictionary or not exact_keys(row,["alias","metric","value","sampled_at"]):
			return null
		if not valid_alias(row.alias) or not row.metric is String or not MEASURES.has(row.metric):
			return null
		if not number_in(row.sampled_at,0,now+5) or floor(row.sampled_at)!=row.sampled_at:
			return null
		var spec: Dictionary = MEASURES[row.metric]
		if not number_in(row.value,spec.min,spec.max):
			return null
		var key = row.alias+":"+row.metric
		if seen.has(key):
			return null
		seen[key] = true
		items.append({"alias":row.alias,"metric":row.metric,"value":float(row.value),"unit":spec.unit,"sampled_at":int(row.sampled_at),"mode":payload.mode,"state":"STALE" if now-int(row.sampled_at)>STALE_SECONDS else "RECENT"})
	return items

func set_enabled(value: bool) -> void:
	enabled = value
	local_readings.clear()
	local_state = "WAITING" if enabled else "DISABLED"

func refresh(now: int = int(Time.get_unix_time_from_system()), path: String = LOCAL_PATH) -> void:
	if not enabled:
		return
	# Bounded snapshot; invalid/missing files clear current readings, never silently reuse them.
	local_readings.clear()
	if not FileAccess.file_exists(path):
		local_state = "NO FILE"
		return
	var f = FileAccess.open(path,FileAccess.READ)
	if not f:
		local_state = "UNREADABLE"
		return
	if f.get_length()>MAX_BYTES:
		f.close()
		local_state = "REJECTED"
		return
	var raw = f.get_buffer(MAX_BYTES+1)
	f.close()
	if raw.size()>MAX_BYTES:
		local_state = "REJECTED"
		return
	var parser = JSON.new()
	if parser.parse(raw.get_string_from_utf8())!=OK:
		local_state = "REJECTED"
		return
	var result = validate(parser.data,now)
	if result==null:
		local_state = "REJECTED"
		return
	local_readings.assign(result)
	local_state = "EMPTY" if local_readings.is_empty() else "FILE READ"

func summary(civ, region: int) -> String:
	var result = PackedStringArray(["IoT / SIMULATED · %s · day %03d" % [civ.settlements[region].name,civ.day]])
	for row in readings(civ,region):
		result.append("%s %02d/100 · %s" % [row.label,row.value,row.state])
	result.append("LOCAL READ-ONLY: "+local_state)
	return "\n".join(result)

func local_summary() -> String:
	var rows = PackedStringArray(["LOCAL SENSOR FILE · "+local_state])
	for row in local_readings:
		rows.append("%s / %s: %.1f %s · %s · %s" % [row.alias,row.metric,row.value,row.unit,row.mode,row.state])
	if local_readings.is_empty():
		rows.append("No imported measurements.")
	return "\n".join(rows)

func ontology(civ) -> Dictionary:
	var objects: Array = [{"id":"sim:iot:fabric","type":"SimulatedIoTFabric","properties":{"scope":"fictional","device_count":16,"gateway_count":4,"mode":"SIMULATED"}}]
	var links: Array = [{"type":"hasIoTFabric","from":"sim:world:super-reality","to":"sim:iot:fabric"}]
	for region in civ.settlements.size():
		var gateway = "sim:iot:gateway:%d" % region
		objects.append({"id":gateway,"type":"SimulatedIoTGateway","properties":{"region":region,"mode":"SIMULATED"}})
		links.append({"type":"hasGateway","from":"sim:iot:fabric","to":gateway})
		links.append({"type":"servesSettlement","from":gateway,"to":"sim:city:%d" % region})
		for row in readings(civ,region):
			objects.append({"id":row.id,"type":"SimulatedIoTSensor","properties":row.duplicate(true)})
			links.append({"type":"reportsTo","from":row.id,"to":gateway})
			links.append({"type":"observesService","from":row.id,"to":"sim:city:%d:%s" % [region,row.service]})
	# Local measurement files are always separate from the simulated service graph.
	if enabled and not local_readings.is_empty():
		objects.append({"id":"local:iot:import","type":"LocalMeasurementImport","properties":{"scope":"unverified read-only file; no device control","state":local_state}})
		for row in local_readings:
			var id = "local:iot:"+str(row.alias+":"+row.metric).sha256_text().left(24)
			objects.append({"id":id,"type":"LocalSensorObservation","properties":row.duplicate(true)})
			links.append({"type":"containsReading","from":"local:iot:import","to":id})
	return {"objects":objects,"links":links}
