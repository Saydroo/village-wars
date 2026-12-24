# blender -b --python vid_crop.py -- <video> <out_dir> <x0 y0 x1 y1 in 0..1 von oben> <erstes Bild> <Schritt> <Anzahl>
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[:2]; x0, y0, x1, y1 = map(float, a[2:6]); f0, st_, n = map(int, a[6:9])
sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"
st = sc.sequence_editor_create().strips.new_movie("v", src, channel=1, frame_start=1)
W, H = st.elements[0].orig_width, st.elements[0].orig_height
st.transform.offset_x = int(W * (0.5 - (x0 + x1) / 2)); st.transform.offset_y = int(H * ((y0 + y1) / 2 - 0.5))
sc.render.resolution_x, sc.render.resolution_y = int(W * (x1 - x0)), int(H * (y1 - y0)); sc.render.resolution_percentage = 100
st.transform.scale_x = st.transform.scale_y = 1.0
sc.render.image_settings.file_format = "PNG"
print("FRAMES", st.frame_final_duration, W, H)
for i in range(n):
    f = min(f0 + i * st_, st.frame_final_duration); sc.frame_set(f); sc.render.filepath = f"{out}/c_{i:02d}.png"; bpy.ops.render.render(write_still=True)
