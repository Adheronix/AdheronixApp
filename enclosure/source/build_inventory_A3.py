"""Suspended-cell A3 layout. Run with installed Blender, not host Python.
Main base remains one body. Cell pedestal and floating holder print separately.
Unknown physical dimensions remain placeholders: this is not a measured-fit release.
"""
import bpy, bmesh, math, json, sys, zipfile, shutil
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_geometry import material, move_coll, finish, cube, cyl, mesh, union, cut, rounded, ring, qa, export_stl
from stl_check import stl

ROOT=Path(__file__).resolve().parents[1]
P=json.loads((ROOT/'source/inventory-A3.json').read_text())
A=P['layout_placeholders_NOT_measured']
OUT=ROOT/'output/inventory-A3'
for d in ['stl/base','stl/rear-module','stl/enclosure','stl/scale','stl/fit-tests','previews']:
    (OUT/d).mkdir(parents=True,exist_ok=True)
previous=OUT/'validation-and-parts.json'
if previous.exists():
    for p in json.loads(previous.read_text()).get('parts',[]):
        path=(OUT/p['file']).resolve()
        if path.is_relative_to((OUT/'stl').resolve()) and path.exists(): path.unlink()
# Retire two builder-owned experimental rails; the current camera uses its insert.
for name in ['E04_camera_edge_rail_1.stl','E04_camera_edge_rail_2.stl']:
    path=OUT/'stl/enclosure'/name
    if path.exists(): path.unlink()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name!='Collection': bpy.data.collections.remove(c)
scene=bpy.context.scene; scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=.001
scene.unit_settings.length_unit='MILLIMETERS'
def coll(name):
    c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
BASE=coll('01 PRINT — single-piece base')
REAR=coll('02 PRINT — replaceable rear support')
BODY=coll('03 PRINT — removable enclosure')
SCALE=coll('04 PRINT — raised weighing carrier')
TEST=coll('05 OPTIONAL fit coupons')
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
parts=[]; hardware=[]; references=[]
groups={BASE:'base',REAR:'rear-module',BODY:'enclosure',SCALE:'scale',TEST:'fit-tests'}
def part(o,name,group,mat=WHITE,note='',rotation=None,alternative=False):
    finish(o,name,mat); move_coll(o,group)
    o['printable']=True; o['measured_fit']=False; o['note']=note; o['cad_revision']='A3'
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

W=P['body_width']; L=P['body_length']; Z=P['base_bottom']; F=P['floor_top']
R=A['wheel_diameter']/2; axle_y=A['drive_axle_y']; wheel_x=A['drive_wheel_centres_x']
# Main chassis: no split floor, no separate risers or electronics deck.
base=rounded('base master',W,L,12,Z,F)
union(base,ring('low rim',W,L,12,F-.2,P['rim_top'],2.8))
union(base,ring('separate motor-battery well',80,56,4,F-.2,32,3,cy=-48))
for x in [-26,26]:
    for y in [-63,-33]: cut(base,rounded('battery retention slot',4,12,1.5,Z-1,F+1,cx=x,cy=y))
for s in [-1,1]:
    x=s*A['drive_motor_centres_x']
    union(base,box('TT seating land',24,72,F-.2,19.5,x,-25),
          ring('open TT cradle',30,78,3,F-.2,23,3,cx=x,cy=-25))
    # Clear tyre envelope where it projects into the side rim.
    cut(base,cyl('side-wheel keepout',R+3,30,(s*wheel_x,axle_y,R),'X'))
    for yy in [-48,-1]: cut(base,rounded('TT retention slot',3.5,10,1,Z-1,F+1,cx=s*40,cy=yy))
# Rear tyre passes through an open notch, not through an assumed caster flange.
cut(base,cyl('rear tyre opening',R+3,34,(0,66,R),'X'))

# Permanent electronics shelf with accessible sides; supports are required in slicing.
for x,y in [(-50,-74),(50,-74),(-50,35),(61,18)]:
    union(base,box('shelf foot',10,10,F-.2,16,x,y),box('shelf pillar',8,8,15.8,47.2,x,y))
for x in [-50,50]:
    union(base,box('front shelf tie',8,8,46.8,50,x,-72))
union(base,box('right rear shelf tie',14,8,46.8,50,59,20))
shelf=rounded('slotted electronics shelf',108,115,5,46.8,50,cy=-14.5)
for x in [-42,-21,0,21,42]:
    for y in [-57,-36,-12,12,32]: cut(shelf,rounded('wire/retention slot',3.5,10,1.2,46,51,cx=x,cy=y))
union(base,shelf)
pi_x,pi_y=-5,0
pi_holes=[(pi_x+x,y) for x in [-39,19] for y in [-24.5,24.5]]
pi_ring=ring('Pi mounting perimeter',96,68,5,49.8,53,8,cx=pi_x)
for x,y in pi_holes:
    union(pi_ring,cyl('Pi mounting-hole support',2.6,15.2,(x,y,57.4)),cyl('Pi plain locating pin',1.15,4,(x,y,66.8)))
union(base,pi_ring)

# A3 has NO pedestal or horizontal arm fused into the base. The fixed-end
# pedestal is a separate print below; the sensing span/free end stay unsupported.
cover_pegs=[(-59,-76),(59,-76),(-59,77),(65.5,76)]
for x,y in cover_pegs:
    union(base,cyl('cover locating pedestal',4.2,22,(x,y,24)),cyl('cover peg',2.5,7,(x,y,37.5)))
for x,y in [(-31,-77),(31,-77),(-56,16)]:
    comb=box('cable comb foot',20,8,F-.2,15,x,y)
    for xx in [-7,-3.5,0,3.5,7]: union(comb,box('comb tooth',1.7,6,14.8,20,x+xx,y))
    union(base,comb)

# Rear removable dovetail: a fixed wheel module now, a caster adapter later.
receiver=box('rear dovetail receiver',24,66,12.8,21,53,55)
female=[(45,14),(61,14),(59,19),(59,22),(47,22),(47,19)]
cut(receiver,xz_prism('rear-open female channel',female,24,92))
cut(receiver,cyl('cross-key bore',1.85,30,(53,84.1,17),'X'))
union(base,receiver)
cut(base,cyl('rear tyre clearance through shelf',R+3,34,(0,66,R),'X'))
cut(base,cyl('rear cross-key path through outer wall',1.85,40,(55,84.1,17),'X'))

# Front emergency cutoff is reserved, not a selected or wired switch.
cutoff_cut=box('cutoff opening',14,26,18,36,-38,-87)
cut(base,cutoff_cut)
for x in [-13,13]: cut(base,cyl('ultrasonic pass-through',8.3,36,(x,-86,32),'Y'))
part(base,'B01_A3_single_piece_base',BASE,note='One connected main base. 140 x 180 mm floor. Integrated side motor cradles, separate motor-battery well, Pi/electronics shelf and rear receiver. Cell pedestal is a SEPARATE print; NO horizontal under-cell bar. Support EVERYWHERE under shelf, not build-plate-only. Hardware dimensions remain unmeasured.')

def cartridge_core():
    male=[(45.4,14.3),(60.6,14.3),(58.6,18.7),(47.4,18.7)]
    o=xz_prism('rear cartridge male tongue',male,30,82)
    union(o,box('tongue neck',6,22,18.5,24.3,53,55),box('cartridge upper arm',19,22,21.3,24.3,46.5,55))
    return o
rear=cartridge_core()
union(rear,box('TT module outer leg',3,76,13.2,24.3,38.5,46),box('TT module mounting bed',23,76,13.2,17,28.5,46))
union(rear,box('TT motor support pad',19,70,16.8,19.5,26.5,46))
for yy in [9,83]: union(rear,box('TT module end locator',19,3,16.8,24,26.5,yy))
part(rear,'R01_rear_TT_cartridge',REAR,MINT,note='Removable TEMPORARY fixed-axis rear support. Owner says faulty third TT wheel spins freely by hand; loaded drag and turning remain untested. Bond motor only at its housing lands after measuring. Insert module from rear along -Y.')
key=cyl('rear retaining key',1.6,30,(56.5,84.1,17),'X')
union(key,cyl('key head',3.3,2,(72.5,84.1,17),'X'))
part(key,'R02_rear_retaining_pin',REAR,MINT,rotation=(0,90,0),note='Insert from right through rear receiver behind the tongue. Dry-fit retention; use a removable keeper at the head after testing. Never glue the moving wheel. Remove pin to withdraw cartridge.')
caster=cartridge_core()
union(caster,box('future caster bridge',26,36,21.3,24.3,29,66),rounded('future caster blank flange',36,44,4,20,24,cy=66))
part(caster,'R03_future_caster_blank_adapter',REAR,MINT,alternative=True,note='FUTURE ALTERNATIVE, not installed with R01. Blank adhesive mounting land assumes 20 mm caster height only for layout; regenerate after measuring the replacement caster. Original caster is lost, not available.')

# One lift-off hood. All major prints fit the K1 Max without splitting.
z0,z1=P['rim_top'],P['roof_z']; wall=2.6
k=46/(z1-z0)
def outline(z,inner=False):
    f=(z-z0)/(z1-z0); w=140-12*f; front=-90+46*f; back=90-6*f
    from blender_geometry import rounded_points
    return [(x,y,z) for x,y in rounded_points(w-(2*wall if inner else 0),back-front-(2*wall if inner else 0),10-(wall if inner else 0),cy=(front+back)/2)]
loops=[outline(z0),outline(z1),outline(z1,True),outline(z0,True)]
n=len(loops[0]); faces=[]
for j in range(4):
    for i in range(n): faces.append((j*n+i,j*n+(i+1)%n,((j+1)%4)*n+(i+1)%n,((j+1)%4)*n+i))
hood=mesh('removable hood',sum(loops,[]),faces)
roof=rounded('top access ring',128,128,10,z1-2.8,z1,cy=20)
cut(roof,rounded('top carrier opening',118,68,8,z1-4,z1+1,cy=6))
union(hood,roof)
# Side arches are cut once, after locator ties, avoiding coincident Boolean seams.
cut(hood,cyl('rear-wheel arch',R+3,38,(0,66,R),'X'))
for x,y in cover_pegs:
    union(hood,box('cover socket tie',9,12,35,43,math.copysign(65,x),y),cyl('cover socket body',4.2,10,(x,y,40)))
    cut(hood,cyl('cover locating bore',2.8,9,(x,y,38)))
for s in [-1,1]: cut(hood,cyl('side-wheel clearance after socket ties',R+3,30,(s*wheel_x,axle_y,R),'X'))
alpha=math.atan2(1,k); normal=Vector((0,-math.sin(alpha),math.cos(alpha)))
def front_at(z): return -90+k*(z-z0)
def facebox(name,w,h,t,z,offset=0,x=0):
    o=cube(name,(w,h,t),(0,0,0)); o.rotation_euler.x=alpha
    o.location=Vector((x,front_at(z),z))+normal*offset
    bpy.context.view_layer.objects.active=o; bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
    return o
lcd_z=z1-20.5
cut(hood,facebox('replaceable LCD panel aperture',100,36,35,lcd_z))
cut(hood,facebox('camera/ribbon aperture',28,22,30,58))
for x in [-13,13]: cut(hood,cyl('ultrasonic opening',8.3,36,(x,-86,32),'Y'))
for x in [-52,52]: cut(hood,cyl('LED opening',2.7,30,(x,front_at(57),57),'Y'))
cut(hood,cyl('right-side button opening',6.3,25,(68,-55,55),'X'))
for yy,zz in [(10,83),(6,83),(14,83),(10,79),(10,87)]: cut(hood,cyl('buzzer grille',1.1,20,(-65,yy,zz),'X'))
for yy in [-10,0,10,20]:
    for zz in [78,86]: cut(hood,box('cooling vent',22,4,zz-1.2,zz+1.2,67,yy))
cut(hood,box('cutoff continued opening',14,26,18,36,-38,-87))
cut(hood,box('rear cable access',22,25,42,54,-36,86))
part(hood,'E01_A3_lift_off_hood',BODY,note='Single removable hood matching compact base. Print bottom edge down with accessible supports at roof/windows/arches. Display, camera and control interfaces are placeholders until their actual dimensions are measured. Do not glue hood to base.')

lcd=facebox('LCD face flange',112,42,3,lcd_z,1.5)
union(lcd,facebox('LCD locating lip',99.2,35.2,2.4,lcd_z,-.9))
part(lcd,'E02_LCD_uncut_replaceable_insert',BODY,DARK,rotation=(180-math.degrees(alpha),0,0),note='UNCUT blank by design: standard LCD model is unknown. Measure PCB, active window and connectors before cutting/regenerating aperture. Do not assume ILI9341 or touchscreen.')
camera=facebox('camera insert',34,24,2.4,58,1.2)
union(camera,facebox('camera insert lip',27.2,21.2,2.4,58,-.9))
cut(camera,facebox('camera lens starter aperture',16,16,12,58))
part(camera,'E03_camera_replaceable_insert',BODY,DARK,rotation=(180-math.degrees(alpha),0,0),note='Movable/replaceable adhesive camera mounting plate with ribbon opening. Camera model/PCB/lens position remain unknown. Adjust insert and edge pads to actual camera; do not clamp or sharply fold the ribbon.')
cutoff=box('cutoff blank flange',20,2,15,39,-38,-91)
union(cutoff,box('cutoff blank lip',13.4,2.4,18.3,35.7,-38,-88.9))
part(cutoff,'E05_cutoff_replaceable_blank',BODY,DARK,rotation=(90,0,0),note='Front-left accessible motor-cutoff reservation, not a selected switch. Regenerate hole/retainer for the actual rated cutoff. Keep motor power disabled until real cutoff is fitted and tested.')

lid=rounded('lift-off medication lid',126,76,10,z1,z1+3,cy=6)
union(lid,ring('lid locating skirt',117.2,67.2,7.5,z1-3,z1+.2,1.6,cy=6),rounded('lid finger pull',28,10,4,z1,z1+3,cy=-34))
part(lid,'E06_lift_off_top_lid',BODY,DARK,note='Lift-off top lid. Print with skirt down and removable supports under face, or face down with local support beneath finger tab. Lid/skirt do not bear on the floating tray. A flat two-part lid can be regenerated if support removal is unsuitable.')

# Floating carrier is connected to the cell free end only, via a rear tail.
tray=rounded('floating holder floor',110,60,7,115,118,cy=6)
union(tray,ring('holder retaining rim',110,60,7,117.8,124,2.5,cy=6),box('floating rear connection tail',16,32,115,118,30,50))
part(tray,'S01_floating_medication_holder',SCALE,BLUE,note='Commercial removable cup/organiser holder only; do not put medication directly against raw print. Rear tail attaches ONLY to S03 at cell free end. No contact with lid, hood, fixed pedestal, wiring or stop during weighing.')
fixed=box('fixed-end adhesive saddle',16,18,94,94.8,-30,58)
# Cell bottom is 94.8 for the installed saddle; all free-end heights follow it.
part(fixed,'S02_fixed_end_bond_pad',SCALE,WHITE,note='Experimental screw-free pad on rigid pedestal; bond only the actual cell fixed end. The reference photo uses screws, but this project forbids them. Adhesive stiffness/creep and repaired-cell behaviour require bench validation.')
free=box('free-end adhesive saddle',16,18,107.5,115,30,58)
part(free,'S03_free_end_bond_pad',SCALE,WHITE,note='For assumed 12.7 mm cell thickness and cell bottom 94.8. Bond only the free end, then connect the tray rear tail. Rebuild after actual dimensions are supplied.')
# The only lower contact is at the fixed end. No white crossbar or stop/shims
# beneath the sensing section/free end are printed or included in this revision.
pedestal=box('separate pedestal foot',28,26,F,17,-30,58)
union(pedestal,box('separate rigid upright',20,22,16.8,94,-30,58))
part(pedestal,'S04_separate_fixed_end_pedestal',SCALE,WHITE,note='Print separately, flat foot down. 28 x 26 x 81 mm. Glue foot onto the A3 floor at X=-30, Y=58, then S02 on its top. Supports ONLY the fixed end; there is NO horizontal bar under the silver sensing span/free end. Do not add a second pedestal to an old A2 base that already has one.')

# Interface coupon avoids a full-base print before the rear slide is checked.
coupon=box('rear interface coupon',24,24,0,8,0,-3)
profile=[(-8,1),(8,1),(6,6),(6,9),(-6,9),(-6,6)]
cut(coupon,xz_prism('coupon channel',profile,-16,14))
part(coupon,'T01_rear_slide_socket_coupon',TEST,WHITE,note='Print with T02 to assess nominal 0.4 mm per-side rear-interface clearance. Adjust source for the actual printer before a full print.')
male=[(-7.6,1.3),(7.6,1.3),(5.6,5.7),(-5.6,5.7)]
couponkey=xz_prism('coupon tongue',male,-10,10)
part(couponkey,'T02_rear_slide_tongue_coupon',TEST,MINT)

# Bought-hardware proxies use the inventory's part TYPES, not guessed procurement.
def wheel(name,x,y,z):
    tyre=ref(cyl(name+' tyre',R,26,(x,y,z),'X',RUBBER,96))
    hub=cyl(name+' yellow hub',24,26.7,(x,y,z),'X',YELLOW)
    for j in range(3):
        a=j*2*math.pi/3
        cut(hub,cyl('hub spoke opening',7,30,(x,y+14*math.sin(a),z+14*math.cos(a)),'X'))
    ref(hub,False); ref(cyl(name+' hub centre',8,29,(x,y,z),'X',YELLOW),False)
    return tyre
for s in [-1,1]:
    wheel('REFERENCE powered side wheel',s*wheel_x,axle_y,R)
    ref(cube('REFERENCE working TT motor',A['tt_body_xyz'],(s*55,-25,R),YELLOW,bevel=1))
    ref(cyl('REFERENCE TT shaft',3,22,(s*70,axle_y,R),'X',METAL),False)
wheel('REFERENCE temporary rear wheel',0,66,R)
ref(cube('REFERENCE faulty rear TT motor — freely turning by hand',A['tt_body_xyz'],(25,46,R),YELLOW,bevel=1))
ref(cyl('REFERENCE rear shaft',3,18,(6.5,66,R),'X',METAL),False)
ref(cube('REFERENCE planned motor battery — NOT SELECTED',A['motor_battery_xyz'],(0,-48,27),BLUE,bevel=1))
pi=box('REFERENCE Raspberry Pi 5 16 GB PCB',85,56,65,66.6,pi_x,0)
for x,y in pi_holes: cut(pi,cyl('mounting hole',1.35,4,(x,y,65.8)))
finish(pi,pi.name,PCB); ref(pi)
ref(cube('REFERENCE unconfirmed Pi cooler',A['pi_cooler_xyz'],(-14,0,78.6),METAL,bevel=.5))
for y in [-17,0,17]: ref(cube('REFERENCE Pi connectors',(21,13,17),(30,y,75.1),METAL),False)
ref(cube('REFERENCE planned motor driver — NOT PURCHASED',A['motor_driver_xyz'],(-28,-53,57.5),PCB))
ref(cube('REFERENCE available HX711 — size unmeasured',A['hx711_xyz'],(29,-53,55),PCB))
cell_ref=box('REFERENCE repaired load cell — rating unconfirmed',80,12.7,94.8,107.5,0,58)
finish(cell_ref,cell_ref.name,METAL); ref(cell_ref)
lcd_ref=facebox('REFERENCE unknown standard LCD envelope',96,40,14,lcd_z,-10)
finish(lcd_ref,lcd_ref.name,PCB); ref(lcd_ref)
camera_ref=facebox('REFERENCE available camera PCB — model unknown',25,24,2,58,-4)
finish(camera_ref,camera_ref.name,PCB); ref(camera_ref)
for x in [-13,13]: ref(cyl('REFERENCE assumed ultrasonic transducer',7.8,14,(x,-88,32),'Y',METAL))
ref(box('REFERENCE assumed ultrasonic PCB',45,3,22,42,0,-79))
ref(cyl('REFERENCE available button — dimensions unknown',5.5,8,(61,-55,55),'X',DARK))
ref(cyl('REFERENCE available buzzer — dimensions unknown',6,6,(-60,10,83),'X',DARK))
for x in [-52,52]: ref(cyl('REFERENCE available LED — diameter assumed',2.5,6,(x,front_at(57)-1,57),'Y',MINT),False)

# Validate every individual printable part, and the actual emitted binary STL.
bpy.context.view_layer.update()
manifest=[]; failures=[]
for p in parts:
    o=p['object']; report=qa(o)
    # Exact Boolean ngons can tessellate into zero-area collinear triangles.
    # Clean their triangulation before exporting, then recheck the actual mesh.
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
    bmesh.ops.dissolve_degenerate(bm,dist=1e-7,edges=list(bm.edges))
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3],quad_method='BEAUTY',ngon_method='BEAUTY')
    bm.to_mesh(o.data); bm.free(); report=qa(o)
    file=OUT/'stl'/p['group']/(p['name']+'.stl')
    dims=export_stl(o,file,p['rotation'])
    try: _,_,binary=stl(file)
    except Exception as e: binary={'error':str(e)}; failures.append(p['name']+' STL')
    if any(report[k] for k in ['non_manifold_edges','loose_vertices','degenerate_faces']) or report['connected_components']!=1 or report['volume_mm3']<=0:
        failures.append(p['name']+' mesh')
    row={k:v for k,v in p.items() if k not in ['object','rotation']}
    row.update(file=str(file.relative_to(OUT)),dimensions_mm=dims,mesh_check=report,binary_stl_check=binary)
    manifest.append(row); print('PART',p['name'],dims,report,flush=True)
    if p['group']=='base': shutil.copyfile(file,OUT/'Adelonix_A3_Main_Base_One_Piece.stl')

# Test positive intersections in the selected TT configuration; future caster is hidden.
def bounds(o):
    v=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [(min(p[i] for p in v),max(p[i] for p in v)) for i in range(3)]
def overlap(a,b): return all(min(a[i][1],b[i][1])-max(a[i][0],b[i][0])>.01 for i in range(3))
collisions=[]; candidates=0
def pair(a,b,kind):
    global candidates
    if not overlap(bounds(a),bounds(b)): return
    candidates+=1; temp=a.copy(); temp.data=a.data.copy(); scene.collection.objects.link(temp)
    m=temp.modifiers.new('interference','BOOLEAN'); m.operation='INTERSECT'; m.solver='EXACT'; m.object=b
    bpy.context.view_layer.objects.active=temp; bpy.ops.object.modifier_apply(modifier=m.name)
    bm=bmesh.new(); bm.from_mesh(temp.data); v=abs(bm.calc_volume(signed=True)); bm.free()
    if v>.5: collisions.append(dict(kind=kind,a=a.name,b=b.name,volume_mm3=round(v,3)))
    bpy.data.objects.remove(temp,do_unlink=True)
installed=[p['object'] for p in parts if not p['alternative'] and p['group']!='fit-tests']
for a in hardware:
    for b in installed: pair(a,b,'hardware / print')
for i,a in enumerate(installed):
    for b in installed[i+1:]: pair(a,b,'print / print')
# Regression check: actual printed parts must leave the region beneath the
# sensing section and free end empty, not merely separated by a small stop gap.
clear_zone=box('unsupported sensor-span clearance probe',59.8,12.7,70,94.7,10.1,58)
for o in installed: pair(clear_zone,o,'unsupported sensor span / print')
bpy.data.objects.remove(clear_zone,do_unlink=True)
report=dict(revision=P['revision'],measured_fit_verified=False,owner_confirmed_inventory='../../docs/ACTUAL_HARDWARE_INVENTORY_2026-11-19.md',parts=manifest,
            geometry_failures=failures,assumed_envelope_collisions=collisions,candidate_intersection_checks=candidates,
            under_cell_bar_present=False,separate_scale_print_parts=[p['name'] for p in parts if p['group']=='scale'],
            rear_free_rotation='owner-reported hand rotation only; loaded drag, steering and retention untested',
            caveats=['No under-cell crossbar, overload stop or stop shims are present, per owner request.','Only the fixed-end pedestal supports the silver sensor from below.','No breadboard is included.','Driver and motor battery are planned, not available.','Lost caster is not included in the installed assembly.','All unresolved physical dimensions remain placeholders.','No strength, movement, thermal, weighing, power or actual slicer/toolpath approval.'])
(OUT/'validation-and-parts.json').write_text(json.dumps(report,indent=2))
print('COLLISIONS',json.dumps(collisions,indent=2),flush=True)

# Studio views and editable native files. Reference hardware NEVER enters STL exports.
TEST.hide_render=True; TEST.hide_viewport=True
scene.world.use_nodes=True; scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.19,.22,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.5
floor=box('studio floor',10000,10000,-3,-1); finish(floor,floor.name,material('Backdrop',(.13,.17,.19),.8)); move_coll(floor,STUDIO)
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(330,-400,280)); cam=bpy.context.object; move_coll(cam,STUDIO)
cam.data.type='ORTHO'; cam.data.ortho_scale=330; cam.data.clip_end=100000; aim(cam,(0,0,45)); scene.camera=cam
for name,loc,energy,size in [('Key',(170,-240,430),1100000,300),('Fill',(-350,-30,240),800000,260),('Rim',(120,320,420),1400000,260)]:
    bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.name=name; o.data.energy=energy; o.data.shape='DISK'; o.data.size=size; aim(o,(0,0,40)); move_coll(o,STUDIO)
scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.cycles.use_denoising=True
scene.render.resolution_x=1280; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'; scene.view_settings.exposure=.3
scene['STATUS']='A3 suspended-cell layout: under-cell white bar REMOVED. Pedestal, end pads and holder print separately. Main base remains one body. NOT measured-fit release. No breadboard. Read INVENTORY_A3_DESIGN.md.'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'; area.spaces.active.clip_end=10000
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_A3_Inventory_Layout.blend'))
def render(name):
    scene.render.filepath=str(OUT/'previews'/name); bpy.ops.render.render(write_still=True)
if '--no-render' not in sys.argv:
    render('01_complete_layout.png')
    BODY.hide_render=True; SCALE.hide_render=True
    for o in references:
        if any(s in o.name for s in ['LCD','camera','ultrasonic','button','buzzer','LED','load cell']): o.hide_render=True
    aim(cam,(0,0,38)); render('02_base_with_inventory_proxies.png')
    REF.hide_render=True; REAR.hide_render=True
    render('03_main_base_one_piece.png')
    BASE.hide_render=False; BASE.hide_viewport=False; BODY.hide_viewport=True; SCALE.hide_viewport=True; REF.hide_viewport=True; REAR.hide_viewport=True
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_A3_Main_Base_One_Piece.blend'))
    REAR.hide_render=False; REAR.hide_viewport=False; REF.hide_render=False; REF.hide_viewport=False; BODY.hide_render=False; BODY.hide_viewport=False; SCALE.hide_render=False; SCALE.hide_viewport=False
    for o in references: o.hide_render=False
    cam.location=(330,420,280); aim(cam,(0,24,38)); render('04_rear_TT_module.png')
    # Open top access, retaining the actual raised cell/carrier relation.
    lid.hide_render=True; cam.location=(300,-360,330); aim(cam,(0,15,48)); render('05_open_top.png')
    BODY.hide_render=True; REAR.hide_render=True
    for o in references: o.hide_render=(o!=cell_ref)
    cam.location=(280,340,220); aim(cam,(0,35,72)); cam.data.ortho_scale=260
    render('06_raised_load_cell_support.png')
    tray.hide_render=True
    cam.location=(190,260,170); aim(cam,(0,48,86)); cam.data.ortho_scale=210
    render('07_raised_sensor_fixed_and_free_ends.png')

# A separate native scene/file puts just the four plastic scale pieces on a
# build plane. The silver sensor is reference hardware and is not copied here.
layout=bpy.data.scenes.new('Separate scale prints — NO silver load cell')
layout.unit_settings.system='METRIC'; layout.unit_settings.scale_length=.001
layout.unit_settings.length_unit='MILLIMETERS'; layout.world=scene.world.copy()
bpy.context.window.scene=layout
scale_positions={'S01_floating_medication_holder':(175,150),
                 'S02_fixed_end_bond_pad':(115,210),
                 'S03_free_end_bond_pad':(150,210),
                 'S04_separate_fixed_end_pedestal':(80,150)}
layout_parts=[]
for p in parts:
    if p['group']!='scale': continue
    src=p['object']; xy=scale_positions[p['name']]
    vv=[src.matrix_world@v.co for v in src.data.vertices]
    lo=[min(v[i] for v in vv) for i in range(3)]; hi=[max(v[i] for v in vv) for i in range(3)]
    shift=Vector((xy[0]-(lo[0]+hi[0])/2,xy[1]-(lo[1]+hi[1])/2,-lo[2]))
    q=src.copy(); q.data=src.data.copy(); q.location+=shift
    q.hide_render=False; q.hide_viewport=False
    layout.collection.objects.link(q); q.hide_set(False); layout_parts.append(q)
assert len(layout_parts)==4
stage=floor.copy(); stage.data=floor.data.copy(); layout.collection.objects.link(stage)
for old in STUDIO.objects:
    if old.type!='LIGHT': continue
    q=old.copy(); q.data=old.data.copy(); q.location+=Vector((150,150,0)); aim(q,(145,160,20)); layout.collection.objects.link(q)
qcam=cam.copy(); qcam.data=cam.data.copy(); qcam.location=(380,-210,260)
aim(qcam,(145,160,20)); qcam.data.ortho_scale=260; layout.collection.objects.link(qcam); layout.camera=qcam
layout.render.engine='CYCLES'; layout.cycles.samples=24; layout.cycles.use_denoising=True
layout.render.resolution_x=1280; layout.render.resolution_y=1000; layout.render.resolution_percentage=100
layout.view_settings.view_transform='AgX'; layout.view_settings.exposure=.3
layout['STATUS']='Four SEPARATE printable scale parts, flat bottoms at Z=0. NO under-cell bar and NO printed silver load cell. Coordinates in mm. Check actual cell dimensions before fabrication.'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_A3_Scale_Parts_Separate.blend'))
if '--no-render' not in sys.argv:
    layout.render.filepath=str(OUT/'previews/08_scale_parts_separate.png')
    bpy.ops.render.render(scene=layout.name,write_still=True)

if failures or collisions: raise RuntimeError('A3 geometry/interference checks need correction; do not release for printing')
print('A3_GEOMETRY_PASS — physical fit remains UNVERIFIED',flush=True)
