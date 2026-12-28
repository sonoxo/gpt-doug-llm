extends Control
## Local semantic minimap: fictional coordinates and simulated entities only.
var point = Vector3.ZERO
var selected = 0
var completed: Array[int] = []
var heading = 0.0
const Stations = preload("res://nq.gd").STATIONS
const RPG = preload("res://adventure.gd")
var rpg = RPG.new()
var region = 0

func _ready() -> void:
	custom_minimum_size = Vector2(190,190)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func project(p: Vector3) -> Vector2:
	return size/2 + Vector2(p.x,p.z)*minf(size.x,size.y)/112

func _draw() -> void:
	var rect = Rect2(Vector2.ZERO,size)
	draw_rect(rect,Color("#10232a"))
	var center = size/2
	var half = minf(size.x,size.y)/2
	for i in range(-4,5):
		var x = center.x+i*half/5
		var y = center.y+i*half/5
		draw_line(Vector2(x,4),Vector2(x,size.y-4),Color("#273b41"),1)
		draw_line(Vector2(4,y),Vector2(size.x-4,y),Color("#273b41"),1)
	draw_circle(center,half*0.85,Color("#38585d"),false,1.0,true)
	for i in Stations.size():
		var p = project(Stations[i])
		draw_line(center,p,Color("#43676b"),3,true)
		var c = Color("#73f4ba") if i in completed else Color("#edc077")
		draw_circle(p,5,c)
		draw_string(ThemeDB.fallback_font,p+Vector2(8,4),str(i+1),HORIZONTAL_ALIGNMENT_LEFT,-1,12,c)
		if selected==i:
			draw_circle(p,10,Color("#fce5a7"),false,2,true)
	for dest in range(RPG.CACHE_FIRST,RPG.DESTINATIONS):
		var loc = project(rpg.position_for(dest))
		var tone = Color("#a4caff") if dest==RPG.WORKSHOP else Color("#edc077")
		if dest<RPG.GUILD and rpg.has_cache(region,dest-RPG.CACHE_FIRST):
			tone = Color("#567568")
		draw_rect(Rect2(loc-Vector2(4,4),Vector2(8,8)),tone)
		if selected==dest:
			draw_circle(loc,10,Color("#fce5a7"),false,2,true)
		draw_string(ThemeDB.fallback_font,loc+Vector2(6,3),"W" if dest==RPG.WORKSHOP else ("G" if dest==RPG.GUILD else "C"),HORIZONTAL_ALIGNMENT_LEFT,-1,10,tone)
	draw_circle(center,6,Color("#9ce9ec"))
	if selected==4:
		draw_circle(center,11,Color("#fce5a7"),false,2,true)
	var position2 = project(point)
	var dir = Vector2(-sin(heading),-cos(heading))
	var side = dir.orthogonal()
	draw_colored_polygon(PackedVector2Array([position2+dir*8,position2-dir*5+side*5,position2-dir*5-side*5]),Color("#f4fbf5"))
	draw_rect(rect,Color("#6a9597"),false,1)
	draw_string(ThemeDB.fallback_font,Vector2(8,17),"N",HORIZONTAL_ALIGNMENT_LEFT,-1,13,Color("#c7eee6"))

func refresh(pos: Vector3,angle: float,dest: int,done: Array[int],adventure: RefCounted,zone: int) -> void:
	rpg=adventure
	region=zone
	point=pos
	heading=angle
	selected=dest
	completed=done.duplicate()
	queue_redraw()
