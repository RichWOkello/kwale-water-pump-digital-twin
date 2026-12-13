"""Generate a conceptual Afridev-style assembly in a new Fusion design."""
from pathlib import Path
import math

import adsk.core
import adsk.fusion

P = adsk.core.Point3D.create
VECTOR = adsk.core.Vector3D.create
LENGTH = adsk.core.ValueInput.createByString
REAL = adsk.core.ValueInput.createByReal
OUTPUT_DIR = None


def occurrence(parent, name, x=0, y=0, z=0, tilt=0, fixed=False, tilt_axis=(1, 0, 0)):
    transform = adsk.core.Matrix3D.create()
    if tilt:
        transform.setToRotation(math.radians(tilt), VECTOR(*tilt_axis), P(0, 0, 0))
    transform.translation = VECTOR(x / 10, y / 10, z / 10)
    result = parent.occurrences.addNewComponent(transform)
    result.component.name = name
    if fixed:
        result.isGrounded = True
    return result


def circle_solid(occ, name, outside, thickness, inside=None):
    component = occ.component
    sketch = component.sketches.add(component.xYConstructionPlane)
    for diameter, expression in (outside, inside) if inside else (outside,):
        circle = sketch.sketchCurves.sketchCircles.addByCenterRadius(P(0, 0, 0), diameter / 20)
        dim = sketch.sketchDimensions.addDiameterDimension(circle, P(diameter / 12, diameter / 12, 0))
        dim.parameter.expression = expression
    count = 2 if inside else 1
    profile = next(profile for profile in sketch.profiles if profile.profileLoops.count == count)
    features = component.features.extrudeFeatures
    body = features.addSimple(profile, LENGTH(thickness),
                              adsk.fusion.FeatureOperations.NewBodyFeatureOperation).bodies.item(0)
    body.name = name
    sketch.isVisible = False
    return body


def cylinder(parent, name, od, span, z, inner=None, *, x=0, y=0, tilt=0, fixed=False, tilt_axis=(1, 0, 0)):
    result = occurrence(parent, name, x, y, z, tilt, fixed, tilt_axis)
    circle_solid(result, name, od, span, inner)
    return result


def motion(root, guide, handle, rod, maximum_stroke):
    sketch = root.sketches.add(root.xZConstructionPlane)
    sketch.name = "Assembly joint references"
    points = sketch.sketchPoints
    pivot_ref = points.add(sketch.modelToSketchSpace(P(18, 0, 102)))
    slider_ref = points.add(sketch.modelToSketchSpace(P(0, 0, 0)))
    create = adsk.fusion.JointGeometry.createByPoint
    joints = root.asBuiltJoints
    custom = adsk.fusion.JointDirections.CustomJointDirection
    pivot_input = joints.createInput(guide, handle, create(pivot_ref))
    if not pivot_input.setAsRevoluteJointMotion(custom, root.yConstructionAxis):
        raise RuntimeError("Could not define the handle pivot")
    pivot = joints.add(pivot_input)
    pivot.name = "Handle pivot"
    slide_input = joints.createInput(guide, rod, create(slider_ref))
    if not slide_input.setAsSliderJointMotion(custom, root.zConstructionAxis):
        raise RuntimeError("Could not define the vertical rod guide")
    slide = joints.add(slide_input)
    slide.name = "Vertical rod guide"
    bounds = slide.jointMotion.slideLimits
    bounds.minimumValue = -maximum_stroke / 2
    bounds.maximumValue = maximum_stroke / 2
    bounds.isMinimumValueEnabled = bounds.isMaximumValueEnabled = True
    link_input = root.motionLinks.createInput(pivot, slide)
    link_input.valueOne = LENGTH("30 deg")
    link_input.valueTwo = LENGTH("90 mm")
    link_input.isReversed = True
    link = root.motionLinks.add(link_input)
    link.name = "Linearized lever to rod"
    sketch.isVisible = False
    return pivot, slide, link


def create_design(site_outlet=False):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    for name, mm, note in [
        ("cylinderBore", 50, "RWSN cylinder liner internal diameter"),
        ("maximumStroke", 225, "RWSN maximum permitted stroke"),
        ("risingMainOD", 63, "RWSN outside diameter"),
        ("risingLength", 2000, "Shortened display segment"),
        ("rodDiameter", 16, "Conceptual pump rod diameter"),
        ("cylinderLength", 700, "Conceptual liner length"),
    ]:
        design.userParameters.add(name, LENGTH(f"{mm} mm"), "mm", note)
    fixed = occurrence(root, "Fixed water path and site", fixed=True)
    base = fixed.component
    cylinder(base, "Concrete foundation", (1000, "1000 mm"), "150 mm", -150, (156, "156 mm"))
    cylinder(base, "Stand", (220, "220 mm"), "750 mm", 0, (190, "190 mm"))
    cylinder(base, "Pump housing", (265, "265 mm"), "220 mm", 750, (210, "210 mm"))
    if site_outlet:
        cylinder(base, "Outlet", (64, "64 mm"), "175 mm", 784, (48, "48 mm"),
                 x=-102, tilt=-100, tilt_axis=(0, 1, 0))
    else:
        cylinder(base, "Outlet", (64, "64 mm"), "175 mm", 795, (48, "48 mm"),
                 x=-98, y=114, tilt=90)
    cylinder(base, "Pivot pin", (28, "28 mm"), "260 mm", 1020, x=180, y=130, tilt=90)
    for y in (-104, 120):
        cylinder(base, "Pivot bush", (49, "49 mm"), "16 mm", 1020,
                 (29, "29 mm"), x=180, y=y, tilt=90)
    cylinder(base, "Borehole casing", (150, "150 mm"), "2550 mm", -2700, (136, "136 mm"))
    cylinder(base, "Rising main", (63, "risingMainOD"), "risingLength", -2000, (52, "52 mm"))
    cylinder(base, "Cylinder liner", (63, "risingMainOD"), "cylinderLength", -2700,
             (50, "cylinderBore"))
    cylinder(base, "Foot valve", (48, "cylinderBore - 2 mm"), "25 mm", -2680)
    cylinder(base, "Reservoir reference volume", (520, "520 mm"), "130 mm", -2900)
    handle = occurrence(root, "Lever handle", x=180, z=1020)
    shape = handle.component.sketches.add(handle.component.xYConstructionPlane)
    shape.sketchCurves.sketchLines.addTwoPointRectangle(P(-18, -2.1, 0), P(65, 2.1, 0))
    handle.component.features.extrudeFeatures.addSimple(
        shape.profiles.item(0), LENGTH("32 mm"), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    shape.isVisible = False
    moving = occurrence(root, "Reciprocating assembly")
    piston = moving.component
    cylinder(piston, "Reciprocating rod", (16, "rodDiameter"), "3404 mm", -2400)
    cylinder(piston, "Connecting clevis envelope", (40, "40 mm"), "40 mm", 990, (16, "rodDiameter"))
    cylinder(piston, "Plunger", (47, "cylinderBore - 3 mm"), "40 mm", -2440, (12, "12 mm"))
    for z in (-2438, -2410):
        cylinder(piston, "Piston seal", (49.6, "cylinderBore - 0.4 mm"), "7 mm", z,
                 (46, "cylinderBore - 4 mm"))
    cylinder(piston, "Plunger non-return valve", (28, "28 mm"), "9 mm", -2397)
    stroke = design.userParameters.itemByName("maximumStroke").value
    pivot, slider, link = motion(root, fixed, handle, moving, stroke)
    pivot.jointMotion.rotationValue = 0
    if abs(slider.jointMotion.slideValue) > .01:
        raise RuntimeError("The motion link did not return to its nominal rest position")
    sections = design.analyses.sectionAnalyses
    section = sections.add(sections.createInput(root.xZConstructionPlane, 0))
    section.name = "Borehole centreline section"
    section.isLightBulbOn = False
    return design


def run(context):
    app = adsk.core.Application.get()
    design = create_design()
    root = design.rootComponent
    app.activeViewport.fit()
    directory = OUTPUT_DIR or (Path(__file__).resolve().parents[1] if "__file__" in globals() else None)
    if directory:
        if not design.exportManager.execute(design.exportManager.createSTEPExportOptions(
                str(directory / "kwale_pump_concept.step"), root)):
            raise RuntimeError("STEP export did not complete")
        if not design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(
                str(directory / "kwale_pump_concept.f3d"), root)):
            raise RuntimeError("Fusion archive export did not complete")
    print(f"{design.allComponents.count} components, {root.asBuiltJoints.count} motion joints, "
          f"{root.motionLinks.count} motion link, {design.userParameters.count} user parameters")
