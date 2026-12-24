# blender -b --python vid_schritt.py -- <video> <ordner> <von_s> <bis_s> <schritt_s>: Einzelbilder in festem Abstand
import bpy, sys
src, out, a, b, st_ = sys.argv[sys.argv.index("--") + 1:][:5]
sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"
st = sc.sequence_editor_create().strips.new_movie("v", src, channel=1, frame_start=1)
fps = getattr(st, "fps", 60) or 60; n = st.frame_final_duration
sc.render.resolution_x, sc.render.resolution_y = st.elements[0].orig_width, st.elements[0].orig_height
sc.render.resolution_percentage = 50; sc.render.image_settings.file_format = "PNG"
t = float(a)
while t <= float(b) and t * fps < n:
    sc.frame_set(int(t * fps) + 1); sc.render.filepath = f"{out}/t_{int(round(t * 1000)):05d}.png"; bpy.ops.render.render(write_still=True); t += float(st_)
print("BILDER", n, fps)
