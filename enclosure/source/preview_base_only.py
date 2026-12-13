"""Render labeled CAD views from the saved Blender assembly; no mesh exports."""
import bpy
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/base_only_work'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Adelonix_BASE_ONLY.blend'))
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

focus=(0,0,42)
cam.location=(350,-420,600);aim(focus);cam.data.ortho_scale=445
scene.render.resolution_x=1600;scene.render.resolution_y=1200
text('ADELONIX | BASE ONLY | 260 x 210 mm',-208,147,7.5)
text('One connected print / original Pi support restored / locating tips removed',-208,134,4.9)
text('ORIGINAL PI SUPPORT',65,91,5.8,GREEN)
text('Locating tips removed - no added blocks',65,80,4.2)
leader((-44,-24.5,75),66,69,GREEN)
text('OPEN MOTOR LAND',84,-14,5.8,ORANGE)
text('30 x 86 mm / position before gluing',84,-25,4.1)
leader((86,-45,19.5),85,-36,ORANGE)
text('BATTERY BAY',-208,-42,5.8,BLUE)
text('124 x 90 mm inside',-208,-53,4.5)
leader((0,-108,12),-180,-64,BLUE)
text('WHEEL CLEARANCES',-208,82,5.8)
text('90 mm openings for existing wheels',-208,71,4.1)
leader((105,-103,25),-180,60,INK)
text('STL size: 210 x 260 x 67 mm. Extra Pi platform and blocks removed.',-208,-145,4.8)
text('Only the base is revised; previous covers do not match this footprint.',-208,-156,4.5)
render('BASE_ONLY.png')
for o in labels:bpy.data.objects.remove(o,do_unlink=True)
labels.clear()
ref=bpy.data.collections.get('90 REFERENCES — owner has part type; dimensions unmeasured')
ref.hide_render=False
focus=(0,0,48);aim(focus)
text('SAME EXISTING WHEELS | MORE ADJUSTMENT SPACE',-208,147,6.8)
text('Reference hardware only - not included in the one-piece STL',-208,134,4.9)
text('Pi rests on its original round supports, with no locating tips.',-208,-147,4.8)
render('BASE_WITH_REFERENCE_HARDWARE.png')
print('BASE_ONLY_PREVIEWS_COMPLETE',flush=True)
