"""Base only: original raised Pi support, with ONLY its locating pins removed.
Unknown physical dimensions remain placeholders: this is not a measured-fit release.
"""
import bpy, bmesh, math, json, sys, zipfile, shutil
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_geometry import material, move_coll, finish, cube, cyl, mesh, union, cut, rounded, ring, prism, qa, export_stl, world_verts
from stl_check import stl

ROOT=Path(__file__).resolve().parents[1]
P=json.loads((ROOT/'source/base_only.json').read_text())
OUT=ROOT/'output/base_only_work'
for d in ['previews']:
    (OUT/d).mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name!='Collection': bpy.data.collections.remove(c)
scene=bpy.context.scene; scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=.001
scene.unit_settings.length_unit='MILLIMETERS'
def coll(name):
    c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
BASE=coll('01 PRINT — single-piece base')
REF=coll('90 REFERENCES — owner has part type; dimensions unmeasured')
STUDIO=coll('99 Studio')
WHITE=material('White Hyper PLA',(.80,.84,.84))
DARK=material('Graphite preview identifier',(.045,.062,.075))
MINT=material('Joint identifier',(.13,.58,.38))
BLUE=material('Floating tray identifier',(.13,.38,.55))
YELLOW=material('Actual TT style — reference only',(.88,.61,.035))
RUBBER=material('Bought tyre — reference only',(.025,.03,.034),.7)
METAL=material('Metal reference',(.4,.48,.53),.28,.7)
PCB=material('Electronics reference',(.02,.21,.13))
LED_RED=material('Red LED reference',(.8,.018,.01))
LED_BLUE=material('Blue LED reference',(.025,.14,.9))
parts=[]; hardware=[]; references=[]
groups={BASE:'base'}
def part(o,name,group,mat=WHITE,note='',rotation=None,alternative=False):
    finish(o,name,mat); move_coll(o,group)
    o['printable']=True; o['measured_fit']=False; o['note']=note; o['cad_revision']='CURRENT'
    parts.append(dict(object=o,name=name,group=groups[group],note=note,rotation=rotation,alternative=alternative))
    if alternative: o.hide_render=True; o.hide_set(True)
    return o
def ref(o,check=True):
    move_coll(o,REF); o['printable']=False; o['actual_dimensions_confirmed']=False
    references.append(o)
    if check: hardware.append(o)
    return o
def box(name,w,l,z0,z1,x=0,y=0,bevel=0): return cube(name,(w,l,z1-z0),(x,y,(z0+z1)/2),bevel=bevel)
def xz_prism(name,profile,y0,y1):
    n=len(profile); verts=[(x,y,z) for y in [y0,y1] for x,z in profile]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,verts,faces)

W=P['body_width'];L=P['body_length'];Z=P['base_bottom'];F=P['floor_top']
R=P['wheel_diameter_placeholder']/2
clear_r=P['wheel_clearance_diameter']/2;clear_w=P['wheel_clearance_width']
motor_x=P['drive_motor_centre_x'];motor_y=P['drive_motor_centre_y']
axle_y=P['drive_axle_y'];wheel_x=P['drive_wheel_centre_x'];DY=P['rear_shift_y']
cell_y=P['cell_y'];pi_x=-5

# One continuous floor, with larger functional bays rather than empty border.
base=rounded('260 x 210 single base',W,L,12,Z,F)
union(base,ring('perimeter rim',W,L,12,F-.2,35,2.8))
union(base,ring('enlarged battery glue bay',130,96,4,F-.2,32,3,cy=-70))
for x in [-42,42]:
    for y in [-100,-40]:cut(base,rounded('battery wire slot',4,12,1.5,Z-1,F+1,cx=x,cy=y))

# Wider open platforms, with an inner guide and two widely separated end stops.
# Real motor is positioned before gluing; there is no tight snap-fit pocket.
for s in [-1,1]:
    x=s*motor_x
    union(base,box('30 x 86 motor glue landing',30,86,F-.2,19.5,x,motor_y),
          box('inner motor guide',3,92,F-.2,23,s*(motor_x-16.2),motor_y))
    for y in [motor_y-44.5,motor_y+44.5]:
        union(base,box('motor adjustable end limit',26,3,F-.2,23,x-2*s,y))
    for y in [motor_y-23,motor_y+24]:
        cut(base,rounded('motor wiring slot',3.5,10,1,Z-1,F+1,cx=s*(motor_x-24),cy=y))

# Larger central shelf. Narrow feet coincide with the battery wall, keeping
# the 124 x 90 mm interior unobstructed and the motor adjustment zones clear.
for x in [-66,66]:
    for y in [-74,74]:
        union(base,box('shelf foot',8,10,F-.2,16,x,y),box('shelf column',8,8,15.8,57.2,x,y))
shelf=rounded('170 x 170 electronics shelf',170,170,5,56.8,60)
union(shelf,rounded('larger driver glue land',50,38,3,59.8,61,cx=-42,cy=-66),
      rounded('larger HX711 glue land',42,38,3,59.8,61,cx=42,cy=-66))
for x in [-60,-40,-20,0,20,40,60]:
    for y in [-70,-50,-30,-10,10,30,50,70]:
        cut(shelf,rounded('shelf wiring slot',3.5,10,1.2,56,62,cx=x,cy=y))
union(base,shelf)

# Restore the ORIGINAL Pi ring and round standoffs from the earlier design.
# Only the 2.3 mm locating tips are omitted. No extra legs, upper platform or
# rectangular adhesive blocks are introduced.
pi_pads=[(pi_x+x,y) for x in [-39,19] for y in [-24.5,24.5]]
pi_ring=ring('ORIGINAL raised Pi support - locating tips removed',96,68,5,59.8,63,8,cx=pi_x)
for x,y in pi_pads:
    union(pi_ring,cyl('ORIGINAL round Pi support - flat top, NO locating tip',2.6,15.2,(x,y,67.4)))
union(base,pi_ring)

# Retain the known load-cell post key, on a locally thickened landing.
union(base,rounded('future load-cell post landing',34,30,3,F-.2,13,cx=-30,cy=cell_y))
socket=[(x,y+40) for x,y in [(-36.3,46.7),(-23.7,46.7),(-23.7,64.3),(-26.7,67.3),(-36.3,67.3)]]
cut(base,prism('load-cell post blind key',socket,10,13.5))
cover_pegs=[(-W/2+11,-L/2+14),(W/2-11,-L/2+14),(-W/2+11,L/2-13),(W/2-4.5,L/2-14)]
for x,y in cover_pegs:
    union(base,cyl('future cover pedestal',4.2,35.2-F,(x,y,(F-.2+35)/2)),cyl('future cover locator',2.5,7,(x,y,37.5)))
for x,y in [(-35,-119),(35,-119),(-55,53)]:
    comb=box('cable comb foot',20,8,F-.2,15,x,y)
    for dx in [-7,-3.5,0,3.5,7]:union(comb,box('comb tooth',1.7,6,14.8,20,x+dx,y))
    union(base,comb)

# Preserve rear module interface. Existing bought rear wheel remains 65 mm;
# only the clearance opening grows. Rear module/pin are references, not exports.
receiver=box('retained rear module receiver',24,66,F-.2,21,53,55+DY)
female=[(45,14),(61,14),(59,19),(59,22),(47,22),(47,19)]
cut(receiver,xz_prism('rear-open channel',female,24+DY,92+DY));union(base,receiver)
# Cut each wheel envelope ONCE, after all base solids have been fused.
for s in [-1,1]:cut(base,cyl('90 mm side wheel clearance',clear_r,clear_w,(s*wheel_x,axle_y,R),'X'))
cut(base,cyl('90 mm rear wheel clearance',clear_r,clear_w,(0,66+DY,R),'X'))
cut(base,cyl('rear pin access',1.85,W/2-30+5,((30+W/2+5)/2,84.1+DY,17),'X'))
cut(base,box('motor cutoff space',14,26,18,36,-38,-L/2+3))
for x in [-13,13]:cut(base,cyl('roomier ultrasonic opening',9.2,36,(x,-L/2+4,32),'Y'))
part(base,'BASE_ONLY_260x210',BASE,note='One 260 x 210 mm base. Original 96 x 68 Pi support and round standoffs restored at Z75; ONLY their locating tips omitted. Extra upper platform/legs/rectangular blocks are removed. Enlarged wheel/motor/battery spaces remain. Only base is exported.')

# Hardware proxies retain their real nominal sizes. Unknown dimensions are
# explicitly assumptions. They are NEVER included in the STL.
motor_refs=[];wheel_refs=[]
def wheel(name,x,y):
    tyre=ref(cyl(name+' tyre',R,26,(x,y,R),'X',RUBBER,96))
    ref(cyl(name+' hub',24,26.7,(x,y,R),'X',YELLOW),False)
    ref(cyl(name+' centre',8,29,(x,y,R),'X',YELLOW),False)
    return tyre
for s in [-1,1]:
    tyre=wheel('REFERENCE existing side wheel',s*wheel_x,axle_y);wheel_refs.append(tyre)
    m=ref(cube('REFERENCE TT motor unchanged size',(23,70,26),(s*motor_x,motor_y,R),YELLOW,bevel=1));motor_refs.append(m)
wheel('REFERENCE existing rear wheel',0,66+DY)
ref(cube('REFERENCE rear TT motor',(23,70,26),(25,46+DY,R),YELLOW,bevel=1))
ref(cube('REFERENCE battery SPACE - not selected pack',(110,76,30),(0,-70,F+15),BLUE,bevel=1))
pi=box('REFERENCE Pi 5 PCB unchanged size',85,56,75,76.6,pi_x)
for x,y in pi_pads:cut(pi,cyl('PCB mounting hole - NOT a printed joint',1.35,4,(x,y,75.8)))
finish(pi,pi.name,PCB);ref(pi)
ref(cube('REFERENCE unconfirmed Pi cooler',(52,35,24),(-14,0,88.6),METAL,bevel=.5))
for y in [-17,0,17]:ref(cube('REFERENCE Pi connector',(21,13,17),(30,y,85.1),METAL),False)
ref(cube('REFERENCE planned motor driver',(28,34,15),(-42,-66,68.5),PCB))
ref(cube('REFERENCE HX711',(21,34,10),(42,-66,66),PCB))

# Reuse only the previously exported rear interface as reference geometry.
old=ROOT/'output/current_work/Adelonix_CURRENT_Inventory_Layout.blend'
with bpy.data.libraries.load(str(old),link=False) as (src,dst):
    dst.objects=[n for n in src.objects if n.startswith(('R01_','R02_'))]
for o in dst.objects:
    scene.collection.objects.link(o);o.location.y-=20
    o.name='REFERENCE existing rear module '+o.name;ref(o)
    o.hide_render=True;o.hide_set(True)

# Main STL and mesh validation.
bpy.context.view_layer.update()
bm=bmesh.new();bm.from_mesh(base.data)
bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
bmesh.ops.dissolve_degenerate(bm,dist=1e-7,edges=list(bm.edges))
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3],quad_method='BEAUTY',ngon_method='BEAUTY')
bm.to_mesh(base.data);bm.free();check=qa(base)
file=OUT/'Adelonix_BASE_ONLY_260x210.stl'
dims=export_stl(base,file,None)
failures=[]
try:_,_,binary=stl(file,max_dimension=290)
except Exception as e:binary={'error':str(e)};failures.append(str(e))
if any(check[k] for k in ['non_manifold_edges','loose_vertices','degenerate_faces']) or check['connected_components']!=1 or check['volume_mm3']<=0:failures.append(str(check))
assert dims==[210.0,260.0,67.0],dims

collisions=[];candidates=0
def bounds(o):
    vv=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [(min(p[i] for p in vv),max(p[i] for p in vv)) for i in range(3)]
def overlap(a,b):return all(min(a[i][1],b[i][1])-max(a[i][0],b[i][0])>.01 for i in range(3))
def pair(a,b,label):
    global candidates
    bpy.context.view_layer.update()
    if not overlap(bounds(a),bounds(b)):return
    candidates+=1;t=a.copy();t.data=a.data.copy();scene.collection.objects.link(t)
    mod=t.modifiers.new('nominal intersection','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
    bpy.context.view_layer.objects.active=t;bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new();bm.from_mesh(t.data);vol=abs(bm.calc_volume(signed=True));bm.free()
    if vol>.5:collisions.append({'label':label,'a':a.name,'b':b.name,'mm3':round(vol,3)})
    bpy.data.objects.remove(t,do_unlink=True)
for o in hardware:pair(o,base,'nominal hardware / base')
for s,(m,w) in zip([-1,1],zip(motor_refs,wheel_refs)):
    for dy in [-7.5,7.5]:
        for dx in [-1.5,1.5]:
            mm=m.copy();mm.data=m.data.copy();scene.collection.objects.link(mm);mm.location+=Vector((s*dx,dy,0))
            ww=w.copy();ww.data=w.data.copy();scene.collection.objects.link(ww);ww.location+=Vector((s*dx,dy,0))
            pair(mm,base,'motor adjustment endpoint');pair(ww,base,'wheel adjustment endpoint')
            bpy.data.objects.remove(mm,do_unlink=True);bpy.data.objects.remove(ww,do_unlink=True)
# The old Pi pins are absent: no print material is allowed through the PCB
# mounting-hole region above its contact plane.
for x,y in pi_pads:
    probe=cyl('no Pi locating pin probe',1,4,(x,y,77.1));pair(probe,base,'Pi locating pin must be absent');bpy.data.objects.remove(probe,do_unlink=True)
# The previous extra platform and rectangular blocks must be absent. Permit
# only the four original round support columns in the region above the ring.
probe=rounded('extra Pi platform/block absence probe',120,90,5,64,80.1,cx=pi_x)
for x,y in pi_pads:cut(probe,cyl('allow original round support',2.8,20,(x,y,72)))
pair(probe,base,'added Pi platform/blocks must be absent');bpy.data.objects.remove(probe,do_unlink=True)
probe=box('sensor must stay suspended',59.8,12.7,70,94.7,10.1,cell_y)
pair(probe,base,'under-sensor span must be empty');bpy.data.objects.remove(probe,do_unlink=True)
report=dict(revision=P['revision'],stl=file.name,dimensions_mm=dims,mesh_check=check,binary_stl_check=binary,
            geometry_failures=failures,nominal_intersections=collisions,intersection_candidates=candidates,
            pi_locating_pins_present=False,pi_contact_z_mm=75,pi_underside_clearance_mm=12,
            pi_original_support_restored=True,pi_added_platform_present=False,pi_added_blocks_present=False,
            adjustable_motor_test_mm={'fore_aft':7.5,'lateral':1.5},wheel_size_changed=False,
            measured_fit_verified=False,actual_toolpaths_verified=False,printable_parts=1,
            existing_upper_parts_compatible=False,bed_margin_mm={'x':45,'y':20})
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('BASE_CHECK',json.dumps(report,indent=2),flush=True)
if failures or collisions:raise RuntimeError('Base-only geometry/adjustment checks need correction')

# Editable native base, reference hardware in a separate collection.
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.19,.22,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.5
floor=box('studio floor',10000,10000,-3,-1);finish(floor,floor.name,material('Backdrop',(.13,.17,.19),.8));move_coll(floor,STUDIO)
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(400,-480,380));cam=bpy.context.object;move_coll(cam,STUDIO)
cam.data.type='ORTHO';cam.data.ortho_scale=445;cam.data.clip_end=100000;aim(cam,(0,0,43));scene.camera=cam
for name,loc,energy,size in [('Key',(170,-240,430),1100000,300),('Fill',(-350,-30,240),800000,260),('Rim',(120,320,420),1400000,260)]:
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;aim(o,(0,0,40));move_coll(o,STUDIO)
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX';scene.view_settings.exposure=.3
scene['STATUS']='CURRENT BASE ONLY, 260 x 210 mm. Original raised Pi ring/round supports restored; ONLY locating tips removed. Extra Pi platform/legs/rectangular blocks removed. Other base bays/wheel spaces retained. ONE STL, 210 x 260 x 67 mm. Actual hardware fit unverified. Old covers do not match.'
REF.hide_render=True;REF.hide_viewport=True
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_BASE_ONLY.blend'))
print('BASE_ONLY_GEOMETRY_PASS',flush=True)
