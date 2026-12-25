extends Node
## Public scientific aggregates only. No real-world vehicle or person tracking.
signal changed
const NASA = "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=100"
const NOAA = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
var sources = {
	"NASA EONET":{"state":"NOT REQUESTED","value":"—","fetched":0,"source":NASA},
	"NOAA Kp":{"state":"NOT REQUESTED","value":"—","fetched":0,"source":NOAA}
}
var requests: Dictionary = {}
var timer: Timer

func _ready() -> void:
	for name in sources:
		var request = HTTPRequest.new()
		request.timeout = 15
		request.body_size_limit = 2 * 1024 * 1024
		request.max_redirects = 0
		add_child(request)
		request.request_completed.connect(_received.bind(name))
		requests[name] = request
	timer = Timer.new()
	timer.wait_time = 120
	timer.timeout.connect(refresh)
	add_child(timer)
	if not OS.get_cmdline_user_args().has("--offline"):
		refresh()
		timer.start()

func refresh() -> void:
	for name in requests:
		if sources[name].state == "FETCHING":
			continue
		sources[name].state = "FETCHING"
		var error = requests[name].request(sources[name].source)
		if error != OK:
			sources[name].state = "UNAVAILABLE"
	changed.emit()

func normalize(name: String, data: Variant) -> String:
	if name == "NASA EONET":
		if data is Dictionary and data.get("events") is Array:
			return "%d listed open events (max 100)" % data.events.size()
	elif name == "NOAA Kp":
		if data is Array and data.size() > 1:
			var row = data[-1]
			if row is Array and row.size() >= 2 and str(row[1]).is_valid_float():
				var kp = float(row[1])
				if kp >= 0 and kp <= 9:
					return "Kp %.1f · %s UTC" % [kp,str(row[0]).left(19)]
	return ""

func _received(result: int, response: int, _headers: PackedStringArray, body: PackedByteArray, name: String) -> void:
	var value = ""
	if result == HTTPRequest.RESULT_SUCCESS and response == 200:
		value = normalize(name,JSON.parse_string(body.get_string_from_utf8()))
	if value.is_empty():
		sources[name].state = "STALE" if sources[name].fetched > 0 else "UNAVAILABLE"
	else:
		sources[name].value = value
		sources[name].state = "FETCHED"
		sources[name].fetched = int(Time.get_unix_time_from_system())
	changed.emit()

func display() -> String:
	var out = PackedStringArray()
	for name in sources:
		var s = sources[name]
		var state = s.state
		var age = maxi(0,int(Time.get_unix_time_from_system()) - int(s.fetched))
		if s.fetched > 0 and age > 300:
			state = "STALE"
		out.append("%s  %s  %s%s" % [name,state,s.value,(" · %ds ago" % age) if s.fetched > 0 else ""])
	return "\n".join(out)

func snapshot() -> Dictionary:
	return sources.duplicate(true)
