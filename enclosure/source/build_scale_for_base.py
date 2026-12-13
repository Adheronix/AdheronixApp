"""Build only two scale prints against the actual saved 260 x 210 mm base.
The base and bought load cell are references, never printable exports here.
"""
import bpy,bmesh,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'source'))
P=json.loads((ROOT/'source/scale_for_base.json').read_text())
BP=json.loads((ROOT/'source'/P['base_config']).read_text())
WORK=ROOT/'output/scale_for_base_work';(WORK/'previews').mkdir(parents=True,exist_ok=True)
BASE_STL=ROOT/'output/BASE_ONLY/Adelonix_BASE_ONLY_260x210.stl'
BASE_NATIVE=ROOT/'output/BASE_ONLY/Adelonix_BASE_ONLY.blend'
BASE_SHA=hashlib.sha256(BASE_STL.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(BASE_NATIVE))
# Geometry helper captures the active scene on import: import after opening.
from blender_geometry import material,move_coll,finish,cube,cyl,mesh,union,cut,rounded,ring,qa,export_stl
from stl_check import stl

BASE_NATIVE_SHA=hashlib.sha256(BASE_NATIVE.read_bytes()).hexdigest()
scene=bpy.context.scene;scene.name='01 ASSEMBLED on existing 260 x 210 base'
base=next(o for o in scene.objects if o.name.startswith('BASE_ONLY_260x210'))
assert [round(float(t),3) for t in base.dimensions]==[210.0,260.0,67.0]
assert BP['cell_y']==P['cell_centre_y']==98.0
for o in scene.objects:
    if o.get('printable'):o['printable']=False
for c in base.users_collection:c.name='00 REFERENCE - existing printed base - DO NOT EXPORT'
def coll(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
PRINT=coll('01 PRINT - ONLY stand and floating tray')
CELL=coll('90 REFERENCE - real metal sensor - NOT A PRINT')
WHITE=material('Scale stand - white Hyper PLA',(.80,.84,.84))
BLUE=material('Tray identifier - same white spool allowed',(.13,.38,.55))
METAL=material('REAL load cell - assumed envelope',(.4,.48,.53),.28,.7)
def box(name,w,l,z0,z1,x=0,y=0):return cube(name,(w,l,z1-z0),(x,y,(z0+z1)/2))
def part(o,name,mat):
    finish(o,name,mat);move_coll(o,PRINT);o['printable']=True;o['cad_revision']='SCALE_260x210'
    o['actual_cell_fit_verified']=False;return o

cy=P['cell_centre_y'];sy=cy-58;ty=P['tray_centre_y']
# Same key as the existing base socket, with 0.3 mm nominal side/bottom gaps.
stand=box('stand foot',28,22,13,17,-30,cy)
land=[(y+sy,z) for y,z in [(49,93.8),(67,93.8),(67,94),(66,94.8),(50,94.8),(49,94)]]
n=len(land);verts=[(x,y,z) for x in [-38,-22] for y,z in land]
faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
union(stand,box('hollow stand outside',20,22,16.8,94,-30,cy),mesh('integral fixed-end land',verts,faces))
cut(stand,box('open-back material relief',14.8,22,19.4,91.6,-30,cy+2.4))
key_xy=[(x,y+sy) for x,y in [(-36,47),(-24,47),(-24,64),(-27,67),(-36,67)]]
n=len(key_xy)
verts=[(x,y,13-(y-47-sy)*2.7/20) for x,y in key_xy]+[(x,y,13.2) for x,y in key_xy]
faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
union(stand,mesh('integral asymmetrical sloping base key',verts,faces))
part(stand,'01_LOADCELL_STAND',WHITE)
stand['attachment']='Seat key in existing rear-left base socket; glue foot after dry fit. Fixed end only.'

# Tray is carried by the FREE end only. Its main floor stops short of the
# silver beam; just a 16 mm wide tail reaches the free-end adhesive land.
tray=rounded('floating medicine tray floor',170,60,7,107.5,110.5,cy=ty)
union(tray,ring('tray retaining rim',170,60,7,110.3,116.5,2,cy=ty),
      box('integral direct free-end tail',16,32,107.5,110.5,30,cy-8))
part(tray,'02_MEDICINE_TRAY',BLUE)
tray['attachment']='Bond tail underside only to cell free end. No separate spacer, support bar or tray-to-case contact.'

cell=box('REFERENCE REAL load cell - assumed 80 x 12.7 x 12.7',80,12.7,94.8,107.5,0,cy)
# Waist holes identify the hardware visually; their geometry is illustrative.
for x in [-5,5]:cut(cell,cyl('illustrative sensor waist',3.5,16,(x,cy,101.15),'Y'))
finish(cell,cell.name,METAL);move_coll(cell,CELL);cell['printable']=False
cell['actual_dimensions_confirmed']=False

# Independent mesh/STL checks, exactly two exported parts.
manifest=[];failures=[]
for o,rotation in [(stand,(90,0,0)),(tray,None)]:
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
    bmesh.ops.dissolve_degenerate(bm,dist=1e-7,edges=list(bm.edges))
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3],quad_method='BEAUTY',ngon_method='BEAUTY')
    bm.to_mesh(o.data);bm.free();check=qa(o)
    if any(check[k] for k in ['non_manifold_edges','loose_vertices','degenerate_faces']) or check['connected_components']!=1:failures.append(o.name)
    path=WORK/(o.name+'.stl');dims=export_stl(o,path,rotation)
    try:_,_,binary=stl(path)
    except Exception as e:binary={'error':str(e)};failures.append(str(e))
    manifest.append(dict(name=o.name,file=path.name,dimensions_mm=dims,mesh_check=check,binary_stl_check=binary))
assert len(manifest)==2
assert manifest[0]['dimensions_mm']==[28.0,84.5,22.0]
assert manifest[1]['dimensions_mm']==[170.0,90.0,9.0]

def bounds(o):
    vv=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [(min(v[i] for v in vv),max(v[i] for v in vv)) for i in range(3)]
def overlap(a,b):return all(min(a[i][1],b[i][1])-max(a[i][0],b[i][0])>.001 for i in range(3))
def intersection_volume(a,b):
    bpy.context.view_layer.update()
    if not overlap(bounds(a),bounds(b)):return 0.0
    q=a.copy();q.data=a.data.copy();scene.collection.objects.link(q);q.hide_viewport=False;q.hide_set(False)
    mod=q.modifiers.new('contact/interference test','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
    bpy.context.view_layer.objects.active=q;bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new();bm.from_mesh(q.data);vol=abs(bm.calc_volume(signed=True));bm.free()
    bpy.data.objects.remove(q,do_unlink=True);return vol
collisions=[]
def pair(a,b,label):
    vol=intersection_volume(a,b)
    if vol>.5:collisions.append(dict(a=a.name,b=b.name,label=label,volume_mm3=round(vol,4)))
for a,b in [(stand,base),(tray,base),(stand,tray),(stand,cell),(tray,cell)]:pair(a,b,'assembled nominal clearance')
for dz in [1,3,10]:
    q=stand.copy();q.data=stand.data.copy();scene.collection.objects.link(q);q.location.z+=dz
    pair(q,base,'vertical key insertion path');bpy.data.objects.remove(q,do_unlink=True)
old_refs=bpy.data.collections.get('90 REFERENCES — owner has part type; dimensions unmeasured')
if old_refs:
    for o in list(old_refs.objects):
        if o.type=='MESH':
            pair(stand,o,'stand / existing nominal hardware');pair(tray,o,'tray / existing nominal hardware')
probe=box('no bar under sensing span',59.8,12.7,70,94.7,10.1,cy)
for o in [base,stand,tray]:pair(probe,o,'unsupported sensor span must stay empty')
bpy.data.objects.remove(probe,do_unlink=True)
probe=box('no tray bond over fixed end or sensing span',60,12.7,107.45,107.6,-10,cy)
pair(probe,tray,'tray must contact free end only');bpy.data.objects.remove(probe,do_unlink=True)

def contact_area(a,b,dz):
    q=a.copy();q.data=a.data.copy();scene.collection.objects.link(q);q.location.z+=dz
    area=intersection_volume(q,b)/abs(dz)
    bpy.data.objects.remove(q,do_unlink=True);return round(area,2)
contacts=dict(stand_foot_on_base_mm2=contact_area(stand,base,-.05),
              fixed_end_land_mm2=contact_area(cell,stand,-.05),
              free_end_tail_mm2=contact_area(cell,tray,.05))
assert contacts['stand_foot_on_base_mm2']>150,contacts
assert 150<contacts['fixed_end_land_mm2']<250,contacts
assert 150<contacts['free_end_tail_mm2']<250,contacts
assert sum(bool(o.get('printable')) for o in scene.objects)==2
assert hashlib.sha256(BASE_STL.read_bytes()).hexdigest()==BASE_SHA
assert hashlib.sha256(BASE_NATIVE.read_bytes()).hexdigest()==BASE_NATIVE_SHA
report=dict(revision=P['revision'],base_stl=str(BASE_STL.relative_to(ROOT)),base_sha256=BASE_SHA,
            base_native_sha256=BASE_NATIVE_SHA,base_modified=False,base_dimensions_mm=[210,260,67],
            parts=manifest,geometry_failures=failures,nominal_intersections=collisions,contacts=contacts,
            separate_spacer_blocks=0,under_cell_bar=False,printable_parts=2,
            cell_dimensions_assumed_mm=[80,12.7,12.7],measured_cell_fit_verified=False,
            actual_print_strength_weighing_and_toolpaths_tested=False,
            nominal_key_side_clearance_mm=.3,nominal_key_bottom_clearance_mm=.3,
            tray_side_margin_to_base_mm=20,nominal_cooler_to_tray_vertical_gap_mm=6.9)
(WORK/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('SCALE_CHECKS',json.dumps(report,indent=2),flush=True)
if failures or collisions:raise RuntimeError('Scale parts need geometry/assembly correction')

# Reuse existing studio. Save one editable model with assembly and print scenes.
studio=bpy.data.collections.get('99 Studio');floor=next(o for o in studio.objects if o.name.startswith('studio floor'))
cam=scene.camera
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
cam.location=(-360,440,470);aim(cam,(0,35,65));cam.data.ortho_scale=400
scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.cycles.samples=24
scene['STATUS']='Two scale prints for the existing 260 x 210 base: keyed hollow stand + floating tray. Real silver cell is REFERENCE ONLY. Fixed end supported; sensing span/free end suspended. Cell dimensions assumed. No base re-export or alteration.'

layout=bpy.data.scenes.new('02 PRINT ONLY stand and tray - supplied orientations')
layout.unit_settings.system='METRIC';layout.unit_settings.scale_length=.001;layout.unit_settings.length_unit='MILLIMETERS'
layout.world=scene.world.copy();bpy.context.window.scene=layout
positions={'01_LOADCELL_STAND':(55,150),'02_MEDICINE_TRAY':(175,150)}
for p in manifest:
    vv,ff,_=stl(WORK/p['file']);xy=positions[p['name']]
    assert min(v[0] for v in vv)+xy[0]>10 and max(v[0] for v in vv)+xy[0]<290
    assert min(v[1] for v in vv)+xy[1]>10 and max(v[1] for v in vv)+xy[1]<290
    me=bpy.data.meshes.new(p['name']+' print mesh');me.from_pydata(vv,[],ff);me.update()
    o=bpy.data.objects.new(p['name'],me);layout.collection.objects.link(o);o.location=(*xy,0);o['printable']=True
    me.materials.append(WHITE if p['name'].startswith('01_') else BLUE)
stage=floor.copy();stage.data=floor.data.copy();layout.collection.objects.link(stage)
for old in studio.objects:
    if old.type!='LIGHT':continue
    q=old.copy();q.data=old.data.copy();q.location+=Vector((150,150,0));aim(q,(150,150,15));layout.collection.objects.link(q)
qcam=cam.copy();qcam.data=cam.data.copy();qcam.location=(380,-240,270);aim(qcam,(150,150,10))
qcam.data.ortho_scale=320;layout.collection.objects.link(qcam);layout.camera=qcam
layout.render.engine='CYCLES';layout.cycles.samples=24;layout.cycles.use_denoising=True
layout.render.resolution_x=1600;layout.render.resolution_y=1200;layout.render.resolution_percentage=100
layout.view_settings.view_transform='AgX';layout.view_settings.exposure=.3
layout['STATUS']='ONLY two plastic prints; silver cell/base excluded. Stand on closed face, tray flat underside down. 21 mm gap between part footprints, allowing separate 5 mm brims. Use by-layer printing. Check actual slicer preview.'
assert sum(bool(o.get('printable')) for o in layout.objects)==2
bpy.context.window.scene=scene
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'Adelonix_Stand_and_Tray.blend'))
print('SCALE_FOR_BASE_GEOMETRY_PASS',flush=True)
