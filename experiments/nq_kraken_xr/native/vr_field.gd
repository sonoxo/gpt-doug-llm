extends RefCounted
## Bounded virtual locomotion. No physical motion or real-world navigation.
const MAX_BLINK = 12.0
const FIELD_RADIUS = 48.0
const POINTER_RANGE = 24.0

static func landing(origin: Vector3,direction: Vector3,pilot: Vector3,obstacles: Array[AABB]) -> Dictionary:
	if not origin.is_finite() or not direction.is_finite() or not pilot.is_finite():
		return {}
	if origin.y<0.25 or direction.length_squared()<0.0001:
		return {}
	var ray = direction.normalized()
	if ray.y>=-0.08:
		return {}
	var t = -origin.y/ray.y
	if t<0 or t>POINTER_RANGE:
		return {}
	var goal = origin+ray*t
	goal.y = 0
	var cost_distance = pilot.distance_to(goal)
	if goal.length()>FIELD_RADIUS or cost_distance>MAX_BLINK or cost_distance<0.3:
		return {}
	if not clear(goal,obstacles):
		return {}
	return {"point":goal,"distance":cost_distance,"ray_length":t}

static func clear(goal: Vector3,obstacles: Array[AABB]) -> bool:
	if not goal.is_finite() or Vector2(goal.x,goal.z).length()>FIELD_RADIUS:
		return false
	for box in obstacles:
		var expanded = box.grow(0.42)
		if goal.x>=expanded.position.x and goal.x<=expanded.end.x and goal.z>=expanded.position.z and goal.z<=expanded.end.z:
			return false
	return true

static func center_on(origin: Node3D,head: Node3D,goal: Vector3) -> void:
	# Preserve real tracked eye height and current yaw, align horizontal head position.
	var shift = goal-head.global_position
	origin.global_position += Vector3(shift.x,0,shift.z)

static func snap_turn(origin: Node3D,head: Node3D,angle: float) -> void:
	var before = head.global_position
	origin.rotate_y(angle)
	center_on(origin,head,before)
