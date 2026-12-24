# vid_bilder.py: Einzelbilder aus einem Kampfvideo holen. blender -b --python vid_bilder.py -- video.mp4 zielordner breite von bis schritt
import bpy, os, sys
src, ziel, breite, a, b, k = sys.argv[sys.argv.index("--") + 1:]; a, b, k = int(a), int(b), int(k); os.makedirs(ziel, exist_ok=True)
sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"; se = sc.sequence_editor_create()
st = se.strips.new_movie("v", src, channel=1, frame_start=1); W, H = st.elements[0].orig_width, st.elements[0].orig_height
sc.render.resolution_x, sc.render.resolution_y = int(breite), int(int(breite) * H / W) // 2 * 2; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "JPEG"; print("LAENGE", st.frame_duration, "fps", getattr(st, "fps", "?"))
for i in range(a, min(b, st.frame_duration), k):
    sc.frame_set(i + 1); sc.render.filepath = os.path.join(ziel, f"{i:04d}.jpg"); bpy.ops.render.render(write_still=True)
print("FERTIG")
