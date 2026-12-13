"""Export the rear TT carrier and width-correct pin against the saved base.
Run: blender --background --python-exit-code 1 --python this_file.py
The bought wheel/motor and existing base are references, never exported.
"""
import bpy, bmesh, sys, json, hashlib, shutil, zipfile
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'source'))
BP = json.loads((ROOT / 'source/base_only.json').read_text())
BASE = ROOT / 'output/BASE_ONLY'
OUT = ROOT / 'output/REAR_FOR_260x210'
OUT.mkdir(parents=True, exist_ok=True)
base_paths = [BASE / 'Adelonix_BASE_ONLY_260x210.stl', BASE / 'Adelonix_BASE_ONLY.blend']
hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in base_paths}
bpy.ops.wm.open_mainfile(filepath=str(base_paths[1]))
from blender_geometry import cube, cyl, mesh, union, cut, finish, material, move_coll, qa, export_stl
from stl_check import stl

scene = bpy.context.scene
scene.name = 'ASSEMBLED - rear module on existing 260 x 210 base'
base = next(o for o in scene.objects if o.name.startswith('BASE_ONLY_260x210'))
assert [round(float(v), 3) for v in base.dimensions] == [210, 260, 67]
for o in scene.objects:
    o['printable'] = False
    if o.type == 'MESH' and o != base and not o.name.startswith('studio floor'):
        o.hide_render = True
        o.hide_set(True)
parts_coll = bpy.data.collections.new('PRINT - ONLY rear carrier and retaining pin')
scene.collection.children.link(parts_coll)
mint = material('Rear carrier identifier - white PLA permitted', (.13, .58, .38))
amber = material('Retaining pin identifier - white PLA permitted', (.9, .55, .1))
yellow = material('Bought TT motor - reference only', (.88, .61, .035))
rubber = material('Bought tyre - reference only', (.025, .03, .034), .7)
dy = BP['rear_shift_y']
w = BP['body_width']
assert dy == 40 and w == 210

def box(name, width, length, z0, z1, x=0, y=0):
    return cube(name, (width, length, z1-z0), (x, y, (z0+z1)/2))

def xz_prism(name, profile, y0, y1):
    n = len(profile)
    verts = [(x, y, z) for y in [y0, y1] for x, z in profile]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    return mesh(name, verts, faces)

# A narrow drop-in tongue clears the channel's top opening. The existing rear
# rim blocks the old flared tongue's horizontal approach, so a bored rear lug
# now captures the cross-pin and provides both lift and withdrawal retention.
rear = xz_prism('01_REAR_WHEEL_MOUNT',
                [(47.4,14.3),(58.6,14.3),(58.6,18.7),(47.4,18.7)],30+dy,82+dy)
union(rear, box('tongue neck',6,22,18.5,24.3,53,55+dy),
      box('upper arm',19,22,21.3,24.3,46.5,55+dy),
      box('outer leg',3,76,13.2,24.3,38.5,46+dy),
      box('mounting bed',23,76,13.2,17,28.5,46+dy),
      box('motor support pad',19,70,16.8,19.5,26.5,46+dy))
for yy in [9,83]:
    union(rear,box('end locator',19,3,16.8,24,26.5,yy+dy))
union(rear,box('cross-pin retaining lug',10,6.8,14.3,24.3,53,83.4+dy))
hole = cyl('D-shaped cross-pin clearance',1.85,12,(53,84.1+dy,17),'X')
cut(hole,box('preserve flat bore floor',20,20,0,15.5,53,84.1+dy))
cut(rear,hole)

# The pin passes through the new lug, using the base's existing access path.
start, end = 41.5, w/2+1.5
pin = cyl('02_REAR_PIN',1.6,end-start,((start+end)/2,84.1+dy,17),'X')
cut(pin,box('continuous flat print underside',w,20,0,15.8,70,84.1+dy))
union(pin,box('accessible flat head',3,7,15.8,18.6,w/2+2.8,84.1+dy))
parts = []
for o, name, mat, expected in [
    (rear,'01_REAR_WHEEL_MOUNT',mint,[41.6,79.3,11.1]),
    (pin,'02_REAR_PIN',amber,[67.8,7.0,2.8]),
]:
    finish(o,name,mat)
    move_coll(o,parts_coll)
    o['printable'] = True
    o['cad_revision'] = 'REAR_260x210'
    o['measured_hardware_fit'] = False
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.dissolve_degenerate(bm,dist=1e-7,edges=list(bm.edges))
    bm.to_mesh(o.data); bm.free()
    check = qa(o)
    assert check['connected_components'] == 1 and check['volume_mm3'] > 0, check
    assert not any(check[k] for k in ['non_manifold_edges','loose_vertices','degenerate_faces']), check
    path = OUT / (name+'.stl')
    dims = export_stl(o,path,None)
    assert dims == expected, dims
    _,_,binary = stl(path)
    parts.append(dict(file=path.name,dimensions_mm=dims,mesh=check,binary_stl=binary))

motor = cube('REFERENCE bought rear motor - assumed 23 x 70 x 26', (23,70,26),(25,46+dy,32.5),yellow)
tyre = cyl('REFERENCE bought rear tyre - assumed 65 x 26',32.5,26,(0,66+dy,32.5),'X',rubber,96)
for o in [motor,tyre]:
    o['printable'] = False
    o['actual_dimensions_confirmed'] = False

def intersection_volume(a,b):
    bpy.context.view_layer.update()
    temp = a.copy(); temp.data = a.data.copy(); scene.collection.objects.link(temp)
    mod = temp.modifiers.new('fit check','BOOLEAN')
    mod.operation = 'INTERSECT'; mod.solver = 'EXACT'; mod.object = b
    bpy.context.view_layer.objects.active = temp
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new(); bm.from_mesh(temp.data)
    volume = abs(bm.calc_volume(signed=True)); bm.free()
    bpy.data.objects.remove(temp,do_unlink=True)
    return round(volume,6)

checks = []
for a,b in [(rear,base),(pin,base),(rear,pin),(motor,rear),(motor,base),(motor,pin),
            (tyre,rear),(tyre,base),(tyre,pin)]:
    volume = intersection_volume(a,b)
    checks.append(dict(a=a.name,b=b.name,volume_mm3=volume))
    assert volume < .01, checks[-1]

# Lower from above with the pin absent. At +25 mm the mount clears the rim
# and remains below the electronics shelf, allowing the approach from behind.
for distance in [1,5,10,15,20,25]:
    rear.location.z += distance
    volume = intersection_volume(rear,base)
    checks.append(dict(vertical_insertion_mm=distance,volume_mm3=volume))
    assert volume < .01, checks[-1]
    rear.location.z -= distance
rear.location.z += 25
for distance in [5,15,30,60,100]:
    rear.location.y += distance
    volume = intersection_volume(rear,base)
    checks.append(dict(raised_rear_approach_mm=distance,volume_mm3=volume))
    assert volume < .01, checks[-1]
    rear.location.y -= distance
rear.location.z -= 25
rear.location.y += 2
blocked_volume = intersection_volume(rear,pin)
rear.location.y -= 2
assert blocked_volume > .1, blocked_volume
rear.location.z += 2
blocked_lift = intersection_volume(rear,pin)
rear.location.z -= 2
assert blocked_lift > .1, blocked_lift
for distance in [5,20,40,68]:
    pin.location.x += distance
    volume = intersection_volume(pin,base)
    checks.append(dict(pin_withdrawal_mm=distance,volume_mm3=volume))
    assert volume < .01, checks[-1]
    pin.location.x -= distance

# Restore reference visibility for the assembly preview without exporting it.
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
cam = scene.camera
cam.location = (310,380,300); aim(cam,(30,88,25)); cam.data.ortho_scale = 235
scene.render.resolution_x = 1400; scene.render.resolution_y = 1000
scene.cycles.samples = 24
scene['STATUS'] = 'Only carrier and width-correct pin are prints. Actual TT dimensions, printed fit, load and turning unverified.'
report = dict(base_sha256=hashes,base_modified=False,parts=parts,nominal_checks=checks,
              blocked_withdrawal_intersection_mm3=blocked_volume,
              blocked_lift_intersection_mm3=blocked_lift,
              measured_hardware_fit=False,physical_load_and_steering_tested=False,
              actual_toolpaths_verified=False,pin_shaft_diameter_mm=3.2,
              base_access_bore_mm=3.7,lug_access_bore_mm=3.7,
              tongue_width_mm=11.2,channel_top_opening_mm=12,
              pin_head_projection_past_body_mm=4.3,
              motor_envelope_mm=[23,70,26],tyre_envelope_mm=[65,26])
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_Rear_for_260x210.blend'))
scene.render.filepath = str(OUT/'ASSEMBLED.png')
bpy.ops.render.render(write_still=True)

# A close print view contains the two plastic parts only, in exported orientations.
for o in [base,motor,tyre]: o.hide_render=True
for o, x, y in [(rear,-20,0),(pin,0,58)]:
    verts = [o.matrix_world@v.co for v in o.data.vertices]
    lo = [min(p[i] for p in verts) for i in range(3)]
    hi = [max(p[i] for p in verts) for i in range(3)]
    o.location += Vector((x-(lo[0]+hi[0])/2,y-(lo[1]+hi[1])/2,-lo[2]))
cam.location = (140,-200,230); aim(cam,(-5,15,3)); cam.data.ortho_scale=155
scene.render.filepath = str(OUT/'PRINT_THESE_TWO.png')
bpy.ops.render.render(write_still=True)
shutil.copyfile(ROOT/'docs/REAR_FOR_260x210.md',OUT/'START_HERE.md')
for p in base_paths:
    assert hashlib.sha256(p.read_bytes()).hexdigest() == hashes[p.name], 'Base changed during build'
archive = ROOT/'output/Adelonix_Third_Wheel_Mount_and_Pin_260x210.zip'
files = [p['file'] for p in parts]+['Adelonix_Rear_for_260x210.blend','START_HERE.md','checks.json','ASSEMBLED.png','PRINT_THESE_TWO.png']
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for file in files: z.write(OUT/file,Path('REAR_FOR_260x210')/file)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist()) == len(files)
print('REAR_KIT_PASS',json.dumps(report),str(archive),flush=True)
