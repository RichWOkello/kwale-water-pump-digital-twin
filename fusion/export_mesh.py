"""Export a Y-up conceptual handpump GLB in metres."""
from pathlib import Path

import numpy as np
import trimesh


def main():
    scene = trimesh.Scene()
    steel, housing, brass = [104,135,147,255], [38,120,146,255], [184,145,70,255]
    polymer, concrete, rubber, water = [216,220,208,255], [178,186,184,255], [54,68,72,255], [82,184,210,125]

    def insert(name, mesh, color):
        mesh.visual.face_colors = color
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    def tube(name, start, end, radius, color, inner=0):
        a, b = np.asarray(start), np.asarray(end)
        length = np.linalg.norm(b - a)
        geometry = (trimesh.creation.annulus(r_min=inner, r_max=radius, height=length, sections=48)
                    if inner else trimesh.creation.cylinder(radius=radius, height=length, sections=48))
        geometry.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], (b - a) / length))
        geometry.apply_translation((a + b) / 2)
        insert(name, geometry, color)

    def vertical(name, base, top, radius, color, inner=0):
        tube(name, [0, base, 0], [0, top, 0], radius, color, inner)

    vertical("Concrete apron", -.15, 0, .5, concrete, .078)
    vertical("Stand", 0, .75, .11, housing, .095)
    vertical("Housing", .75, .97, .1325, housing, .105)
    vertical("Borehole casing", -2.7, -.15, .075, steel, .068)
    vertical("Rising main", -2, 0, .0315, polymer, .026)
    vertical("Cylinder liner", -2.7, -2, .0315, brass, .025)
    vertical("Plunger", -2.44, -2.4, .0235, brass, .006)
    vertical("Upper seal", -2.438, -2.431, .0248, rubber, .023)
    vertical("Lower seal", -2.41, -2.403, .0248, rubber, .023)
    vertical("Plunger non-return valve", -2.397, -2.388, .014, steel)
    vertical("Foot valve", -2.68, -2.655, .024, brass)
    vertical("Reciprocating rod", -2.4, 1.004, .008, steel)
    vertical("Clevis envelope", .99, 1.03, .020, brass, .008)
    vertical("Groundwater representation", -2.9, -2.77, .26, water)
    tube("Outlet", [-.08,.79,0], [-.32,.723,0], .032, steel, .024)
    tube("Pivot pin", [.18,1.02,-.13], [.18,1.02,.13], .014, steel)
    for side in [-1,1]:
        tube(f"Pivot bush {side:+}", [.18,1.02,side*.105], [.18,1.02,side*.121], .0245, brass, .0145)
    handle = trimesh.creation.box(extents=[.83,.032,.042])
    handle.apply_translation([.415,1.02,0])
    insert("Lever handle", handle, steel)
    result = Path(__file__).with_name("kwale_pump_reference.glb")
    result.write_bytes(scene.export(file_type="glb"))
    loaded = trimesh.load_scene(result)
    if len(loaded.geometry) != len(scene.geometry):
        raise RuntimeError("GLB round trip lost named components")
    print(f"{result.name}: {len(loaded.geometry)} named geometries")


if __name__ == "__main__":
    main()
