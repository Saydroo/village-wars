import bpy, sys
src, out = sys.argv[sys.argv.index("--") + 1:][:2]
sc = bpy.context.scene
sc.view_settings.view_transform = "Standard"
se = sc.sequence_editor_create()
coll = se.strips
st = coll.new_movie("v", src, channel=1, frame_start=1)
sc.frame_start, sc.frame_end = 1, st.frame_final_duration
sc.render.fps = int(round(st.fps)) if hasattr(st, "fps") else 30
sc.render.resolution_x, sc.render.resolution_y = st.elements[0].orig_width, st.elements[0].orig_height
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = out + "/f_"
print("FRAMES", st.frame_final_duration, "FPS", getattr(st, "fps", "?"))
bpy.ops.render.render(animation=True)
