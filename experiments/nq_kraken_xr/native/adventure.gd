extends RefCounted
## Original, finite RPG economy and civic quests. All objects and rewards are fictional.
const MATERIALS = ["Alloy","Circuits","Biofiber"]
const CACHE_KIND = [0,1,2,0]
const CACHE_POS = [Vector3(-38,0,-8),Vector3(38,0,-4),Vector3(-14,0,34),Vector3(12,0,39)]
const GUILD_POS = Vector3(25,0,-8)
const WORKSHOP_POS = Vector3(12,0,8)
const CACHE_FIRST = 5
const GUILD = 9
const WORKSHOP = 10
const DESTINATIONS = 11
const QUESTS = [
	{"name":"Field supplies","cost":[2,2,0],"required":[0,1],"credits":80,"xp":120},
	{"name":"Community renewal","cost":[2,0,2],"required":[0,1,2,3],"credits":120,"xp":180}
]
const GEAR = [
	{"name":"Long-range capacitor","cost":[2,2,1],"credits":100,"effect":"25% less movement energy"},
	{"name":"Mobility servos","cost":[3,1,2],"credits":140,"effect":"20% faster travel"}
]
const LIMIT = 26
var collected: Array[String] = []
var quest_stage: Array[int] = [0,0,0,0]
var gear = 0
var inventory: Array[int] = [0,0,0]
var credits = 0
var xp = 0
var journal: Array[String] = []

func has_cache(zone: int, index: int) -> bool:
	return "%d:%d" % [zone,index] in collected

func cache_name(index: int) -> String:
	return "%s cache %d" % [MATERIALS[CACHE_KIND[index]],index+1]

func position_for(dest: int) -> Vector3:
	if dest>=CACHE_FIRST and dest<GUILD:
		return CACHE_POS[dest-CACHE_FIRST]
	if dest==GUILD:
		return GUILD_POS
	if dest==WORKSHOP:
		return WORKSHOP_POS
	return Vector3.ZERO

func label_for(dest: int) -> String:
	if dest>=CACHE_FIRST and dest<GUILD:
		return cache_name(dest-CACHE_FIRST)
	if dest==GUILD:
		return "Guild steward"
	if dest==WORKSHOP:
		return "Workshop"
	return "Base" if dest==4 else "Science station %02d" % (dest+1)

func nearest(position: Vector3, radius: float = 4.5) -> int:
	var closest = -1
	var distance = radius
	for dest in range(CACHE_FIRST,DESTINATIONS):
		var d = position.distance_to(position_for(dest))
		if d<=distance:
			distance = d
			closest = dest
	return closest

func afford(cost: Array, price: int = 0) -> bool:
	if credits<price:
		return false
	for i in 3:
		if inventory[i]<int(cost[i]):
			return false
	return true

func spend(cost: Array, price: int = 0) -> void:
	for i in 3:
		inventory[i] -= int(cost[i])
	credits -= price

func requirements(zone: int, q: Dictionary) -> bool:
	for cache in q.required:
		if not has_cache(zone,cache):
			return false
	return true

func collect(zone: int,index: int) -> bool:
	if zone<0 or zone>=4 or index<0 or index>=4 or has_cache(zone,index) or journal.size()>=LIMIT:
		return false
	collected.append("%d:%d" % [zone,index])
	inventory[CACHE_KIND[index]] += 3
	xp += 25
	journal.append("cache:%d:%d" % [zone,index])
	return true

func deliver(zone: int) -> bool:
	if zone<0 or zone>=4 or quest_stage[zone]>=QUESTS.size() or journal.size()>=LIMIT:
		return false
	var stage = quest_stage[zone]
	var q = QUESTS[stage]
	if not requirements(zone,q) or not afford(q.cost):
		return false
	spend(q.cost)
	credits += int(q.credits)
	xp += int(q.xp)
	quest_stage[zone] += 1
	journal.append("quest:%d:%d" % [zone,stage])
	return true

func craft() -> bool:
	if gear>=GEAR.size() or journal.size()>=LIMIT:
		return false
	var recipe = GEAR[gear]
	if not afford(recipe.cost,recipe.credits):
		return false
	spend(recipe.cost,recipe.credits)
	journal.append("craft:%d" % gear)
	gear += 1
	xp += 100
	return true

func drain_scale() -> float:
	return 0.75 if gear>=1 else 1.0

func speed_scale() -> float:
	return 1.2 if gear>=2 else 1.0

func level(research: int = 0) -> int:
	return 1+floori(float(xp+clampi(research,0,48)*15)/250.0)

func cost_text(cost: Array) -> String:
	return "%d alloy / %d circuits / %d biofiber" % cost

func quest_text(zone: int) -> String:
	var stage = quest_stage[zone]
	if stage>=QUESTS.size():
		return "Guild: community renewed · 2/2 contracts"
	var q = QUESTS[stage]
	var count = 0
	for cache in q.required:
		if has_cache(zone,cache):
			count += 1
	return "%s · %d/%d caches\nBring %s to guild steward" % [q.name,count,q.required.size(),cost_text(q.cost)]

func workshop_text() -> String:
	if gear>=GEAR.size():
		return "Workshop: all gear installed"
	var item = GEAR[gear]
	return "Craft %s\n%s + %d credits\n%s" % [item.name,cost_text(item.cost),item.credits,item.effect]

func summary(zone: int,research: int = 0) -> String:
	return "ADVENTURER Lv.%d · %d XP · %d credits\nInventory A %d / C %d / B %d\nGear %d/2 · Contracts %d/8\n%s" % [level(research),xp+clampi(research,0,48)*15,credits,inventory[0],inventory[1],inventory[2],gear,completed_quests(),quest_text(zone)]

func completed_quests() -> int:
	var n = 0
	for count in quest_stage:
		n += count
	return n

func checkpoint() -> Dictionary:
	return {"journal":journal.duplicate()}

func restore_checkpoint(data: Variant) -> bool:
	if not data is Dictionary or not data.get("journal") is Array or data.journal.size()>LIMIT:
		return false
	var candidate = get_script().new()
	for event in data.journal:
		if not event is String or event.length()>16:
			return false
		var parts = event.split(":")
		if parts.size()==3 and parts[0]=="cache" and parts[1].is_valid_int() and parts[2].is_valid_int():
			if not candidate.collect(int(parts[1]),int(parts[2])):
				return false
		elif parts.size()==3 and parts[0]=="quest" and parts[1].is_valid_int() and parts[2].is_valid_int():
			var z = int(parts[1])
			if z<0 or z>=4 or int(parts[2])!=candidate.quest_stage[z] or not candidate.deliver(z):
				return false
		elif parts.size()==2 and parts[0]=="craft" and parts[1].is_valid_int():
			if int(parts[1])!=candidate.gear or not candidate.craft():
				return false
		else:
			return false
		if candidate.journal.back()!=event:
			return false
	collected.assign(candidate.collected)
	quest_stage.assign(candidate.quest_stage)
	gear = candidate.gear
	inventory.assign(candidate.inventory)
	credits = candidate.credits
	xp = candidate.xp
	journal.assign(candidate.journal)
	return true

func ontology(research: int = 0) -> Dictionary:
	var objects: Array = [{"id":"sim:rpg:adventurer","type":"PlayerProgression","properties":{"level":level(research),"xp":xp+clampi(research,0,48)*15,"credits":credits,"inventory":inventory.duplicate(),"scope":"fictional"}}]
	var links: Array = [{"type":"hasAdventurer","from":"sim:world:super-reality","to":"sim:rpg:adventurer"}]
	for zone in 4:
		for i in 4:
			var id = "sim:rpg:cache:%d:%d" % [zone,i]
			objects.append({"id":id,"type":"ResourceCache","properties":{"material":MATERIALS[CACHE_KIND[i]],"collected":has_cache(zone,i),"quantity":3}})
			links.append({"type":"containsCache","from":"sim:research:region:%d" % zone,"to":id})
		for stage in QUESTS.size():
			var id = "sim:rpg:quest:%d:%d" % [zone,stage]
			objects.append({"id":id,"type":"CivicQuest","properties":{"title":QUESTS[stage].name,"completed":quest_stage[zone]>stage,"reward":QUESTS[stage].credits}})
			links.append({"type":"offersQuest","from":"sim:city:%d" % zone,"to":id})
	for i in GEAR.size():
		var id = "sim:rpg:gear:%d" % i
		objects.append({"id":id,"type":"CraftedUpgrade","properties":{"name":GEAR[i].name,"installed":gear>i,"effect":GEAR[i].effect}})
		links.append({"type":"ownsOrCanCraft","from":"sim:rpg:adventurer","to":id})
	return {"objects":objects,"links":links}
