"""Run in an empty, saved UE5 desktop map via Execute Python Script."""
import math
import os

import unreal as u

automated = os.environ.get("STARFALL_GENERATE") == "1"
if automated:
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.new_level("/Game/StarfallPark/Plaza"):
        raise RuntimeError("Could not create Plaza")
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assets = u.EditorAssetLibrary
materials = u.MaterialEditingLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
root = "/Game/StarfallPark/Materials"
if assets.does_directory_exist(root):
    raise RuntimeError("Starfall material directory already exists. Use a clean project.")
if any(a.get_actor_label().startswith("Starfall_") for a in actors.get_all_level_actors()):
    raise RuntimeError("Park already present.")
assets.make_directory(root)


def finish(name, color, metallic, roughness, energy=0):
    mat = tools.create_asset(name, root, u.Material, u.MaterialFactoryNew())
    for i, (value, prop) in enumerate([
        (color, u.MaterialProperty.MP_BASE_COLOR),
        (metallic, u.MaterialProperty.MP_METALLIC),
        (roughness, u.MaterialProperty.MP_ROUGHNESS),
        (tuple(v * energy for v in color), u.MaterialProperty.MP_EMISSIVE_COLOR)
    ]):
        rgb = isinstance(value, tuple)
        node = materials.create_material_expression(
            mat, u.MaterialExpressionConstant3Vector if rgb else u.MaterialExpressionConstant,
            -480, i * 200)
        node.set_editor_property("constant" if rgb else "r", u.LinearColor(*value, 1) if rgb else value)
        if not materials.connect_material_property(node, "", prop):
            raise RuntimeError(name)
    materials.recompile_material(mat)
    assets.save_loaded_asset(mat)
    return mat


stone = finish("Pearl", (.77, .68, .58), .08, .45)
slate = finish("Midnight", (.032, .044, .09), .42, .21)
brass = finish("Brass", (.95, .54, .17), .89, .24)
warm = finish("Amber", (1., .44, .08), .2, .25, 9.)
ice = finish("Ice", (.02, .57, 1.), .3, .25, 6.)
meshes = {n: u.load_asset("/Engine/BasicShapes/" + n) for n in ("Cylinder", "Cone", "Sphere", "Cube")}
V = u.Vector


def place(kind, p, size, mat, angle=0):
    obj = actors.spawn_actor_from_object(meshes[kind], V(*p), u.Rotator(roll=angle))
    obj.set_actor_label("Starfall_" + kind)
    obj.set_actor_scale3d(V(*size))
    obj.static_mesh_component.set_material(0, mat)
    return obj


def light(cls, p, power, tint, pitch=0):
    obj = actors.spawn_actor_from_class(cls, V(*p), u.Rotator(pitch=pitch, yaw=27))
    obj.set_actor_label("Starfall_Light")
    comp = obj.get_component_by_class(u.LightComponent)
    comp.set_editor_property("intensity", power)
    comp.set_editor_property("light_color", u.Color(*tint, 255))
    return comp


place("Cube", (0, 0, -15), (140, 140, .3), slate)
for i in range(-3, 4):
    x, y, h = 2900 - abs(i)*200, i*400, 2200-abs(i)*400
    place("Cylinder", (x, y, h/2), (5.2, 5.2, h/100), stone)
    place("Cone", (x, y, h+400), (6, 6, 8), slate)
    for z in (80, h-50, h):
        place("Cylinder", (x, y, z), (5.55, 5.55, .22), brass)
    for z in range(250, h-90, 340):
        for off in (-90, 0, 90):
            place("Cube", (x-241, y+off, z), (.47, .46, 1.6), warm)
    place("Sphere", (x, y, h+805), (.42, .42, .42), warm)
for i in range(24):
    a = i*math.pi/12
    place("Cube", (1400, -1900+450*math.sin(a), 1000+450*math.cos(a)),
          (.13, .13, 9), brass, i*15)
    place("Sphere", (1400, -1900+900*math.sin(a), 1000+900*math.cos(a)), (1, 1, 1), ice)
    place("Cylinder", (1400+500*math.cos(a), 1900+500*math.sin(a), 300), (.12, .12, 6), brass)
place("Cone", (1400, 1900, 750), (13, 13, 3), brass)
place("Cylinder", (1400, 1900, 25), (12, 12, .5), stone)
for y in (-500, 500):
    for x in range(-1400, 2100, 500):
        place("Cylinder", (x, y, 150), (.16, .16, 3), brass)
        place("Sphere", (x, y, 310), (.44, .44, .44), warm)
        lamp = light(u.PointLight, (x, y, 280), 1200, (255, 179, 92))
        lamp.set_editor_property("attenuation_radius", 650)
        lamp.set_editor_property("cast_shadows", False)
for x, y in [(-1100, 0), (100, -1400), (100, 1400), (1100, 0)]:
    place("Sphere", (x, y, 135), (.84, .84, .84), stone)
    place("Sphere", (x-18, y, 135), (.64, .64, .64), slate)
    for offset in (-13, 13):
        place("Sphere", (x-48, y+offset, 135), (.12, .12, .12), ice)
# Raised brass joints, contrasting paving and layered wheel rim.
for i in range(19):
    place("Cube", (-1800+i*200, 0, 0.4), (.025, 8, .008), brass)
for side in (-1, 1):
    for y in (210, 375, 391):
        place("Cube", (0, side*y, .4), (38, .04, .008), brass)
    for x in range(-1600, 2000, 400):
        place("Cylinder", (x, side*780, 32), (2.2, 2.2, .64), stone)
        place("Cylinder", (x, side*780, 68), (2.3, 2.3, .08), brass)
        place("Cylinder", (x, side*780, 215), (.25, .25, 3), slate)
        for z in range(300, 600, 85):
            r = (690-z)/110
            place("Cone", (x, side*780, z), (r, r, 2.4), slate)
for i in range(48):
    a = (i+.5)*math.pi/24
    place("Cube", (1400, -1900+900*math.sin(a), 1000+900*math.cos(a)),
          (.22, 1.19, .19), warm if i%2 else brass, math.degrees(a))
sun = light(u.DirectionalLight, (0, 0, 4000), 6, (255, 194, 145), -12)
sun.set_editor_property("atmosphere_sun_light", True)
for cls in (u.SkyAtmosphere, u.SkyLight, u.ExponentialHeightFog):
    actors.spawn_actor_from_class(cls, V(0, 0, 0))
cam = actors.spawn_actor_from_class(u.CineCameraActor, V(-2500, 0, 215), u.Rotator(pitch=12))
cam.get_cine_camera_component().set_editor_property("current_focal_length", 21.)
if automated:
    mode = u.load_class(None, "/Game/VRTemplate/Blueprints/VRGameMode.VRGameMode_C")
    if not mode:
        raise RuntimeError("Epic VR template game mode missing")
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    actors.spawn_actor_from_class(u.PlayerStart, V(-1600, 0, 100))
    if not levels.save_current_level():
        raise RuntimeError("Plaza save failed")
    with open(os.path.join(u.Paths.project_saved_dir(), "Starfall.ready"), "w") as f:
        f.write("Plaza")
else:
    u.log("Starfall staged. Pilot the CineCameraActor and save manually.")
