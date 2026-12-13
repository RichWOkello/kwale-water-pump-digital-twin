"""Build a native Fusion site cutaway and a separate measured terrain view."""
import importlib.util
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import adsk.core
import adsk.fusion

PROJECT_DIR = None
P = adsk.core.Point3D.create
V = adsk.core.Vector3D.create
SITE = "Mabovo Mrima"
CONTEXT = "Measured terrain | Mabovo Mrima"
LOCAL = "Site cutaway | illustrative layers"
WATER = "Water path | illustrative"


def project():
    return PROJECT_DIR or Path(__file__).resolve().parents[2]


def module(name, relative_file):
    spec = importlib.util.spec_from_file_location(name, project() / relative_file)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


class AppearanceSet:
    def __init__(self, app, design):
        self.design = design
        self.library = app.materialLibraries.itemByName("Fusion Appearance Library")
        self.cache = {}

    def appearance(self, original, label=None, rgb=None):
        name = label or original
        if name not in self.cache:
            source = self.library.appearances.itemByName(original)
            if not source:
                raise RuntimeError(f"Fusion Appearance Library is missing {original}")
            color = self.design.appearances.addByCopy(source, name)
            if rgb:
                for field in ("generic_diffuse", "opaque_albedo", "surface_albedo"):
                    prop = adsk.core.ColorProperty.cast(color.appearanceProperties.itemById(field))
                    if prop:
                        prop.value = adsk.core.Color.create(*rgb, 255)
            self.cache[name] = color
        return self.cache[name]


def insert_mesh(component, name, triangles, appearance, geometry):
    with TemporaryDirectory(prefix="kwale-fusion-") as directory:
        path = Path(directory) / "surface.stl"
        geometry.write_stl(path, triangles)
        feature = component.features.baseFeatures.add()
        feature.name = name
        feature.startEdit()
        imported = component.meshBodies.add(str(path), adsk.fusion.MeshUnits.MillimeterMeshUnit, feature)
        if not imported or imported.count != 1:
            raise RuntimeError(f"Could not import {name} mesh")
        imported.item(0).name = name
        feature.finishEdit()
    mesh = component.meshBodies.item(component.meshBodies.count - 1)
    mesh.name = name
    mesh.appearance = appearance
    mesh.displayOverrides.isSuppressFaceGroupColors = True
    mesh.displayOverrides.isSuppressTriangleEdges = True
    return mesh


def solids(component, name, bodies, appearance, opacity=1):
    base = component.features.baseFeatures.add()
    base.name = name
    base.startEdit()
    for number, body in enumerate(bodies, 1):
        native = component.bRepBodies.add(body, base)
        native.name = f"{name} {number:02}"
    base.finishEdit()
    for body in component.bRepBodies:
        if body.name.startswith(name):
            body.appearance = appearance
            body.opacity = opacity


def scene_camera(design, mode, save_name=None):
    app = adsk.core.Application.get()
    views = {
        "cutaway": ((480, -650, 270), (0, 0, -88), 610),
        "outlet": ((-153, -224, 113), (-18, 0, 49), 190),
        "terrain": ((145000, -245000, 160000), (0, 0, 6500), 235000),
    }
    eye, target, extent = views[mode]
    camera = app.activeViewport.camera
    camera.cameraType = adsk.core.CameraTypes.OrthographicCameraType
    camera.eye = P(*eye)
    camera.target = P(*target)
    camera.upVector = V(0, 0, 1)
    camera.viewExtents = extent
    camera.isFitView = False
    camera.isSmoothTransition = False
    app.activeViewport.visualStyle = adsk.core.VisualStyles.ShadedVisualStyle
    app.activeViewport.camera = camera
    if save_name:
        design.namedViews.add(camera, save_name)
    app.activeViewport.refresh()


def add_terrain(base, root, site, appearance, geo):
    regional = base.occurrence(root, CONTEXT, fixed=True)
    component = regional.component
    h = site["step"] * (site["size"] - 1) * 500
    top = lambda x, y: 1000 * geo.sample(site, x/1000, y/1000)
    triangles = geo.heightfield(-h, h, -h, h, site["size"] - 1, top)
    bands = [[], [], [], []]
    minimum, maximum = (site["min"]-site["center"])*100, (site["max"]-site["center"])*100
    for triangle in triangles:
        z = sum(v[2] for v in triangle) / 3
        tier = max(0, min(3, int(4 * (z-minimum) / max(1,maximum-minimum))))
        bands[tier].append(triangle)
    for index, (rgb, terrain) in enumerate(zip([(95,112,66),(126,135,82),(155,147,91),(174,149,104)], bands),1):
        if terrain:
            label = f"Measured elevation band {index}"
            color = appearance.appearance("Plastic - Matte (Gray)", label, rgb)
            insert_mesh(component, label, terrain, color, geo)
    marker = appearance.appearance("Paint - Enamel Glossy (Yellow)")
    manager = adsk.fusion.TemporaryBRepManager.get()
    solids(component, "Published pump position marker",
           [manager.createCylinderOrCone(P(0,0,0),490,P(0,0,3900),490)],marker)
    local = base.occurrence(root, LOCAL, fixed=True)
    ground = local.component
    slope = lambda x,y: 1000*geo.sample(site,x/1000,y/1000)
    first = lambda x,y: geo.section_horizon(x,y,510)
    second = lambda x,y: geo.section_horizon(x,y,1320)
    third = lambda x,y: geo.section_horizon(x,y,2140)
    rows = [
        ("Interpolated local ground surface", (134,100,72), -2520, 2520, 1650, 4100,
         lambda x,y: slope(x,y)-170, lambda x,y: slope(x,y)-365),
        ("Lateritic topsoil | illustrative", (143,104,73), -2000,2000, 390,1650,
         lambda x,y: slope(x,y)-170, first),
        ("Weathered subsoil | illustrative", (129,91,67), -2000,2000, 390,1650, first, second),
        ("Weathered rock | illustrative", (110,88,74), -2000,2000, 390,1650, second, third),
        ("Saturated formation | illustrative", (78,78,70), -2000,2000, 390,1650,
         third, lambda x,y: -3030),
    ]
    for index, (name, rgb, west, east, south, north, upper, lower) in enumerate(rows):
        color = appearance.appearance("Plastic - Matte (Gray)", name, rgb)
        triangles = geo.heightfield(west,east,south,north,24,upper,lower)
        if index:
            triangles = geo.erode_cut_face(triangles)
        insert_mesh(ground,name,triangles,color,geo)


def dress_pump(root, appearance):
    steel = appearance.appearance("Steel - Galvanized (Small)")
    brass = appearance.appearance("Brass - Matte")
    black = appearance.appearance("Plastic - Matte (Black)")
    pipe = appearance.appearance("Plastic - Translucent Matte (White)")
    blue = appearance.appearance("Paint - Metallic (Blue)")
    concrete = appearance.appearance("Plastic - Matte (Gray)", "Concrete apron reference", (168,164,153))
    for occ in root.allOccurrences:
        name = occ.component.name
        for body in occ.component.bRepBodies:
            body.appearance = steel
            if name.startswith("Piston seal"):
                body.appearance = black
            elif name.startswith(("Plunger", "Foot valve", "Pivot bush")):
                body.appearance = brass
            elif name in ("Stand", "Outlet"):
                body.appearance = blue
            elif name in ("Rising main", "Borehole casing", "Cylinder liner"):
                body.appearance = pipe
                body.opacity = .13 if name == "Borehole casing" else .42
            elif name == "Concrete foundation":
                body.appearance = concrete
        if name == "Reservoir reference volume":
            occ.isLightBulbOn = False


def add_pump_details(base, root, look):
    fixed = named_occurrence(root, "Fixed water path and site").component
    top = base.cylinder(fixed,"Head cover",(275,"275 mm"),"24 mm",970,(24,"24 mm"))
    top.component.bRepBodies.item(0).appearance = look.appearance("Steel - Galvanized (Small)")
    lever = named_occurrence(root,"Lever handle").component
    manager = adsk.fusion.TemporaryBRepManager.get()
    grip = manager.createCylinderOrCone(P(47,0,1.6),2.92,P(67,0,1.6),2.92)
    solids(lever,"Lever grip",[grip],look.appearance("Plastic - Matte (Black)"))


def add_water(base, root, look, geo):
    manager = adsk.fusion.TemporaryBRepManager.get()
    group = base.occurrence(root,WATER,fixed=True).component
    water = look.appearance("Water - Swimming Pool")
    water_level = look.appearance("Plastic - Translucent Glossy (Blue)", "Borehole water display", (62,153,175))
    droplet = look.appearance("Plastic - Glossy (Blue)", "Illustrative water tracer",(23,154,199))
    column = manager.createCylinderOrCone(P(0,0,-269),6.61,P(0,0,-182),6.61)
    pipe_zone = manager.createCylinderOrCone(P(0,0,-270),3.21,P(0,0,-181),3.21)
    if not manager.booleanOperation(column, pipe_zone, adsk.fusion.BooleanTypes.DifferenceBooleanType):
        raise RuntimeError("Could not section the water inside the borehole")
    solids(group,"Borehole water below illustrative water level",[column],water_level,.78)
    rising = manager.createCylinderOrCone(P(0,0,-199),1.85,P(0,0,73.5),1.85)
    rod_space = manager.createCylinderOrCone(P(0,0,-200),.83,P(0,0,74),.83)
    if not manager.booleanOperation(rising, rod_space, adsk.fusion.BooleanTypes.DifferenceBooleanType):
        raise RuntimeError("Could not form the annular water column")
    solids(group,"Water in rising main",[rising],water,.55)
    vessel = base.cylinder(group,"Collection pail",(220,"220 mm"),"245 mm",0,(202,"202 mm"),x=-359)
    for body in vessel.component.bRepBodies:
        body.appearance = look.appearance("Plastic - Matte (Yellow)")
    collected=manager.createCylinderOrCone(P(-35.9,0,2),9.9,P(-35.9,0,15),9.9)
    solids(group,"Collected water",[collected],water,.7)
    for phase in range(4):
        visible=base.occurrence(root,f"Delivery water | phase {phase+1}")
        droplets=[]
        jet_times = [i*(.015+phase*.001) for i in range(7)]
        for start,end in zip(jet_times,jet_times[1:]):
            droplets.append(manager.createCylinderOrCone(
                P(*geo.jet_point(start)),geo.jet_radius(start),
                P(*geo.jet_point(end)),geo.jet_radius(end)))
        for particle in range(10):
            t=.1+(particle+phase/4)*.024
            if t < .319:
                droplets.append(manager.createSphere(P(*geo.jet_point(t)),.78-.24*t))
        solids(visible.component,"Outlet droplet",droplets,droplet,.94)
        visible.isLightBulbOn=False


def named_occurrence(root, name):
    return next((occ for occ in root.occurrences if occ.component.name == name), None)


def set_mode(design, mode):
    root = design.rootComponent
    regional = mode == "terrain"
    for occ in root.occurrences:
        selected = occ.component.name
        if selected.startswith("Delivery water |"):
            occ.isLightBulbOn = False
        elif selected == CONTEXT:
            occ.isLightBulbOn = regional
        else:
            occ.isLightBulbOn = not regional
    for joint in root.asBuiltJoints:
        joint.isLightBulbOn = False
    adsk.doEvents()
    scene_camera(design,mode)
    if regional:
        adsk.doEvents()
        adsk.core.Application.get().activeViewport.fit()
        scene_camera(design,mode)
    adsk.doEvents()


def pose(design, phase, geo):
    angle, frame = geo.flow_pose(phase)
    root=design.rootComponent
    pivot=root.asBuiltJoints.itemByName("Handle pivot").jointMotion
    pivot.rotationValue=math.radians(angle)
    for i in range(4):
        occ = named_occurrence(root, f"Delivery water | phase {i+1}")
        occ.isLightBulbOn = i == frame
    return root.asBuiltJoints.itemByName("Vertical rod guide").jointMotion.slideValue


def build():
    app=adsk.core.Application.get()
    base=module("kwale_handpump_base", "fusion/KwalePump/KwalePump.py")
    geo=module("kwale_site_geometry", "fusion/KwaleSite/site_geometry.py")
    site=geo.read_site(project()/"web/terrain-data.js")
    design=base.create_design(site_outlet=True)
    root=design.rootComponent
    look=AppearanceSet(app,design)
    dress_pump(root,look)
    add_pump_details(base,root,look)
    add_terrain(base,root,site,look,geo)
    add_water(base,root,look,geo)
    design.attributes.add("KwaleSite","location",f"{site['name']}, {site['lat']}, {site['lon']}")
    design.attributes.add("KwaleSite","terrainSource",site["source"])
    design.attributes.add("KwaleSite","terrainSHA256",site["sourceSha256"])
    design.attributes.add("KwaleSite","coordinateConvention","X east, Y north, Z relative to 59.5 m pump datum")
    design.attributes.add("KwaleSite","simulationScope","Kinematic water visualization. Underground layers and water depth are illustrative.")
    set_mode(design,"terrain")
    scene_camera(design,"terrain","Measured terrain camera")
    set_mode(design,"outlet")
    scene_camera(design,"outlet","Outlet camera")
    set_mode(design,"cutaway")
    scene_camera(design,"cutaway","Site cutaway camera")
    pose(design,.25,geo)
    return design, geo


def play(design, geo, cycles=2, fps=16, period=2):
    app=adsk.core.Application.get()
    frames=max(8,round(fps*period))
    start=time.monotonic()
    for index in range(frames*cycles+1):
        remaining=start+index/fps-time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        pose(design,index/frames,geo)
        app.activeViewport.refresh()
        adsk.doEvents()
    pose(design,.25,geo)
    app.activeViewport.refresh()


def export_archive(design):
    archive=project()/"fusion/kwale_mabovo_site.f3d"
    options=design.exportManager.createFusionArchiveExportOptions(str(archive),design.rootComponent)
    if not design.exportManager.execute(options):
        raise RuntimeError("Could not export the site archive")
    return archive


def run(context):
    design, geo=build()
    print(export_archive(design))
