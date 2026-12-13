"""Package checked A2 layout geometry. Does not approve unmeasured hardware fit."""
import json, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from stl_check import stl

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'output/inventory-A2'
report=json.loads((OUT/'validation-and-parts.json').read_text())
assert not report['geometry_failures'],report['geometry_failures']
assert not report['assumed_envelope_collisions'],report['assumed_envelope_collisions']
base_parts=[p for p in report['parts'] if p['group']=='base']
assert len(base_parts)==1
assert (OUT/base_parts[0]['file']).read_bytes()==(OUT/'Adelonix_A2_Main_Base_One_Piece.stl').read_bytes()
data={}; checks=[]
for p in report['parts']:
    vv,ff,check=stl(OUT/p['file']); data[p['name']]=(vv,ff)
    checks.append(dict(name=p['name'],**check))

NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',NS)
def tag(s): return '{'+NS+'}'+s
def write_plate(filename,items):
    root=ET.Element(tag('model'),{'unit':'millimeter'})
    meta=ET.SubElement(root,tag('metadata'),{'name':'Title'});meta.text=filename
    meta=ET.SubElement(root,tag('metadata'),{'name':'Description'});meta.text='A2 UNMEASURED layout prototype. Choose K1 Max / white Hyper PLA in slicer. Supports required below shelf and raised cell support. Hardware fit not approved. No printer commands.'
    resources=ET.SubElement(root,tag('resources'));build=ET.SubElement(root,tag('build'))
    for i,(name,x,y) in enumerate(items,1):
        vv,ff=data[name];obj=ET.SubElement(resources,tag('object'),{'id':str(i),'name':name,'type':'model'})
        me=ET.SubElement(obj,tag('mesh')); vertices=ET.SubElement(me,tag('vertices'));triangles=ET.SubElement(me,tag('triangles'))
        for a,b,c in vv: ET.SubElement(vertices,tag('vertex'),{'x':f'{a:.7f}','y':f'{b:.7f}','z':f'{c:.7f}'})
        for a,b,c in ff: ET.SubElement(triangles,tag('triangle'),{'v1':str(a),'v2':str(b),'v3':str(c)})
        ET.SubElement(build,tag('item'),{'objectid':str(i),'transform':f'1 0 0 0 1 0 0 0 1 {x} {y} 0'})
        assert min(a for a,_,_ in vv)+x>=10 and max(a for a,_,_ in vv)+x<=290
        assert min(b for _,b,_ in vv)+y>=10 and max(b for _,b,_ in vv)+y<=290
    path=OUT/filename
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',ET.tostring(root,encoding='utf-8',xml_declaration=True))
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        doc=ET.fromstring(z.read('3D/3dmodel.model'))
        assert len(doc.find(tag('build')))==len(items)
    return dict(file=filename,objects=len(items),slicer_profile_embedded=False)
plates=[write_plate('Adelonix_A2_Single_Base_LAYOUT_ONLY.3mf',[('B01_A2_single_piece_base',150,150)]),
        write_plate('Adelonix_A2_Rear_Slide_Coupons.3mf',[('T01_rear_slide_socket_coupon',125,150),('T02_rear_slide_tongue_coupon',170,150)])]
summary=dict(status='GEOMETRY_CHECKED_LAYOUT_ONLY',measured_hardware_fit_verified=False,stl_files=len(checks),base_connected_bodies=checks[0]['connected_components'],
             actual_toolpaths_generated=False,physical_print_tested=False,parts=checks,plates=plates,
             source_inventory='Owner 2026-11-19; no breadboard; third TT turns by hand; motor driver/battery planned, not confirmed available')
(OUT/'delivery-checks.json').write_text(json.dumps(summary,indent=2))
lines=['# A2 printable layout parts — NOT measured-fit release','',
       'Main chassis is ONE connected STL. Rear cartridge is intentionally separate so it can be replaced with a proper caster mount.',
       'All parts use one white spool. Preview colours identify parts. Bought motors/wheels/cell/camera/electronics are never exported as printable hardware.','']
for p in report['parts']:
    flag=' OPTIONAL/ALTERNATIVE' if p['alternative'] else ''
    dims=' × '.join(str(x) for x in p['dimensions_mm'])
    lines.append(f'- **1 × {p["name"]}{flag}** ({dims} mm): {p["note"]}')
(OUT/'PARTS_A2.md').write_text('\n'.join(lines)+'\n')

path=OUT/'Adelonix_A2_Inventory_Layout_UNMEASURED.zip'
with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted((OUT/'stl').rglob('*.stl')):
        # Exclude stale outputs retired by this builder revision.
        if str(f.relative_to(OUT)) in {p['file'] for p in report['parts']}: z.write(f,f.relative_to(OUT))
    for filename in ['Adelonix_A2_Main_Base_One_Piece.stl','Adelonix_A2_Inventory_Layout.blend','Adelonix_A2_Main_Base_One_Piece.blend','validation-and-parts.json','delivery-checks.json','PARTS_A2.md']:
        z.write(OUT/filename,filename)
    for p in plates: z.write(OUT/p['file'],p['file'])
    for f in (OUT/'previews').glob('*.png'): z.write(f,'previews/'+f.name)
    for filename in ['ACTUAL_HARDWARE_INVENTORY_2026-11-19.md','INVENTORY_A2_DESIGN.md']:
        z.write(ROOT/'docs'/filename,'docs/'+filename)
    for filename in ['build_inventory_A2.py','package_inventory_A2.py','inventory-A2.json','blender_geometry.py','stl_check.py']:
        z.write(ROOT/'source'/filename,'source/'+filename)
with zipfile.ZipFile(path) as z: assert z.testzip() is None
print(json.dumps({k:summary[k] for k in ['status','stl_files','base_connected_bodies','measured_hardware_fit_verified','plates']},indent=2))
print('ARCHIVE',path)
