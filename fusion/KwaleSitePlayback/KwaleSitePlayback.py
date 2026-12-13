"""Drive the native Kwale Fusion archive without rebuilding its geometry."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import adsk.core
import adsk.fusion


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design or not design.attributes.itemByName("KwaleSite", "terrainSource"):
        ui.messageBox("Open kwale_mabovo_site.f3d before running playback.")
        return
    root = Path(__file__).resolve().parents[2]
    spec = spec_from_file_location("kwale_site_scene", root / "fusion/KwaleSite/KwaleSite.py")
    scene = module_from_spec(spec)
    spec.loader.exec_module(scene)
    scene.PROJECT_DIR = root
    geo = scene.module("kwale_site_geometry", "fusion/KwaleSite/site_geometry.py")
    answer, cancelled = ui.inputBox(
        "Choose play, cutaway, outlet, or terrain.", "Kwale Fusion site", "play")
    if cancelled:
        return
    mode = answer.strip().lower()
    if mode == "play":
        scene.set_mode(design, "cutaway")
        scene.play(design, geo)
    elif mode in {"cutaway", "outlet", "terrain"}:
        scene.set_mode(design, mode)
        if mode != "terrain":
            scene.pose(design, .25, geo)
    else:
        ui.messageBox("Valid choices: play, cutaway, outlet, or terrain.")
