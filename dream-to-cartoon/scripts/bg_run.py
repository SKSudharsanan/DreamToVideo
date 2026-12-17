# Run with: Blender -b --factory-startup --python bg_run.py -- EP_DIR
# Builds the episode scene in a throwaway background Blender and renders all frames to EP_DIR/render.
import sys, os, bpy
EP = sys.argv[sys.argv.index("--") + 1]
g = {"EP_DIR": EP}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender_build.py")).read(), g)
sc = bpy.data.scenes[g["SCN"]]
sc.render.filepath = os.path.join(EP, "render", "frame_")
sc.render.use_file_extension = True
bpy.ops.render.render(animation=True, scene=sc.name)
open(os.path.join(EP, "render", "DONE"), "w").write("ok")
