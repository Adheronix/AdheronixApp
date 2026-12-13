"""Labeled CAD views of the two scale prints and their actual base attachment."""
import bpy
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/scale_for_base_work'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Adelonix_Stand_and_Tray.blend'))
scene=bpy.context.scene;cam=scene.camera
scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.cycles.samples=24
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def em(name,rgb):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear()
    e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*rgb,1)
    out=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],out.inputs[0]);return m
INK=em('Annotation ivory',(.95,.97,.98));GREEN=em('Annotation mint',(.25,.95,.65));BLUE=em('Annotation blue',(.35,.7,1));AMBER=em('Annotation amber',(1,.65,.2))
labels=[]
def point(u,v,depth=260):return Vector(focus)+cam.rotation_euler.to_quaternion()@Vector((u,v,depth))
def text(body,u,v,size=6,mat=INK):
    d=bpy.data.curves.new('Scale annotation','FONT');d.body=body;d.size=size
    o=bpy.data.objects.new(body,d);scene.collection.objects.link(o);o.location=point(u,v);o.rotation_euler=cam.rotation_euler;d.materials.append(mat);labels.append(o)
def leader(anchor,u,v,mat):
    local=cam.rotation_euler.to_quaternion().inverted()@(Vector(anchor)-Vector(focus))
    a=point(local.x,local.y,261);b=point(u,v,261)
    d=bpy.data.curves.new('Scale leader','CURVE');d.dimensions='3D';d.bevel_depth=.4;d.bevel_resolution=2
    s=d.splines.new('POLY');s.points.add(2)
    for p,co in zip(s.points,[a,b,point(u+8,v,261)]):p.co=(*co,1)
    o=bpy.data.objects.new('Scale leader',d);scene.collection.objects.link(o);d.materials.append(mat);labels.append(o)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1.3,location=a)
    o=bpy.context.object;o.data.materials.append(mat);labels.append(o)
def render(name):scene.render.filepath=str(OUT/'previews'/name);bpy.ops.render.render(write_still=True)

focus=(0,35,65);cam.location=(-360,440,470);aim(cam,focus);cam.data.ortho_scale=410
text('STAND + TRAY | FITTED TO YOUR 260 x 210 mm BASE',-194,139,6.8)
text('Two plastic prints - the silver load cell is real hardware',-194,126,5)
text('01 HOLLOW STAND',-194,75,6,GREEN)
text('Supports the FIXED END only',-194,65,4.3)
leader((-30,98,78),-171,53,GREEN)
text('REAL LOAD CELL',79,84,6)
text('Sensing section stays suspended',79,74,4.1)
leader((0,98,101),80,61,INK)
text('02 FLOATING TRAY',79,23,6,BLUE)
text('Tail bonds to the FREE END',79,12,4.2)
leader((30,98,109),80,0,BLUE)
text('EXISTING BASE SOCKET',-194,-40,5.8,AMBER)
text('Stand key fits here; glue the foot',-194,-51,4.2)
leader((-30,98,15),-171,-63,AMBER)
text('No under-cell bar or separate spacer blocks. The base file is unchanged.',-194,-134,4.8)
text('Sensor size is assumed; compare the real part with the lands before bonding.',-194,-146,4.4)
render('ASSEMBLED_ON_BASE.png')
for o in labels:bpy.data.objects.remove(o,do_unlink=True)
labels.clear()

scene=bpy.data.scenes['02 PRINT ONLY stand and tray - supplied orientations'];bpy.context.window.scene=scene;cam=scene.camera
focus=(150,150,10)
text('PRINT ONLY THESE TWO PLASTIC PARTS',-151,108,6.6)
text('Keep the supplied orientations / 100% scale / intended for supports OFF',-151,96,4.2)
text('01 LOAD-CELL STAND',-151,63,5.7,GREEN)
text('On its closed face, hollow side up',-151,53,4.0)
leader((55,150,14),-130,41,GREEN)
text('02 MEDICINE TRAY',44,24,5.7,BLUE)
text('Flat underside down',44,14,4.2)
leader((175,150,4),45,2,BLUE)
text('No metal sensor or base in this print scene. Both pieces use white Hyper PLA.',-151,-105,4.2)
render('PRINT_THESE_TWO.png')
print('SCALE_PREVIEWS_COMPLETE',flush=True)
