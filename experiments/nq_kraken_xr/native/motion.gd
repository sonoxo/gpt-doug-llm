extends RefCounted
## Local, kinematic virtual movement; not connected to a real vehicle.
const FIELD_RADIUS = 48.0
const STEP = 1.0/60.0
var velocity = Vector3.ZERO

func reset() -> void:
	velocity = Vector3.ZERO

static func penetration(p: Vector3, box: AABB, radius: float) -> float:
	var b = box.grow(radius)
	if p.x<=b.position.x or p.x>=b.end.x or p.z<=b.position.z or p.z>=b.end.z:
		return 0.0
	return minf(minf(p.x-b.position.x,b.end.x-p.x),minf(p.z-b.position.z,b.end.z-p.z))

static func allowed(previous: Vector3, next: Vector3, blocks: Array[AABB], radius: float) -> bool:
	if Vector2(next.x,next.z).length()>FIELD_RADIUS:
		return false
	for b in blocks:
		var depth = penetration(next,b,radius)
		# Permit escape if a restored checkpoint starts intersecting a prop.
		if depth>0 and depth>=penetration(previous,b,radius):
			return false
	return true

func move(position: Vector3, direction: Vector3, speed: float, delta: float, blocks: Array[AABB], radius: float = 0.55) -> Vector3:
	if not position.is_finite() or not direction.is_finite() or not is_finite(speed) or not is_finite(delta):
		reset()
		return position
	if speed<=0 or delta<=0:
		reset()
		return position
	var remain = minf(delta,0.1)
	var desired = Vector3(direction.x,0,direction.z).limit_length(1)*minf(speed,18)
	var p = position
	while remain>0.000001:
		var dt = minf(STEP,remain)
		remain -= dt
		velocity = velocity.move_toward(desired,(16.0 if desired.length_squared()>0 else 24.0)*dt).limit_length(speed)
		for axis in [Vector3.RIGHT,Vector3.BACK]:
			var proposed = p+axis*velocity.dot(axis)*dt
			if proposed.is_equal_approx(p):
				continue
			if allowed(p,proposed,blocks,radius):
				p = proposed
			else:
				velocity -= axis*velocity.dot(axis)
	return p
