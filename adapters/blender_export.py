"""Run inside Blender's Python interpreter."""
import sys
from pathlib import Path
import bpy

target = Path(sys.argv[sys.argv.index("--") + 1])
if not bpy.context.scene.objects:
    raise RuntimeError("The Blender scene is empty")
bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB",
                          export_animations=True, export_skins=True, export_morph=True)
