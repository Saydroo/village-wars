# haelt die GPU fuer N Sekunden auf hohem Takt (kleine EEVEE-Bilder in Folge), nur zum Messen
import bpy, sys, time
t=time.time()+float(sys.argv[-1]); sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=sc.render.resolution_y=512; sc.eevee.taa_render_samples=64
while time.time()<t: bpy.ops.render.render()
