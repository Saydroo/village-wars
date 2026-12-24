# vid_schnitt.py: Kampfvideos hintereinanderschneiden. blender -b --python vid_schnitt.py -- ziel.mp4 breite video.mp4:von:bis ...
import bpy, sys
ziel, breite, *teile = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"; se = sc.sequence_editor_create(); pos = 1
for i, t in enumerate(teile):
    src, a, b = t.rsplit(":", 2); a, b = int(a), int(b)
    st = se.strips.new_movie(f"v{i}", src, channel=1 + i % 2, frame_start=pos - a); W, H = st.elements[0].orig_width, st.elements[0].orig_height
    st.frame_final_start = pos; st.frame_final_end = pos + b - a; pos += b - a
sc.frame_start, sc.frame_end = 1, pos - 1; sc.render.fps = 60; sc.render.frame_map_old = 100
sc.render.resolution_x, sc.render.resolution_y = int(breite), int(int(breite) * H / W) // 2 * 2; sc.render.resolution_percentage = 100
im = sc.render.image_settings
if hasattr(im, "media_type"): im.media_type = "VIDEO"
im.file_format = "FFMPEG"; f = sc.render.ffmpeg; f.format = "MPEG4"; f.codec = "H264"; f.constant_rate_factor = "HIGH"
sc.sequence_editor.show_overlay_frame = False; sc.render.filepath = ziel; bpy.ops.render.render(animation=True); print("FERTIG", pos - 1)
