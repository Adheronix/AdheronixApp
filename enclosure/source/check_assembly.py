"""Read saved Blender assembly and check assumed bought hardware against prints.
Run after build.py, using Blender. Not a substitute for physical measurements.
"""
import bpy, bmesh, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Adelonix_MediBox_A1.blend'))
printed=[]
for cname in ['01 PRINT — rolling base first','02 PRINT — enclosure and lid']:
    for o in bpy.data.collections[cname].objects:
        if o.type=='MESH' and not o.hide_render: printed.append(o)
checks=['bought drive wheel','assumed motor','assumed battery','caster flange','purchased caster wheel','HX711 envelope','motor driver envelope','Raspberry Pi 5 PCB','Pi connectors keepout','assumed Pi cooler','assumed 80 mm load cell']
hardware=[o for o in bpy.data.collections['90 REFERENCE ONLY — assumed hardware, DO NOT PRINT'].objects if any(s in o.name for s in checks)]
def bounds(o):
    vv=[o.matrix_world@Vector(v) for v in o.bound_box]
    return [(min(v[i] for v in vv),max(v[i] for v in vv)) for i in range(3)]
def overlaps(a,b): return all(min(a[i][1],b[i][1])-max(a[i][0],b[i][0])>0.01 for i in range(3))
collisions=[]; tested=0
def check_pair(a,b,kind):
    global tested
    if not overlaps(bounds(a),bounds(b)): return
    tested+=1
    temp=a.copy(); temp.data=a.data.copy(); bpy.context.scene.collection.objects.link(temp)
    m=temp.modifiers.new('Interference','BOOLEAN'); m.operation='INTERSECT'; m.solver='EXACT'; m.object=b
    bpy.context.view_layer.objects.active=temp
    bpy.ops.object.modifier_apply(modifier=m.name)
    bm=bmesh.new(); bm.from_mesh(temp.data); volume=abs(bm.calc_volume(signed=True)); bm.free()
    if volume>0.5: collisions.append({'kind':kind,'object_a':a.name,'object_b':b.name,'intersection_mm3':round(volume,3)})
    bpy.data.objects.remove(temp,do_unlink=True)
for hw in hardware:
    for part in printed: check_pair(hw,part,'hardware / print')
for i,a in enumerate(printed):
    for b in printed[i+1:]: check_pair(a,b,'print / print')
report={'status':'PASS' if not collisions else 'FAIL','scope':'Assumed hardware and all assembled print/print pairs, positive intersection threshold 0.5 mm3. Exact bought hardware, cables, glue layers, strength, vibration, thermal performance and weighing are NOT verified.','hardware_envelopes_checked':len(hardware),'print_instances_checked':len(printed),'candidate_boolean_checks':tested,'collisions':collisions}
(OUT/'assembly-check.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
if collisions: raise RuntimeError('Hardware keepout intersections found')
