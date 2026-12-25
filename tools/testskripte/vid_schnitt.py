# vid_schnitt.py: Kampfvideos hintereinanderschneiden. blender -b --factory-startup --python vid_schnitt.py -- ziel.mp4 breite video.mp4:von_s:bis_s ...
# Holt die Bilder einzeln (Quelle 60 oder 120 Bilder/s) und baut daraus ein Video mit 60 Bildern/s; Schneiden im Strip selbst ergab ein Standbild.
import bpy, os, shutil, sys, tempfile
ziel, breite, *teile = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"; sc.render.resolution_percentage = 100
im = sc.render.image_settings; im.file_format = "JPEG"; im.quality = 95; d = tempfile.mkdtemp(); n = 0
for t in teile:
    src, a, b = t.rsplit(":", 2); se = sc.sequence_editor_create()
    st = se.strips.new_movie("v", src, channel=1, frame_start=1); fps = getattr(st, "fps", 60) or 60; W, H = st.elements[0].orig_width, st.elements[0].orig_height
    sc.render.resolution_x, sc.render.resolution_y = int(breite), int(int(breite) * H / W) // 2 * 2
    for k in range(int((float(b) - float(a)) * 60)):
        sc.frame_set(int((float(a) + k / 60) * fps) + 1); sc.render.filepath = f"{d}/{n:05d}.jpg"; bpy.ops.render.render(write_still=True); n += 1
    sc.sequence_editor_clear()
se = sc.sequence_editor_create(); s = se.strips.new_image("b", f"{d}/00000.jpg", channel=1, frame_start=1)
for i in range(1, n): s.elements.append(f"{i:05d}.jpg")
s.frame_final_duration = n; sc.frame_start, sc.frame_end = 1, n; sc.render.fps = 60
if hasattr(im, "media_type"): im.media_type = "VIDEO"
im.file_format = "FFMPEG"; f = sc.render.ffmpeg; f.format = "MPEG4"; f.codec = "H264"; f.constant_rate_factor = "HIGH"
sc.render.filepath = ziel; bpy.ops.render.render(animation=True); shutil.rmtree(d); print("FERTIG", n)
