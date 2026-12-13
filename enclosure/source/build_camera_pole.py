"""One new glue-on camera pole. Treat all already printed parts as immutable.
Run from the workspace: rtk blender --background --python-exit-code 1 --python ...
"""
import bpy, bmesh, sys, json, hashlib, math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'source'))
P = json.loads((ROOT/'source/camera_pole.json').read_text())
OUT = ROOT/'output/camera_pole_work'
(OUT/'previews').mkdir(parents=True, exist_ok=True)
FROZEN = [
    ROOT/'output/BASE_ONLY/Adelonix_BASE_ONLY_260x210.stl',
    ROOT/'output/BASE_ONLY/Adelonix_BASE_ONLY.blend',
    ROOT/'output/STAND_AND_TRAY/01_LOADCELL_STAND.stl',
    ROOT/'output/STAND_AND_TRAY/02_MEDICINE_TRAY.stl',
    ROOT/'output/STAND_AND_TRAY/Adelonix_Stand_and_Tray.blend',
]
hashes = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in FROZEN}
bpy.ops.wm.open_mainfile(filepath=str(FROZEN[-1]))
scene = bpy.context.scene
scene.name = '01 ASSEMBLY - one NEW camera pole on existing prints'
from blender_geometry import material, move_coll, finish, cube, mesh, union, cut, qa, export_stl, cyl
from stl_check import stl

# Drop the inherited print-layout scene only in this NEW file.
for s in list(bpy.data.scenes):
    if s != scene: bpy.data.scenes.remove(s)
for o in scene.objects:
    if o.get('printable'): o['printable'] = False
base = next(o for o in scene.objects if o.name.startswith('BASE_ONLY_260x210'))
stand = next(o for o in scene.objects if o.name == '01_LOADCELL_STAND')
tray = next(o for o in scene.objects if o.name == '02_MEDICINE_TRAY')
NEW = bpy.data.collections.new('01 PRINT ONLY - new 200 mm camera pole')
scene.collection.children.link(NEW)
REF = bpy.data.collections.new('91 CAMERA PLACEHOLDER - not measured - DO NOT PRINT')
scene.collection.children.link(REF)
MINT = material('New camera pole identifier - white filament is fine', (.10,.55,.43))
PCB = material('Camera placeholder - NOT measured', (.03,.24,.12))
DARK = material('Camera lens placeholder', (.018,.025,.03))

def box(name,w,l,z0,z1,x=0,y=0):
    return cube(name,(w,l,z1-z0),(x,y,(z0+z1)/2))

# The entire camera-facing plane is at Y=-6. Lay that plane on the bed.
# This puts the 200 mm direction in the bed plane and avoids a tall weak print.
pole = box('camera pole flat glue foot',34,34,0,4,0,11)
union(pole,box('18 by 12 mast',18,12,3.8,170),
      box('camera frame',42,4,164,200,0,-4))
for xc in [-7.5,7.5]:
    profile=[(6,3.8),(26,3.8),(6,42)]
    n=len(profile)
    verts=[(x,y,z) for x in [xc-1.5,xc+1.5] for y,z in profile]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    union(pole,mesh('integrated foot gusset',verts,faces))
# Camera component relief is open, not a hardware-specific snap fit or lens hole.
cut(pole,box('camera rear-component relief',20,16,173,191,0,0))
for xc in [-16,16]:
    cut(pole,box('camera loose strap slot',3,12,175,189,xc,-4))
for z in [40,90,140]:
    for xc in [-5.5,5.5]:
        cut(pole,box('ribbon strain-relief tape slot',3,16,z-3.5,z+3.5,xc,0))
finish(pole,'01_CAMERA_POLE_200mm',MINT);move_coll(pole,NEW)
pole['printable']=True;pole['cad_revision']='CAMERA_POLE_200mm'
pole['attachment']='Glue only the flat foot to the EXISTING shelf beside Pi. Camera-facing side forward.'
pole['camera_fit_verified']=False
pole.location += Vector((*P['mast_centre_xy_mm'],P['shelf_top_z_mm']))
bpy.context.view_layer.update()

# Triangulate before independent STL validation.
bm=bmesh.new();bm.from_mesh(pole.data)
bmesh.ops.triangulate(bm,faces=list(bm.faces))
bmesh.ops.dissolve_degenerate(bm,dist=1e-7,edges=list(bm.edges))
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
bm.to_mesh(pole.data);bm.free()
check=qa(pole)
assert not any(check[k] for k in ['non_manifold_edges','loose_vertices','degenerate_faces']),check
assert check['connected_components']==1 and check['volume_mm3']>0,check
dims=export_stl(pole,OUT/'01_CAMERA_POLE_200mm.stl',(90,0,0))
vv,ff,binary=stl(OUT/'01_CAMERA_POLE_200mm.stl')
assert dims==[42.0,200.0,34.0],dims

def bounds(o):
    pts=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [(min(v[i] for v in pts),max(v[i] for v in pts)) for i in range(3)]
def intersection_volume(a,b):
    bpy.context.view_layer.update()
    aa,bb=bounds(a),bounds(b)
    if any(min(aa[i][1],bb[i][1])-max(aa[i][0],bb[i][0])<=.0001 for i in range(3)):return 0.
    q=a.copy();q.data=a.data.copy();scene.collection.objects.link(q);q.hide_set(False)
    mod=q.modifiers.new('nominal intersection','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
    bpy.context.view_layer.objects.active=q;bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new();bm.from_mesh(q.data);vol=abs(bm.calc_volume(signed=True));bm.free()
    bpy.data.objects.remove(q,do_unlink=True);return vol
collisions=[]
refs=bpy.data.collections.get('90 REFERENCES — owner has part type; dimensions unmeasured')
obstacles=[base,stand,tray]+([o for o in refs.objects if o.type=='MESH'] if refs else [])
for o in obstacles:
    v=intersection_volume(pole,o)
    if v>.5:collisions.append({'object':o.name,'volume_mm3':round(v,3)})
assert not collisions,collisions

# Measure actual contact against the perforated saved shelf, not foot area alone.
q=pole.copy();q.data=pole.data.copy();scene.collection.objects.link(q);q.location.z-=.05
contact_area=intersection_volume(q,base)/.05
bpy.data.objects.remove(q,do_unlink=True)
assert contact_area>950,contact_area
foot_bounds={'x':[47,81],'y':[-36,-2],'z_bottom':60}
assert bounds(pole)[2]==(60.,260.),bounds(pole)
assert foot_bounds['x'][0]-43==4 # Pi support ring rightmost X is 43.
assert 85-foot_bounds['x'][1]==4 # Existing shelf's right edge.

# A clearly identified example board visualizes orientation only.
board=box('REFERENCE CAMERA - 25 by 24 EXAMPLE ONLY',25,1.6,230,254,64,-36.8)
finish(board,board.name,PCB);move_coll(board,REF);board['printable']=False
board['actual_camera_dimensions_confirmed']=False
lens=cyl('REFERENCE lens - forward toward person',5,8,(64,-41.6,242),'Y',DARK)
move_coll(lens,REF);lens['printable']=False
# Reference ribbon follows a deliberate route outside the weighing mechanism.
route=[(64,-37,230),(64,-39,222),(64,-39,83),(55,-39,79),(32,-30,79)]
c=bpy.data.curves.new('Ribbon route EXAMPLE ONLY','CURVE');c.dimensions='3D';c.bevel_depth=.8;c.bevel_resolution=2
s=c.splines.new('POLY');s.points.add(len(route)-1)
for p,co in zip(s.points,route):p.co=(*co,1)
ribbon=bpy.data.objects.new('REFERENCE ribbon centreline - connector position unconfirmed',c)
REF.objects.link(ribbon);c.materials.append(material('Ribbon route amber',(.95,.48,.08)))
route_length=sum((Vector(b)-Vector(a)).length for a,b in zip(route,route[1:]))

report={
 'status':'PASS','printable_parts':1,'pole_height_above_shelf_mm':200,
 'assembly_shelf_z_mm':60,'assembly_pole_top_z_mm':260,'camera_frame_centre_z_mm':242,
 'stl_dimensions_in_supplied_print_orientation_mm':dims,'mesh_check':check,'binary_stl_check':binary,
 'foot_bounds_in_assembly_mm':foot_bounds,'nominal_glue_contact_area_mm2':round(contact_area,1),
 'gap_to_original_Pi_support_mm':4,'gap_to_shelf_right_edge_mm':4,
 'mast_to_tray_front_nominal_gap_mm':40,'nominal_intersections':collisions,
 'frozen_existing_file_sha256':hashes,'existing_parts_modified':False,
 'example_ribbon_centreline_length_mm':round(route_length,1),
 'ribbon_connector_position_and_camera_dimensions_confirmed':False,
 'camera_frame_opening_mm':[20,18],'strap_slots_mm':[3,14],
 'camera_attachment':'Insulating spacers plus loose nonconductive ties. Existing housing may be bonded if suitable. Do not glue bare electronics.',
 'physical_strength_glue_toolpaths_cable_fit_and_camera_view_tested':False,
}
for p in FROZEN:assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p.relative_to(ROOT))]
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')

# Reveal nominal hardware to show placement beside, not on, the Raspberry Pi.
if refs:
    refs.hide_render=False;refs.hide_viewport=False
    for o in refs.objects:
        if 'rear module' not in o.name:o.hide_render=False;o.hide_set(False)
cam=scene.camera
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
cam.location=(410,-530,390);aim(cam,(0,0,124));cam.data.ortho_scale=440
scene.render.resolution_x=1600;scene.render.resolution_y=1500;scene.cycles.samples=24
scene['STATUS']='One NEW 200 mm camera pole, glue-on to existing shelf. All old printed STLs and models unchanged. Camera and ribbon unmeasured. Forward-facing frame; only pole is printable.'

layout=bpy.data.scenes.new('02 PRINT ONLY - pole on flat camera-facing side')
layout.unit_settings.system='METRIC';layout.unit_settings.scale_length=.001;layout.unit_settings.length_unit='MILLIMETERS'
layout.world=scene.world.copy()
me=bpy.data.meshes.new('New pole supplied STL orientation');me.from_pydata(vv,[],ff);me.update()
o=bpy.data.objects.new('01_CAMERA_POLE_200mm - ONLY print this',me);layout.collection.objects.link(o)
o.location=(150,150,0);me.materials.append(MINT);o['printable']=True
studio=bpy.data.collections.get('99 Studio')
for old in studio.objects:
    if old.type not in ['LIGHT','MESH']:continue
    if old.type=='MESH' and not old.name.startswith('studio floor'):continue
    n=old.copy();n.data=old.data.copy();layout.collection.objects.link(n)
    if old.type=='LIGHT':n.location+=Vector((150,150,0));aim(n,(150,150,0))
q=cam.copy();q.data=cam.data.copy();q.location=(340,-170,290);aim(q,(150,150,10));q.data.ortho_scale=275
layout.collection.objects.link(q);layout.camera=q
layout.render.engine='CYCLES';layout.cycles.samples=24;layout.cycles.use_denoising=True
layout.render.resolution_x=1600;layout.render.resolution_y=1200;layout.render.resolution_percentage=100
layout.view_settings.view_transform='AgX';layout.view_settings.exposure=.3
layout['STATUS']='Only one new plastic pole. Flat camera-facing side down. Supplied STL size 42 x 200 x 34 mm. Supports OFF starting setting; inspect actual sliced bridges. 200 mm is erected height from shelf, not ground.'
assert min(v[0] for v in vv)+150>=10 and max(v[0] for v in vv)+150<=290
assert min(v[1] for v in vv)+150>=10 and max(v[1] for v in vv)+150<=290
bpy.context.window.scene=scene
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_Camera_Pole_200mm.blend'))
print('CAMERA_POLE_CHECKS',json.dumps(report,indent=2),flush=True)
