"""Render labeled CAD views from the saved Blender assembly; no mesh exports."""
import bpy
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/current_work'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Adelonix_CURRENT_Inventory_Layout.blend'))
scene=bpy.context.scene; cam=scene.camera
scene.render.resolution_x=1500; scene.render.resolution_y=1100
scene.render.resolution_percentage=100; scene.cycles.samples=32

def aim(point):
    cam.rotation_euler=(Vector(point)-cam.location).to_track_quat('-Z','Y').to_euler()

def emission(name,color):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    nodes=m.node_tree.nodes; nodes.clear()
    n=nodes.new('ShaderNodeEmission'); n.inputs['Color'].default_value=(*color,1)
    n.inputs['Strength'].default_value=1
    out=nodes.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(n.outputs[0],out.inputs[0])
    return m

INK=emission('Annotation ivory',(.93,.96,.96))
RED=emission('Annotation red',(1,.12,.08))
BLUE=emission('Annotation blue',(.2,.55,1))
GREEN=emission('Annotation mint',(.25,.95,.65))
ORANGE=emission('Annotation amber',(1,.65,.2))
labels=[]

def panel_point(u,v,depth=0):
    return Vector(focus)+cam.rotation_euler.to_quaternion()@Vector((u,v,depth))

def text(body,u,v,size=6,mat=INK):
    data=bpy.data.curves.new('CAD annotation','FONT'); data.body=body
    data.size=size; data.align_x='LEFT'; data.space_line=1.2
    o=bpy.data.objects.new(body,data); scene.collection.objects.link(o)
    o.location=panel_point(u,v,200); o.rotation_euler=cam.rotation_euler
    data.materials.append(mat); labels.append(o)

def leader(anchor,u,v,mat):
    # Leaders project onto the actual CAD anchors; annotations are not prints.
    q=cam.rotation_euler.to_quaternion()
    local=q.inverted()@(Vector(anchor)-Vector(focus))
    start=panel_point(local.x,local.y,201); end=panel_point(u,v,201)
    data=bpy.data.curves.new('CAD leader','CURVE'); data.dimensions='3D'
    data.bevel_depth=.38; data.bevel_resolution=2
    s=data.splines.new('POLY'); s.points.add(2)
    for p,co in zip(s.points,[start,end,panel_point(u+8,v,201)]): p.co=(*co,1)
    o=bpy.data.objects.new('Annotation leader',data); scene.collection.objects.link(o)
    data.materials.append(mat); labels.append(o)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1.3,location=start)
    dot=bpy.context.object; dot.data.materials.append(mat); labels.append(dot)

def render(name):
    scene.render.filepath=str(OUT/'previews'/name)
    bpy.ops.render.render(write_still=True)

# Current enlarged assembly; all reference dimensions stay unscaled.
focus=(0,0,70)
cam.location=(430,-520,390); aim(focus); cam.data.ortho_scale=500
scene.render.resolution_x=1600; scene.render.resolution_y=1200

def clear_labels():
    for o in labels: bpy.data.objects.remove(o,do_unlink=True)
    labels.clear()

def show_base_hardware():
    for o in scene.objects:
        if o.type!='MESH' or o.name.startswith('studio floor'): continue
        o.hide_render=not (o.name.startswith(('B01_','R01_','R02_','P02_','P03_')) or any(c.name.startswith('90 REFERENCES') for c in o.users_collection))
        if any(t in o.name for t in ['LCD','camera','button','buzzer','LED','ultrasonic']): o.hide_render=True

show_base_hardware()
text('ADELONIX | 300 x 240 mm ONE-PIECE BASE',-234,167,8)
text('More room for hardware, wiring and glue mounting',-234,152,6)
text('240 mm wide / 300 mm long / 70.8 mm base height',-234,-158,5.8)
text('Exact bed-length limit: no outer brim or skirt. New slicing required.',-234,-172,5)
render('LARGE_BASE.png'); clear_labels()

# Complete matching casing with actual-size controls.
for o in scene.objects:
    if o.type=='MESH':o.hide_render=False
focus=(0,-8,78)
cam.location=(430,-520,340);aim(focus);cam.data.ortho_scale=500
text('ADELONIX | MATCHING 300 x 240 mm CASING',-234,167,8)
text('LCD1602, camera, red/blue LEDs and small black tactile button',-234,152,5.6)
text('RED LED',-234,35,7,RED)
leader((-96,-142,57),-205,22,RED)
text('BLUE LED',135,70,7,BLUE)
leader((96,-142,57),136,57,BLUE)
text('SMALL BLACK BUTTON',130,5,6.8,ORANGE)
text('Integral glue seat above wheel',130,-7,4.7)
leader((118.8,-95,86),131,-20,ORANGE)
text('One spool of white PLA; colours identify parts. Hardware sizes remain unmeasured.',-234,-170,4.9)
render('CONTROLS.png');clear_labels()

# Exploded scale joint at its new rear position. Only the post/tray are prints.
for o in scene.objects:
    if o.type!='MESH' or o.name.startswith('studio floor'):continue
    o.hide_render=not (o.name.startswith(('B01_','P02_','P03_')) or 'repaired load cell' in o.name)
    if o.name.startswith(('P02_','P03_')) or 'repaired load cell' in o.name:o.location.z+=30
focus=(0,45,65)
cam.location=(-420,520,480);aim(focus);cam.data.ortho_scale=460
text('KEYED POST + WIDER FLOATING TRAY',-216,154,7.5)
text('Scale assembly raised 30 mm here to reveal the joint',-216,141,5.2)
text('HOLLOW POST',-216,77,6.5,GREEN)
leader((-30,120,90),-193,64,GREEN)
text('SILVER = REAL SENSOR',85,86,6)
leader((27,118,132),86,72,INK)
text('POST KEY / BASE SOCKET',85,-42,6,ORANGE)
leader((-30,118,13),86,-55,ORANGE)
text('Glue the foot on the integral landing. No loose spacer blocks or under-cell bar.',-216,-150,5)
render('POST_JOINT.png');clear_labels()

# Restore geometry locations and show the installed rear module inside base.
for o in scene.objects:
    if o.name.startswith(('P02_','P03_')) or 'repaired load cell' in o.name:o.location.z-=30
    if o.type!='MESH' or o.name.startswith('studio floor'):continue
    o.hide_render=not (o.name.startswith(('B01_','R01_','R02_')) or any(t in o.name for t in ['powered side wheel','working TT motor','temporary rear wheel','faulty rear TT motor','rear shaft']))
focus=(0,25,35)
cam.location=(420,520,460);aim(focus);cam.data.ortho_scale=450
text('REAR SUPPORT | ASSEMBLED INSIDE BASE',-211,150,7.4)
text('Longer rear pin reaches the side of the wider enclosure',-211,137,5.3)
text('REAR MOUNT',85,52,6.4,GREEN)
leader((53,115,24.3),86,39,GREEN)
text('PIN HEAD',85,-35,6.4,ORANGE)
leader((124.3,144.1,17),86,-48,ORANGE)
text('THIRD WHEEL',-211,-50,6.4)
leader((0,151,44),-180,-63,INK)
text('Temporary fixed-axis rear wheel; loaded rolling and turning remain untested.',-211,-148,4.9)
render('REAR_ASSEMBLED.png');clear_labels()
print('LARGE_CURRENT_PREVIEWS_COMPLETE',flush=True)
