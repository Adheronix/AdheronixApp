"""Independent STL validation, vendor-neutral 3MF build plates and local ZIPs.
Uses Python's standard library only. Does not generate or send printer G-code.
"""
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
import json, struct, hashlib, math, zipfile

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'output'
M=json.loads((OUT/'parts-manifest.json').read_text())
assert not M['geometry_failures'], M['geometry_failures']
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',NS)
def tag(s): return '{'+NS+'}'+s

def stl(path):
    data=path.read_bytes(); n=struct.unpack_from('<I',data,80)[0]
    assert len(data)==84+50*n, (path,'invalid binary STL length')
    verts=[]; faces=[]; lookup={}; edges=Counter(); signed=Counter(); area_min=1e99; volume=0
    for i in range(n):
        f=struct.unpack_from('<12fH',data,84+50*i); pts=[tuple(f[j:j+3]) for j in [3,6,9]]
        ids=[]
        for p in pts:
            assert all(math.isfinite(x) for x in p)
            # Identical emitted vertices have identical float32 coordinates. Rounding
            # here would wrongly merge nearby bevel vertices on tiny printed combs.
            key=p
            if key not in lookup: lookup[key]=len(verts); verts.append(p)
            ids.append(lookup[key])
        assert len(set(ids))==3, (path,'collapsed STL triangle')
        for a,b in zip(ids,ids[1:]+ids[:1]):
            e=tuple(sorted((a,b))); edges[e]+=1; signed[e]+=1 if a<b else -1
        faces.append(ids)
        a,b,c=pts
        u=[b[j]-a[j] for j in range(3)]; v=[c[j]-a[j] for j in range(3)]
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        area_min=min(area_min,sum(x*x for x in cross)**.5/2)
        volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
    bad=sum(x!=2 for x in edges.values()); reversed_edges=sum(x!=0 for x in signed.values())
    assert not bad and not reversed_edges and volume>0 and area_min>1e-9,(path,bad,reversed_edges,volume,area_min)
    adjacent=[[] for _ in verts]
    for a,b in edges:
        adjacent[a].append(b); adjacent[b].append(a)
    todo=set(range(len(verts))); components=0
    while todo:
        components+=1; stack=[todo.pop()]
        while stack:
            for other in adjacent[stack.pop()]:
                if other in todo: todo.remove(other); stack.append(other)
    assert components==1,(path,'disconnected STL shells',components)
    bounds=[(min(p[i] for p in verts),max(p[i] for p in verts)) for i in range(3)]
    assert abs(bounds[2][0])<.0001,(path,'not on bed')
    assert all(b-a<=290.0001 for a,b in bounds),(path,'bed clearance insufficient')
    return verts,faces,{'triangles':n,'watertight':True,'consistent_winding':True,'connected_components':components,'minimum_z_mm':bounds[2][0],'dimensions_mm':[round(b-a,3) for a,b in bounds],'sha256':hashlib.sha256(data).hexdigest()}

geometry={}; reports=[]
for p in M['parts']:
    vv,ff,qa=stl(OUT/p['file']); geometry[p['name']]=(vv,ff)
    reports.append({'name':p['name'],**qa})
(OUT/'stl-validation.json').write_text(json.dumps({'status':'PASS','part_files_checked':len(reports),'scope':'Independent binary STL parsing, two incident faces per edge, consistent orientation, finite coordinates, nonzero triangles, positive volume and build envelope. No physical print or slicer toolpath test.','parts':reports},indent=2))
assert json.loads((OUT/'assembly-check.json').read_text())['status']=='PASS', 'Run check_assembly.py successfully before packaging'
base_parts=[p for p in M['parts'] if '/base-first/' in p['file']]
assert len(base_parts)==1 and base_parts[0]['name']=='B01_base_one_piece'
assert (OUT/'Adelonix_Base_One_Piece_A1.stl').read_bytes()==(OUT/base_parts[0]['file']).read_bytes()

# Free-rectangle packing. Eight-mm separation gives each part room for a modest brim.
def pack(records):
    plates=[]
    for p in records:
        for copy in range(p['qty']):
            w,h,z=p['print_dimensions_mm']; placed=False
            for plate in plates:
                choices=[]
                for i,(x,y,fw,fh) in enumerate(plate['free']):
                    for turn,(a,b) in enumerate([(w,h),(h,w)]):
                        if a+8<=fw+1e-6 and b+8<=fh+1e-6: choices.append((fw*fh-a*b,i,turn,a,b))
                if not choices: continue
                _,i,turn,a,b=min(choices)
                x,y,fw,fh=plate['free'].pop(i)
                plate['items'].append({'name':p['name'],'copy':copy+1,'x':x+a/2,'y':y+b/2,'turn':turn,'w':a,'h':b})
                if fw-a-8>1: plate['free'].append((x+a+8,y,fw-a-8,b+8))
                if fh-b-8>1: plate['free'].append((x,y+b+8,fw,fh-b-8))
                placed=True; break
            if not placed:
                assert w+8<=280 and h+8<=280
                plate={'free':[],'items':[{'name':p['name'],'copy':copy+1,'x':10+w/2,'y':10+h/2,'turn':0,'w':w,'h':h}]}
                if 280-w-8>1: plate['free'].append((10+w+8,10,280-w-8,h+8))
                if 280-h-8>1: plate['free'].append((10,10+h+8,280,280-h-8))
                plates.append(plate)
    return plates

def write_3mf(plate,path):
    model=ET.Element(tag('model'),{'unit':'millimeter','{http://www.w3.org/XML/1998/namespace}lang':'en-US'})
    meta=ET.SubElement(model,tag('metadata'),{'name':'Title'}); meta.text=path.stem
    meta=ET.SubElement(model,tag('metadata'),{'name':'Description'}); meta.text='Adelonix A1. Single-piece base, supports required below raised deck. K1 Max geometry only; choose K1 Max / Hyper PLA in slicer. Hardware fit pending. No printer commands.'
    resources=ET.SubElement(model,tag('resources')); build=ET.SubElement(model,tag('build'))
    ids={}
    for item in plate['items']:
        name=item['name']
        if name not in ids:
            oid=str(len(ids)+1); ids[name]=oid
            obj=ET.SubElement(resources,tag('object'),{'id':oid,'type':'model','name':name})
            me=ET.SubElement(obj,tag('mesh')); vertices=ET.SubElement(me,tag('vertices')); triangles=ET.SubElement(me,tag('triangles'))
            vv,ff=geometry[name]
            for x,y,z in vv: ET.SubElement(vertices,tag('vertex'),{'x':f'{x:.6f}','y':f'{y:.6f}','z':f'{z:.6f}'})
            for a,b,c in ff: ET.SubElement(triangles,tag('triangle'),{'v1':str(a),'v2':str(b),'v3':str(c)})
        # 3MF's 12 numbers are row-vector rotation then translation, in millimetres.
        rot='0 1 0 -1 0 0 0 0 1' if item['turn'] else '1 0 0 0 1 0 0 0 1'
        ET.SubElement(build,tag('item'),{'objectid':ids[name],'transform':f'{rot} {item["x"]:.6f} {item["y"]:.6f} 0'})
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
    # Re-open our actual result and inspect placed triangle bounds and separation.
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        doc=ET.fromstring(z.read('3D/3dmodel.model')); assert doc.attrib['unit']=='millimeter'
        objs={o.attrib['id']:o for o in doc.find(tag('resources'))}
        boxes=[]
        for it in doc.find(tag('build')):
            tr=list(map(float,it.attrib['transform'].split())); assert len(tr)==12
            vv=[tuple(float(v.attrib[c]) for c in 'xyz') for v in objs[it.attrib['objectid']].find(tag('mesh')).find(tag('vertices'))]
            world=[tuple(sum(p[j]*tr[j*3+i] for j in range(3))+tr[9+i] for i in range(3)) for p in vv]
            bb=[(min(p[i] for p in world),max(p[i] for p in world)) for i in range(3)]
            margin=5 if path.name.startswith('01_BASE_FIRST') else 10
            assert bb[0][0]>=margin-.01 and bb[1][0]>=margin-.01 and bb[0][1]<=300-margin+.01 and bb[1][1]<=300-margin+.01 and abs(bb[2][0])<.0001
            for old in boxes:
                assert not all(min(old[i][1],bb[i][1])-max(old[i][0],bb[i][0])>-.01 for i in [0,1]),'Overlapping build objects'
            boxes.append(bb)
        assert len(boxes)==len(plate['items'])

plate_dir=OUT/'3mf'; plate_dir.mkdir(exist_ok=True)
for old in plate_dir.glob('*.3mf'): old.unlink()
plate_report=[]
for group,prefix in [('fit-tests','00_FIT_TEST'),('base-first','01_BASE_FIRST'),('enclosure','02_ENCLOSURE')]:
    records=[p for p in M['parts'] if f'stl/{group}/' in p['file'] and 'alternative_blank' not in p['name']]
    if group=='fit-tests':
        # Include one real hinge pin as a coupon spare even in the base-only kit.
        pin=next(p for p in M['parts'] if p['name']=='E14_hinge_pin').copy()
        pin['qty']=1; records.append(pin)
    # Large/high-priority structures first, then put small retainers into free space.
    if group=='base-first':
        records.sort(key=lambda p:(0 if p['name'].startswith(('B01','B02')) else 1,-p['print_dimensions_mm'][0]*p['print_dimensions_mm'][1]))
    else: records.sort(key=lambda p:-p['print_dimensions_mm'][0]*p['print_dimensions_mm'][1])
    if group=='base-first':
        assert len(records)==1 and records[0]['name']=='B01_base_one_piece'
        w,h,_=records[0]['print_dimensions_mm']
        plates=[{'items':[{'name':records[0]['name'],'copy':1,'x':150,'y':150,'turn':0,'w':w,'h':h}]}]
    else: plates=pack(records)
    for n,plate in enumerate(plates,1):
        path=plate_dir/f'{prefix}_plate_{n:02d}.3mf'; write_3mf(plate,path)
        plate_report.append({'file':'3mf/'+path.name,'items':plate['items'],'geometry_validated':True})
(OUT/'build-plates.json').write_text(json.dumps({'printer':'Creality K1 Max','build_volume_mm':[300,300,300],'base_minimum_margin_mm':5,'other_plate_margin_mm':10,'part_spacing_mm':8,'slicer_settings_embedded':False,'toolpaths_generated':False,'plates':plate_report},indent=2))

# Human-readable quantities accompany the machine manifest, without relying on colours.
lines=['# Printable parts — A1 SINGLE-PIECE BASE','', 'B01 is ONE connected chassis, printed once. No separate deck, risers, Pi carrier, cable combs or glue keys are required for the base.', '', 'All quantities below are already placed in the 3MF kits. Individual STL files contain ONE copy.', '', 'All parts can be printed in your white Hyper PLA; preview colours identify parts only.','']
for group,title in [('fit-tests','Fit tests first'),('base-first','Rolling base'),('enclosure','Upper enclosure')]:
    lines+=['## '+title,'']
    if group=='fit-tests': lines+=['The fit-test 3MF also includes one E14 hinge pin as a spare, in addition to the two installed lid pins.','']
    for p in M['parts']:
        if f'stl/{group}/' not in p['file']: continue
        dims=' × '.join(str(round(x,1)) for x in p['print_dimensions_mm'])
        lines += [f'- **{p["qty"]} × {p["name"]}** — {dims} mm. {p["note"]}']
    lines+=['']
(OUT/'PARTS_AND_QUANTITIES.md').write_text('\n'.join(lines))

def zipkit(name,base_only=False):
    with zipfile.ZipFile(OUT/name,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted((OUT/'stl').rglob('*.stl')):
            if base_only and 'enclosure' in f.relative_to(OUT/'stl').parts and f.name!='E14_hinge_pin.stl': continue
            z.write(f,f.relative_to(OUT))
        for f in sorted(plate_dir.glob('*.3mf')):
            if base_only and f.name.startswith('02_'): continue
            z.write(f,f.relative_to(OUT))
        for f in [OUT/'parts-manifest.json',OUT/'PARTS_AND_QUANTITIES.md',OUT/'stl-validation.json',OUT/'assembly-check.json',OUT/'build-plates.json']:
            if f.exists(): z.write(f,f.name)
        for f in (ROOT/'docs').glob('*.md'): z.write(f,'docs/'+f.name)
        if not base_only:
            for f in (ROOT/'source').glob('*'):
                if f.is_file(): z.write(f,'source/'+f.name)
            z.write(OUT/'Adelonix_MediBox_A1.blend','Adelonix_MediBox_A1.blend')
        z.write(OUT/'Adelonix_Base_One_Piece_A1.blend','Adelonix_Base_One_Piece_A1.blend')
        z.write(OUT/'Adelonix_Base_One_Piece_A1.stl','Adelonix_Base_One_Piece_A1.stl')
        for f in (OUT/'previews').glob('*.png'):
            if base_only and not f.name.startswith(('02_','05_')): continue
            z.write(f,'previews/'+f.name)
    with zipfile.ZipFile(OUT/name) as z: assert z.testzip() is None
zipkit('Adelonix_BASE_ONE_PIECE_A1.zip',True)
zipkit('Adelonix_COMPLETE_ENCLOSURE_A1.zip')
print(json.dumps({'stl_files':len(reports),'validated_3mf_plates':len(plate_report),'plates_by_stage':Counter(p['file'].split('_plate_')[0] for p in plate_report),'archives':[p.name for p in OUT.glob('*.zip')]},indent=2))
