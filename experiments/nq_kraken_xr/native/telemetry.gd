extends Node
## Fixed public science/statistics queries. Never uses incoming URLs or coordinates.
const Catalog = preload("res://catalog.gd")
signal changed
const NASA = "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=100"
const NOAA = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
const CONFIG = {
	"NASA EONET":[NASA,600,"Listed events (limited sample)"],
	"NOAA Kp":[NOAA,300,"Planetary space weather"],
	"USGS earthquakes":["https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson",900,"Worldwide M4.5+ weekly count"],
	"NASA Exoplanet Archive":["https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+count%28pl_name%29+from+ps+where+default_flag%3D1&format=csv",3600,"Confirmed planet count"],
	"World Bank population":["https://api.worldbank.org/v2/country/WLD/indicator/SP.POP.TOTL?date=2023&format=json",86400,"Historical world population, 2023"],
	"Crossref works":["https://api.crossref.org/works?rows=0",3600,"Registered scholarly work metadata count"]
}
var sources: Dictionary = {}
var requests: Dictionary = {}
var timer: Timer
var offline = false

func _ready() -> void:
	offline = OS.get_cmdline_user_args().has("--offline") or OS.get_cmdline_user_args().has("--self-test")
	for key in CONFIG:
		var cfg: Array = CONFIG[key]
		sources[key] = {"state":"OFFLINE" if offline else "NOT REQUESTED","value":"—","fetched":0,"source":cfg[0],"interval":cfg[1],"metric":cfg[2],"next_attempt":0,"failures":0}
		var request = HTTPRequest.new()
		request.timeout = 15
		request.body_size_limit = 2 * 1024 * 1024
		request.max_redirects = 0
		add_child(request)
		request.request_completed.connect(_received.bind(key))
		requests[key] = request
	timer = Timer.new()
	timer.wait_time = 30
	timer.timeout.connect(refresh)
	add_child(timer)
	if not offline:
		refresh()
		timer.start()

func refresh() -> void:
	if offline:
		return
	var now = int(Time.get_unix_time_from_system())
	for key in requests:
		var s: Dictionary = sources[key]
		if s.state == "FETCHING" or now < s.next_attempt:
			continue
		s.state = "FETCHING"
		s.next_attempt = now + int(s.interval)
		var error = requests[key].request(s.source,["Accept: application/json, text/csv","User-Agent: XUNIA-KrakenHorizon/1.1"])
		if error != OK:
			_failed(key)
	changed.emit()

func positive_count(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and float(value)>=0 and float(value)<=1000000000000.0 and floor(float(value))==float(value)

func normalize(name: String, data: Variant) -> String:
	match name:
		"NASA EONET":
			if data is Dictionary and data.get("events") is Array and data.events.size()<=100:
				return "%d listed open events (max 100)" % data.events.size()
		"NOAA Kp":
			if data is Array and data.size()>1:
				var row = data[-1]
				if row is Array and row.size()>=2 and str(row[1]).is_valid_float():
					var kp = float(row[1])
					if is_finite(kp) and kp>=0 and kp<=9:
						return "Kp %.1f · %s UTC" % [kp,str(row[0]).left(19)]
		"USGS earthquakes":
			if data is Dictionary and data.get("metadata") is Dictionary:
				var count = data.metadata.get("count")
				if positive_count(count):
					return "%d global M4.5+ events / last 7 days" % int(count)
		"NASA Exoplanet Archive":
			if data is String:
				var lines = data.strip_edges().split("\n")
				if lines.size()==2:
					var count = lines[1].strip_edges().replace('"',"")
					if count.is_valid_int() and positive_count(int(count)):
						return "%d confirmed planets in archive" % int(count)
		"World Bank population":
			if data is Array and data.size()==2 and data[1] is Array and data[1].size()==1 and data[1][0] is Dictionary:
				var row: Dictionary = data[1][0]
				if row.get("date")=="2023" and row.get("countryiso3code")=="WLD" and positive_count(row.get("value")):
					return "%.3f billion · historical 2023" % (float(row.value)/1000000000.0)
		"Crossref works":
			if data is Dictionary and data.get("message") is Dictionary:
				var count = data.message.get("total-results")
				if positive_count(count):
					return "%d registered work records" % int(count)
	return ""

func _failed(name: String) -> void:
	var s: Dictionary = sources[name]
	s.state = "STALE" if s.fetched>0 else "UNAVAILABLE"
	s.failures = mini(6,int(s.failures)+1)
	s.next_attempt = int(Time.get_unix_time_from_system()) + maxi(int(s.interval),mini(14400,300*int(pow(2,s.failures))))

func _received(result: int, response: int, _headers: PackedStringArray, body: PackedByteArray, name: String) -> void:
	var value = ""
	if result == HTTPRequest.RESULT_SUCCESS and response == 200:
		var raw = body.get_string_from_utf8()
		value = normalize(name,raw if name=="NASA Exoplanet Archive" else JSON.parse_string(raw))
	if value.is_empty():
		_failed(name)
	else:
		var s: Dictionary = sources[name]
		s.value = value
		s.state = "FETCHED"
		s.fetched = int(Time.get_unix_time_from_system())
		s.failures = 0
	changed.emit()

func state_of(name: String) -> String:
	var s: Dictionary = sources[name]
	if s.fetched>0 and int(Time.get_unix_time_from_system())-int(s.fetched)>2*int(s.interval):
		return "STALE"
	return s.state

func display(page: int = 0) -> String:
	var out = PackedStringArray()
	var keys = sources.keys()
	for i in range(page*2,mini(page*2+2,keys.size())):
		var name: String = keys[i]
		var s: Dictionary = sources[name]
		var age = maxi(0,int(Time.get_unix_time_from_system())-int(s.fetched))
		out.append("%s · %s: %s%s" % [name,state_of(name),s.value,(" · %ds ago" % age) if s.fetched>0 else ""])
	return "\n".join(out)

func snapshot() -> Dictionary:
	var result = sources.duplicate(true)
	for name in result:
		result[name].state = state_of(name)
	return result
