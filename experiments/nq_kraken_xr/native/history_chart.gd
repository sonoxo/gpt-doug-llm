extends Control
## Lightweight, offline plot: fixed 0–100 scale, historical/what-if distinction.
var history: Array = []
var future: Array = []
var first_day = 0
var total_day = 0

func _ready() -> void:
	custom_minimum_size = Vector2(540,190)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func refresh(past: Array, predicted: Array, day: int) -> void:
	history = past.slice(maxi(0,past.size()-31))
	future = predicted.duplicate()
	first_day = day-history.size()+1
	total_day = day
	queue_redraw()

func plot_point(x: int, value: int, count: int, plot: Rect2) -> Vector2:
	return plot.position+Vector2(float(x)/maxi(1,count-1)*plot.size.x,(1.0-float(value)/100.0)*plot.size.y)

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO,size),Color("#0e2027"))
	if history.is_empty() or size.x<80 or size.y<80:
		return
	var plot = Rect2(Vector2(37,15),size-Vector2(52,45))
	var font = ThemeDB.fallback_font
	var count = history.size()+maxi(0,future.size()-1)
	var boundary = plot_point(history.size()-1,0,count,plot).x
	if future.size()>1:
		draw_rect(Rect2(Vector2(boundary,plot.position.y),Vector2(plot.end.x-boundary,plot.size.y)),Color("#322b22"))
	for index in [0,25,50,75,100]:
		var p = plot_point(0,index,count,plot)
		draw_line(p,Vector2(plot.end.x,p.y),Color("#2f4b50"),1)
		draw_string(font,Vector2(3,p.y+4),str(index),HORIZONTAL_ALIGNMENT_LEFT,-1,12,Color("#90b4b8"))
	var previous = plot_point(0,int(history[0]),count,plot)
	draw_circle(previous,3,Color("#76e3bf"))
	for i in range(1,history.size()):
		var p = plot_point(i,int(history[i]),count,plot)
		draw_line(previous,p,Color("#76e3bf"),2,true)
		previous = p
	draw_circle(previous,4,Color("#76e3bf"))
	for i in range(1,future.size()):
		var p = plot_point(history.size()-1+i,int(future[i]),count,plot)
		draw_line(previous,p,Color("#ffca83"),2,true)
		draw_circle(p,2,Color("#ffca83"))
		previous = p
	if future.size()>1:
		draw_line(Vector2(boundary,plot.position.y),Vector2(boundary,plot.end.y),Color("#d2b17f"),1,true)
	if history.size()>1:
		draw_string(font,Vector2(plot.position.x,plot.end.y+19),"Day %d" % first_day,HORIZONTAL_ALIGNMENT_LEFT,-1,12,Color("#90b4b8"))
	# Keep the current-day label clear of the first-day and projection-end labels.
	var day_x = clampf(boundary-24,plot.position.x,plot.end.x-55)
	if history.size()>1 and day_x<plot.position.x+62:
		day_x = plot.position.x+62
	if future.size()>1 and day_x>plot.end.x-110:
		day_x = plot.end.x-110
	draw_string(font,Vector2(day_x,plot.end.y+19),"Day %d" % total_day,HORIZONTAL_ALIGNMENT_LEFT,-1,12,Color("#76e3bf"))
	if future.size()>1:
		draw_string(font,Vector2(plot.end.x-49,plot.end.y+19),"+%d days" % (future.size()-1),HORIZONTAL_ALIGNMENT_LEFT,-1,12,Color("#ffca83"))
