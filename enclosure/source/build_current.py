"""Simplified current enclosure. Run with installed Blender, not host Python.
One base, two scale prints, matching cover/lid and replaceable rear module.
Unknown physical dimensions remain placeholders: this is not a measured-fit release.
"""
import bpy, bmesh, math, json, sys, zipfile, shutil
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_geometry import material, move_coll, finish, cube, cyl, mesh, union, cut, rounded, ring, prism, qa, export_stl, world_verts
from stl_check import stl

ROOT=Path(__file__).resolve().parents[1]
P=json.loads((ROOT/'source/current.json').read_text())
A=P['layout_placeholders_NOT_measured']
OUT=ROOT/'output/current_work'
for d in ['stl/base','stl/rear-module','stl/enclosure','stl/scale','previews']:
    (OUT/d).mkdir(parents=True,exist_ok=True)
previous=OUT/'validation-and-parts.json'
if previous.exists():
    for p in json.loads(previous.read_text()).get('parts',[]):
        path=(OUT/p['file']).resolve()
        if path.is_relative_to((OUT/'stl').resolve()) and path.exists(): path.unlink()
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
LED_RED=material('Red LED reference',(.8,.018,.01))
LED_BLUE=material('Blue LED reference',(.025,.14,.9))
parts=[]; hardware=[]; references=[]
groups={BASE:'base',REAR:'rear-module',BODY:'enclosure',SCALE:'scale',TEST:'fit-tests'}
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

W=P['body_width']; L=P['body_length']; Z=P['base_bottom']; F=P['floor_top']
R=A['wheel_diameter']/2; axle_y=A['drive_axle_y']; wheel_x=A['drive_wheel_centres_x']
DY=P['rear_y_shift']; SY=P['scale_y_shift']; DX=(W-140)/2
motor_y=A['drive_motor_centre_y']; deck_dz=P['shelf_top']-50
post_floor=13.0; cell_y=58+SY; tray_y=6+SY
# Main chassis: no split floor, no separate risers or electronics deck.
base=rounded('base master',W,L,12,Z,F)
union(base,ring('low rim',W,L,12,F-.2,P['rim_top'],2.8))
union(base,ring('larger motor-battery well',110,80,4,F-.2,32,3,cy=-85))
for x in [-35,35]:
    for y in [-110,-60]: cut(base,rounded('battery retention slot',4,12,1.5,Z-1,F+1,cx=x,cy=y))
for s in [-1,1]:
    x=s*A['drive_motor_centres_x']
    union(base,box('TT glue seating land',27,76,F-.2,19.5,x,motor_y),
          ring('roomier open TT cradle',33,82,3,F-.2,23,3,cx=x,cy=motor_y))
    # Clear tyre envelope where it projects into the side rim.
    cut(base,cyl('side-wheel keepout',R+3,30,(s*wheel_x,axle_y,R),'X'))
    for yy in [motor_y-23,motor_y+24]: cut(base,rounded('TT retention slot',3.5,10,1,Z-1,F+1,cx=s*84,cy=yy))
# Rear tyre notch is cut once, after the post landing/receiver are fused.

# Permanent electronics shelf with accessible sides; supports are required in slicing.
for x,y in [(-66,-84),(66,-84),(-66,50),(66,50)]:
    union(base,box('shelf foot',10,10,F-.2,16,x,y),box('shelf pillar',8,8,15.8,57.2,x,y))
shelf=rounded('larger slotted electronics shelf',150,150,5,56.8,60,cy=-15)
for x in [-60,-40,-20,0,20,40,60]:
    for y in [-75,-55,-35,-15,5,25,45]: cut(shelf,rounded('wire/retention slot',3.5,10,1.2,56,61,cx=x,cy=y))
union(base,shelf)
pi_x,pi_y=-5,0
pi_holes=[(pi_x+x,y) for x in [-39,19] for y in [-24.5,24.5]]
pi_ring=ring('Pi mounting perimeter - unchanged board interface',96,68,5,59.8,63,8,cx=pi_x)
for x,y in pi_holes:
    union(pi_ring,cyl('Pi mounting-hole support',2.6,15.2,(x,y,67.4)),cyl('Pi plain locating pin',1.15,4,(x,y,76.8)))
union(base,pi_ring)

# Keyed blind socket locates the separate post positively without another clip.
# Local integral landing retains 2 mm below the socket while the rest of the
# much larger floor is only 3.2 mm thick. The separate post interface is unchanged.
union(base,rounded('integral post socket landing',34,30,3,F-.2,post_floor,cx=-30,cy=cell_y))
socket_xy=[(x,y+SY) for x,y in [(-36.3,46.7),(-23.7,46.7),(-23.7,64.3),(-26.7,67.3),(-36.3,67.3)]]
cut(base,prism('post keyed locating socket',socket_xy,10,13.5))
cover_pegs=[(-W/2+11,-L/2+14),(W/2-11,-L/2+14),(-W/2+11,L/2-13),(W/2-4.5,L/2-14)]
for x,y in cover_pegs:
    union(base,cyl('cover locating pedestal',4.2,35.2-F,(x,y,(F-.2+35)/2)),cyl('cover peg',2.5,7,(x,y,37.5)))
for x,y in [(-35,-134),(35,-134),(-83,20)]:
    comb=box('cable comb foot',20,8,F-.2,15,x,y)
    for xx in [-7,-3.5,0,3.5,7]: union(comb,box('comb tooth',1.7,6,14.8,20,x+xx,y))
    union(base,comb)

# Rear removable dovetail: a fixed wheel module now, a caster adapter later.
receiver=box('rear dovetail receiver',24,66,F-.2,21,53,55+DY)
female=[(45,14),(61,14),(59,19),(59,22),(47,22),(47,19)]
cut(receiver,xz_prism('rear-open female channel',female,24+DY,92+DY))
union(base,receiver)
cut(base,cyl('rear tyre clearance through local socket landing',R+3,34,(0,66+DY,R),'X'))
cut(base,cyl('rear cross-key path through outer wall',1.85,W/2-30+5,((30+W/2+5)/2,84.1+DY,17),'X'))

# Front emergency cutoff is reserved, not a selected or wired switch.
cutoff_cut=box('cutoff opening',14,26,18,36,-38,-L/2+3)
cut(base,cutoff_cut)
for x in [-13,13]: cut(base,cyl('ultrasonic pass-through',8.3,36,(x,-L/2+4,32),'Y'))
part(base,'B01_CURRENT_single_piece_base',BASE,note='Owner requested EXACT 240 x 300 mm footprint, ONE connected print. Side motor glue cradles now clear the central shelf; 104 x 74 mm battery well and open glue space. 3.2 mm floor with integral socket landing at X=-30,Y=118. K1 Max nominal Y margin ZERO: no outer brim/skirt/raft; inspect profile/purge/support bounds. New slicing required; physical fit unverified.')

def cartridge_core():
    male=[(45.4,14.3),(60.6,14.3),(58.6,18.7),(47.4,18.7)]
    o=xz_prism('rear cartridge male tongue',male,30+DY,82+DY)
    union(o,box('tongue neck',6,22,18.5,24.3,53,55+DY),box('cartridge upper arm',19,22,21.3,24.3,46.5,55+DY))
    return o
rear=cartridge_core()
union(rear,box('TT module outer leg',3,76,13.2,24.3,38.5,46+DY),box('TT module mounting bed',23,76,13.2,17,28.5,46+DY))
union(rear,box('TT motor support pad',19,70,16.8,19.5,26.5,46+DY))
for yy in [9,83]: union(rear,box('TT module end locator',19,3,16.8,24,26.5,yy+DY))
part(rear,'R01_rear_TT_cartridge',REAR,MINT,note='Removable TEMPORARY fixed-axis rear support. Owner says faulty third TT wheel spins freely by hand; loaded drag and turning remain untested. Bond motor only at its housing lands after measuring. Insert module from rear along -Y.')
pin_start,pin_end=41.5,W/2+1.5
key=cyl('extended rear retaining key',1.6,pin_end-pin_start,((pin_start+pin_end)/2,84.1+DY,17),'X')
cut(key,box('flat D-section print face cutter',W,20,0,15.8,70,84.1+DY))
union(key,box('accessible flat pin head',3,7,15.8,18.6,W/2+2.8,84.1+DY))
part(key,'R02_rear_retaining_pin',REAR,MINT,note='Longer D-section pin reaches from internal rear receiver to right outer wall. Supplied FLAT on continuous underside, not upright. Insert from right behind tongue; keep removable. Never glue wheel. A printed keeper is not added.')
# No speculative future-caster file: the existing rear interface stays available.

# One lift-off hood. Base and hood use the FULL nominal 300 mm bed length.
z0,z1=P['rim_top'],P['roof_z']; wall=2.2
k=46/(z1-z0)
def outline(z,inner=False):
    f=(z-z0)/(z1-z0); w=W-12*f; front=-L/2+46*f; back=L/2-6*f
    from blender_geometry import rounded_points
    return [(x,y,z) for x,y in rounded_points(w-(2*wall if inner else 0),back-front-(2*wall if inner else 0),10-(wall if inner else 0),cy=(front+back)/2)]
loops=[outline(z0),outline(z1),outline(z1,True),outline(z0,True)]
n=len(loops[0]); faces=[]
for j in range(4):
    for i in range(n): faces.append((j*n+i,j*n+(i+1)%n,((j+1)%4)*n+(i+1)%n,((j+1)%4)*n+i))
hood=mesh('removable hood',sum(loops,[]),faces)
roof=rounded('top access ring',W-12,L-52,10,z1-2.2,z1,cy=20)
cut(roof,rounded('top carrier opening',178,68,8,z1-4,z1+1,cy=tray_y))
union(hood,roof)
# Side arches are cut once, after locator ties, avoiding coincident Boolean seams.
cut(hood,cyl('rear-wheel arch',R+3,38,(0,66+DY,R),'X'))
for x,y in cover_pegs:
    union(hood,box('cover socket tie',9,12,35,43,math.copysign(W/2-5,x),y),cyl('cover socket body',4.2,10,(x,y,40)))
    cut(hood,cyl('cover locating bore',2.8,9,(x,y,38)))
for s in [-1,1]: cut(hood,cyl('side-wheel clearance after socket ties',R+3,30,(s*wheel_x,axle_y,R),'X'))
alpha=math.atan2(1,k); normal=Vector((0,-math.sin(alpha),math.cos(alpha)))
def front_at(z): return -L/2+k*(z-z0)
def facebox(name,w,h,t,z,offset=0,x=0):
    o=cube(name,(w,h,t),(0,0,0)); o.rotation_euler.x=alpha
    o.location=Vector((x,front_at(z),z))+normal*offset
    bpy.context.view_layer.objects.active=o; bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
    return o
lcd_z=z1-20.5
cut(hood,facebox('LCD1602 viewing window',65.5,17,35,lcd_z))
# Integrated adhesive land around a larger bezel clearance; no separate LCD insert.
lcd_land=facebox('integral LCD mounting land',92,42,1.8,lcd_z,-2.5)
cut(lcd_land,facebox('LCD bezel rear clearance',75,28,12,lcd_z,-3))
union(hood,lcd_land)
cut(hood,facebox('camera/ribbon aperture',28,22,30,58))
for x in [-13,13]: cut(hood,cyl('ultrasonic opening',8.3,36,(x,-L/2+4,32),'Y'))
led_x=W/2-24
for x in [-led_x,led_x]: cut(hood,cyl('LED opening',2.7,30,(x,front_at(57),57),'Y'))
button_y,button_z=P['button_mount']['centre_yz_mm']
# Owner confirmed a PCB tactile switch with its small black actuator, not a
# threaded round panel button. A generous finger well avoids a precision-fit
# assumption. Its rear annular face and inner walls provide glue lands for the
# board/fixed housing; the board position can be set by hand before bonding.
def side_rect(name,w,h,r,x0,x1):
    o=rounded(name,h,w,r,x0,x1)
    o.rotation_euler.y=math.pi/2; o.location=(0,button_y,button_z)
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
    return o
button_seat=side_rect('integral tactile button well and glue land',23,23,3,58+DX,68+DX)
union(hood,button_seat)
cut(hood,side_rect('open tactile button finger well',16.5,16.5,2,54+DX,73+DX))
for yy,zz in [(10,83),(6,83),(14,83),(10,79),(10,87)]: cut(hood,cyl('buzzer grille',1.1,20,(-65-DX,yy,zz),'X'))
for yy in [-10,0,10,20]:
    for zz in [78,86]: cut(hood,box('cooling vent',22,4,zz-1.2,zz+1.2,67+DX,yy))
cut(hood,box('cutoff continued opening',14,26,18,36,-38,-L/2+3))
cut(hood,box('rear cable access',22,25,42,54,-36,L/2-4))
# Camera surround is fused into this same cover, removing another loose print.
camera=facebox('integrated camera surround',34,24,2.8,58,1.2)
union(camera,facebox('camera insert lip',27.2,21.2,2.4,58,-.9))
cut(camera,facebox('camera lens starter aperture',16,16,12,58))
union(hood,camera)
part(hood,'E01_CURRENT_lift_off_hood',BODY,note='ONE matching removable cover. Integrated LCD1602/camera surrounds and PCB tactile-button finger well. Small black actuator, no orange cap or separate printed button. Well 16.5 mm square; rear glue land/inner walls receive board or fixed housing after positioning by hand. Red/blue LEDs on front. Exact module dimensions remain unmeasured. 2.2 mm main wall.')

lid=rounded('lift-off medication lid',186,76,10,z1,z1+2,cy=tray_y)
union(lid,ring('lid locating skirt',177.2,67.2,7.5,z1-3,z1+.2,1.6,cy=tray_y),rounded('lid finger pull',28,10,4,z1,z1+2,cy=tray_y-40))
part(lid,'E06_lift_off_top_lid',BODY,DARK,rotation=(180,0,0),note='Matching lid, now 2 mm thick. Supplied OUTSIDE FACE DOWN so the locating skirt prints upward without support. Do not auto-flip. Lid remains separate for medicine access.')

# Floating carrier is connected to the cell free end only, via a rear tail.
# Lower the tray to meet the real cell directly; the 7.5 mm spacer disappears.
tray=rounded('wider floating holder floor',170,60,7,107.5,110.5,cy=tray_y)
union(tray,ring('holder retaining rim',170,60,7,110.3,116.5,2.0,cy=tray_y),box('direct cell landing tail',16,32,107.5,110.5,30,50+SY))
part(tray,'P03_medicine_tray',SCALE,BLUE,note='ONE tray, no spacer block. Flat tail underside bonds directly to the cell FREE END at Z=107.5. Print flat underside down, no supports. Holder for a bought removable container. Keep walls/lid/wires clear.')

# Hollow U-section post: retains the outside mounting geometry but removes
# unused bulk. The 0.8 mm fixed-end land is fused into its top.
pedestal=box('post foot',28,22,post_floor,17,-30,cell_y)
land_profile=[(y+SY,z) for y,z in [(49,93.8),(67,93.8),(67,94),(66,94.8),(50,94.8),(49,94)]]
ln=len(land_profile)
lv=[(x,y,z) for x in [-38,-22] for y,z in land_profile]
lf=[tuple(reversed(range(ln))),tuple(range(ln,2*ln))]+[(i,(i+1)%ln,(i+1)%ln+ln,i+ln) for i in range(ln)]
union(pedestal,box('hollow post outside',20,22,16.8,94,-30,cell_y),mesh('chamfered integrated cell land',lv,lf))
cut(pedestal,box('open-back material relief',14.8,22,19.4,91.6,-30,60.4+SY))
# Asymmetric key: its bottom slopes so it prints without support when the post
# lies on its closed front face. Only the matching orientation fits the socket.
key_xy=[(x,y+SY) for x,y in [(-36,47),(-24,47),(-24,64),(-27,67),(-36,67)]]
kv=[(x,y,13-(y-47-SY)*2.7/20) for x,y in key_xy]+[(x,y,13.2) for x,y in key_xy]
kn=len(key_xy); kf=[tuple(reversed(range(kn))),tuple(range(kn,2*kn))]+[(i,(i+1)%kn,(i+1)%kn+kn,i+kn) for i in range(kn)]
union(pedestal,mesh('sloping locating key',kv,kf))
part(pedestal,'P02_keyed_loadcell_post',SCALE,WHITE,rotation=(90,0,0),note='ONE hollow post, unchanged interface size. Key enters socket at X=-30,Y=118 on integral base landing. Glue foot after dry fit. Supplied lying on closed front face. No separate pad and no bar below sensing span.')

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
    ref(cube('REFERENCE working TT motor',A['tt_body_xyz'],(s*A['drive_motor_centres_x'],motor_y,R),YELLOW,bevel=1))
    ref(cyl('REFERENCE TT shaft',3,22,(s*(W/2+1.25),axle_y,R),'X',METAL),False)
wheel('REFERENCE temporary rear wheel',0,66+DY,R)
ref(cube('REFERENCE faulty rear TT motor — freely turning by hand',A['tt_body_xyz'],(25,46+DY,R),YELLOW,bevel=1))
ref(cyl('REFERENCE rear shaft',3,18,(6.5,66+DY,R),'X',METAL),False)
ref(cube('REFERENCE planned motor battery — NOT SELECTED',A['motor_battery_xyz'],(0,-85,F+A['motor_battery_xyz'][2]/2),BLUE,bevel=1))
pi=box('REFERENCE Raspberry Pi 5 16 GB PCB',85,56,75,76.6,pi_x,0)
for x,y in pi_holes: cut(pi,cyl('mounting hole',1.35,4,(x,y,75.8)))
finish(pi,pi.name,PCB); ref(pi)
ref(cube('REFERENCE unconfirmed Pi cooler',A['pi_cooler_xyz'],(-14,0,88.6),METAL,bevel=.5))
for y in [-17,0,17]: ref(cube('REFERENCE Pi connectors',(21,13,17),(30,y,85.1),METAL),False)
ref(cube('REFERENCE planned motor driver — NOT PURCHASED',A['motor_driver_xyz'],(-28,-65,67.5),PCB))
ref(cube('REFERENCE available HX711 — size unmeasured',A['hx711_xyz'],(29,-65,65),PCB))
cell_ref=box('REFERENCE repaired load cell — rating unconfirmed',80,12.7,94.8,107.5,0,cell_y)
finish(cell_ref,cell_ref.name,METAL); ref(cell_ref)
lcd_ref=facebox('REFERENCE LCD1602 variant envelope',87,36,20,lcd_z,-13.6)
finish(lcd_ref,lcd_ref.name,PCB); ref(lcd_ref)
lcd_glass=facebox('REFERENCE LCD1602 viewing area',64.5,16,.3,lcd_z,-3.4)
finish(lcd_glass,lcd_glass.name,material('LCD1602 blue screen',(.01,.045,.22))); ref(lcd_glass)
camera_ref=facebox('REFERENCE available camera PCB — model unknown',25,24,2,58,-4)
finish(camera_ref,camera_ref.name,PCB); ref(camera_ref)
for x in [-13,13]: ref(cyl('REFERENCE assumed ultrasonic transducer',7.8,14,(x,-L/2+2,32),'Y',METAL))
ref(box('REFERENCE assumed ultrasonic PCB',45,3,22,42,0,-L/2+11))
# Representative uncapped tactile switch only; size is NOT measured from photo.
ref(cube('REFERENCE tactile button PCB — size unmeasured',(1.6,20,25),(57.2+DX,button_y,button_z),PCB))
ref(cube('REFERENCE fixed black tactile button housing — size unmeasured',(7,12,12),(61.5+DX,button_y,button_z),DARK,bevel=.5))
ref(cube('REFERENCE tactile button metal face',(0.3,11.5,11.5),(65.15+DX,button_y,button_z),METAL))
ref(cyl('REFERENCE small black tactile button actuator — NO orange cap',3.2,3.5,(67.05+DX,button_y,button_z),'X',DARK))
ref(cyl('REFERENCE available buzzer — dimensions unknown',6,6,(-60-DX,10,83),'X',DARK))
for x in [-led_x,led_x]: ref(cyl('REFERENCE red LED' if x<0 else 'REFERENCE blue LED',2.5,6,(x,front_at(57)-1,57),'Y',LED_RED if x<0 else LED_BLUE),False)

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
    try: _,_,binary=stl(file,max_dimension=300)
    except Exception as e: binary={'error':str(e)}; failures.append(p['name']+' STL')
    if any(report[k] for k in ['non_manifold_edges','loose_vertices','degenerate_faces']) or report['connected_components']!=1 or report['volume_mm3']<=0:
        failures.append(p['name']+' mesh')
    row={k:v for k,v in p.items() if k not in ['object','rotation']}
    row.update(file=str(file.relative_to(OUT)),dimensions_mm=dims,mesh_check=report,binary_stl_check=binary)
    manifest.append(row); print('PART',p['name'],dims,report,flush=True)
    if p['group']=='base': shutil.copyfile(file,OUT/'Adelonix_CURRENT_Main_Base_One_Piece.stl')

# Test positive intersections in the selected TT configuration.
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
# A control can clear the case yet still be hidden behind a bought wheel.
# Check that its reference envelope does not occupy either rotating tyre.
for a in references:
    if 'button' not in a.name: continue
    for b in references:
        if 'powered side wheel tyre' in b.name: pair(a,b,'button / rotating wheel access')
# Regression check: actual printed parts must leave the region beneath the
# sensing section and free end empty, not merely separated by a small stop gap.
clear_zone=box('unsupported sensor-span clearance probe',59.8,12.7,70,94.7,10.1,cell_y)
for o in installed: pair(clear_zone,o,'unsupported sensor span / print')
bpy.data.objects.remove(clear_zone,do_unlink=True)
report=dict(revision=P['revision'],measured_fit_verified=False,owner_confirmed_inventory='../../docs/ACTUAL_HARDWARE_INVENTORY_2026-11-19.md',parts=manifest,
            geometry_failures=failures,assumed_envelope_collisions=collisions,candidate_intersection_checks=candidates,
            under_cell_bar_present=False,separate_scale_print_parts=[p['name'] for p in parts if p['group']=='scale'],separate_spacer_blocks=0,
            post_attachment='asymmetric sloping key into blind socket at X=-30,Y=118 on integral raised landing; glue foot after dry fit',
            requested_base_mm=[240,300],nominal_bed_mm=[300,300,300],base_y_edge_clearance_mm=0,
            actual_slicer_toolpaths_verified=False,old_compact_gcode_obsolete=True,
            rear_free_rotation='owner-reported hand rotation only; loaded drag, steering and retention untested',
            caveats=['Exact 300 mm length is at nominal bed limit. No outer brim/skirt/raft; actual profile/purge/support bounds require fresh slicing. Do not bypass out-of-bounds warnings.','No under-cell crossbar or overload stop. Only fixed-end post supports the sensor from below.','No breadboard. Driver/battery remain planned, caster lost.','All unresolved physical dimensions remain placeholders.','No physical strength, movement, thermal, weighing or actual toolpath approval.'])
(OUT/'validation-and-parts.json').write_text(json.dumps(report,indent=2))
print('COLLISIONS',json.dumps(collisions,indent=2),flush=True)

# Studio views and editable native files. Reference hardware NEVER enters STL exports.
TEST.hide_render=True; TEST.hide_viewport=True
scene.world.use_nodes=True; scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.19,.22,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.5
floor=box('studio floor',10000,10000,-3,-1); finish(floor,floor.name,material('Backdrop',(.13,.17,.19),.8)); move_coll(floor,STUDIO)
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(330,-400,280)); cam=bpy.context.object; move_coll(cam,STUDIO)
cam.data.type='ORTHO'; cam.data.ortho_scale=475; cam.data.clip_end=100000; aim(cam,(0,0,65)); scene.camera=cam
for name,loc,energy,size in [('Key',(170,-240,430),1100000,300),('Fill',(-350,-30,240),800000,260),('Rim',(120,320,420),1400000,260)]:
    bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.name=name; o.data.energy=energy; o.data.shape='DISK'; o.data.size=size; aim(o,(0,0,40)); move_coll(o,STUDIO)
scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.cycles.use_denoising=True
scene.render.resolution_x=1280; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'; scene.view_settings.exposure=.3
scene['STATUS']='CURRENT: OWNER REQUESTED 300 x 240 mm SINGLE BASE. Matching enlarged hood/lid/tray; real hardware interfaces not scaled. Seven functional prints. Base and hood use FULL nominal bed length: fresh slicing required, no outer brim/skirt/raft, do not bypass profile bounds. Actual component fit unverified. See PRINT_THIS/START_HERE.md.'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'; area.spaces.active.clip_end=10000
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_CURRENT_Inventory_Layout.blend'))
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
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_CURRENT_Main_Base_One_Piece.blend'))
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

# A separate native scene/file puts just the two plastic scale pieces on a
# build plane. The silver sensor is reference hardware and is not copied here.
layout=bpy.data.scenes.new('Separate scale prints — NO silver load cell')
layout.unit_settings.system='METRIC'; layout.unit_settings.scale_length=.001
layout.unit_settings.length_unit='MILLIMETERS'; layout.world=scene.world.copy()
bpy.context.window.scene=layout
scale_positions={'P03_medicine_tray':(190,155),'P02_keyed_loadcell_post':(55,150)}
layout_parts=[]
for p in parts:
    if p['group']!='scale': continue
    src=p['object']; xy=scale_positions[p['name']]
    vv=world_verts(src,p['rotation'])
    lo=[min(v[i] for v in vv) for i in range(3)]; hi=[max(v[i] for v in vv) for i in range(3)]
    shift=Vector((xy[0]-(lo[0]+hi[0])/2,xy[1]-(lo[1]+hi[1])/2,-lo[2]))
    me=bpy.data.meshes.new(src.name+' print orientation')
    me.from_pydata([tuple(v+shift) for v in vv],[],[tuple(f.vertices) for f in src.data.polygons]);me.update()
    for mat in src.data.materials: me.materials.append(mat)
    q=src.copy(); q.data=me; q.matrix_world=Matrix.Identity(4)
    q.hide_render=False; q.hide_viewport=False
    layout.collection.objects.link(q); q.hide_set(False); layout_parts.append(q)
assert len(layout_parts)==2
stage=floor.copy(); stage.data=floor.data.copy(); layout.collection.objects.link(stage)
for old in STUDIO.objects:
    if old.type!='LIGHT': continue
    q=old.copy(); q.data=old.data.copy(); q.location+=Vector((150,150,0)); aim(q,(145,160,20)); layout.collection.objects.link(q)
qcam=cam.copy(); qcam.data=cam.data.copy(); qcam.location=(380,-210,260)
aim(qcam,(145,160,20)); qcam.data.ortho_scale=260; layout.collection.objects.link(qcam); layout.camera=qcam
layout.render.engine='CYCLES'; layout.cycles.samples=24; layout.cycles.use_denoising=True
layout.render.resolution_x=1280; layout.render.resolution_y=1000; layout.render.resolution_percentage=100
layout.view_settings.view_transform='AgX'; layout.view_settings.exposure=.3
layout['STATUS']='Only TWO scale prints: keyed post and wider tray, arranged in the SAME orientations as the supplied STLs. No loose blocks or under-cell bar. Silver cell is not printed.'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_CURRENT_Scale_Parts_Separate.blend'))
if '--no-render' not in sys.argv:
    layout.render.filepath=str(OUT/'previews/08_scale_parts_separate.png')
    bpy.ops.render.render(scene=layout.name,write_still=True)

if failures or collisions: raise RuntimeError('CURRENT geometry/interference checks need correction; do not release for printing')
print('CURRENT_GEOMETRY_PASS — physical fit remains UNVERIFIED',flush=True)
