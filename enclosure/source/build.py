"""Blender 5.3 procedural enclosure. Coordinates and STL vertices are mm.
Run: blender --background --python enclosure/source/build.py
Source and printable meshes only; reference hardware is NEVER exported.
"""
import bpy, bmesh, math, json, struct, sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT / 'source/parameters.json').read_text())
OUT = ROOT / 'output'
for d in ['stl/base-first', 'stl/enclosure', 'stl/fit-tests', 'previews']:
    (OUT/d).mkdir(parents=True, exist_ok=True)
# Retire only files listed by our previous generated manifest, avoiding stale exports.
old_manifest=OUT/'parts-manifest.json'
if old_manifest.exists():
    for old in json.loads(old_manifest.read_text()).get('parts',[]):
        old_path=(OUT/old['file']).resolve()
        if old_path.is_relative_to((OUT/'stl').resolve()) and old_path.exists(): old_path.unlink()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for coll in list(bpy.data.collections):
    if coll.name != 'Collection': bpy.data.collections.remove(coll)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .001
scene.unit_settings.length_unit = 'MILLIMETERS'

def collection(name):
    c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
BASE=collection('01 PRINT — rolling base first')
SHELL=collection('02 PRINT — enclosure and lid')
TEST=collection('00 PRINT — fit coupons first')
REF=collection('90 REFERENCE ONLY — assumed hardware, DO NOT PRINT')
STUDIO=collection('99 Studio')
parts=[]; refs=[]

def material(name, rgb, rough=.36, metallic=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1); m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF'); n.inputs['Base Color'].default_value=(*rgb,1)
    n.inputs['Roughness'].default_value=rough; n.inputs['Metallic'].default_value=metallic
    return m
WHITE=material('Warm porcelain PETG',(.80,.84,.84))
DARK=material('Graphite base PETG',(.055,.078,.088))
MINT=material('Mint joints and accents',(.20,.72,.48))
BLUE=material('Blue removable carrier',(.16,.42,.59))
BLACK=material('Reference rubber',(.024,.029,.033),.7)
YELLOW=material('Reference motors — NOT PRINTABLE',(.78,.52,.07))
PCB=material('Reference boards — NOT PRINTABLE',(.025,.23,.16))
METAL=material('Reference metal — NOT PRINTABLE',(.42,.5,.55),.25,.7)
GLASS=material('Reference display — NOT PRINTABLE',(.012,.034,.049),.2)

def move_coll(o,c):
    for oc in list(o.users_collection): oc.objects.unlink(o)
    c.objects.link(o)
def finish(o,name,mat=None):
    o.name=name
    if mat: o.data.materials.clear(); o.data.materials.append(mat)
    return o
def cube(name,dims,loc,mat=None,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object
    o.dimensions=dims; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        m=o.modifiers.new('Small edge radius','BEVEL'); m.width=bevel; m.segments=3
        bpy.ops.object.modifier_apply(modifier=m.name)
    return finish(o,name,mat)
def cyl(name,r,depth,loc,axis='Z',mat=None,vertices=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
    o=bpy.context.object
    if axis=='X': o.rotation_euler.y=math.pi/2
    if axis=='Y': o.rotation_euler.x=math.pi/2
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    return finish(o,name,mat)
def mesh(name,verts,faces,mat=None):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); scene.collection.objects.link(o)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(me); bm.free(); return finish(o,name,mat)
def boolean(o,tool,op='DIFFERENCE'):
    bpy.context.view_layer.objects.active=o
    m=o.modifiers.new(op,'BOOLEAN'); m.operation=op; m.solver='EXACT'; m.object=tool
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(tool,do_unlink=True); return o
def union(o,*tools):
    for t in tools: boolean(o,t,'UNION')
    return o
def cut(o,*tools):
    for t in tools: boolean(o,t)
    return o
def duplicate(o,name):
    q=o.copy(); q.data=o.data.copy(); scene.collection.objects.link(q); q.name=name; return q
def clip(o,lo,hi):
    dims=[hi[i]-lo[i] for i in range(3)]; loc=[(hi[i]+lo[i])/2 for i in range(3)]
    return boolean(o,cube('clip',dims,loc),'INTERSECT')
def register(o,name,group,mat,qty=1,rotation=None,note=''):
    finish(o,name,mat); move_coll(o,group)
    o['printable']=True; o['quantity']=qty; o['assembly_note']=note
    parts.append({'object':o,'name':name,'group':group,'qty':qty,'rotation':rotation,'note':note})
    return o
def reference(o):
    move_coll(o,REF); refs.append(o); o['printable']=False; return o

def rounded_points(w,l,r,cx=0,cy=0,n=12):
    pts=[]
    for x,y,start in [(w/2-r,l/2-r,0),(-w/2+r,l/2-r,90),(-w/2+r,-l/2+r,180),(w/2-r,-l/2+r,270)]:
        for i in range(n+1):
            a=math.radians(start+i*90/n); pts.append((cx+x+r*math.cos(a),cy+y+r*math.sin(a)))
    return pts
def prism(name,pts,z0,z1,mat=None):
    n=len(pts); v=[(x,y,z) for z in [z0,z1] for x,y in pts]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,v,f,mat)
def rounded(name,w,l,r,z0,z1,cx=0,cy=0,mat=None):
    return prism(name,rounded_points(w,l,r,cx,cy),z0,z1,mat)
def ring(name,w,l,r,z0,z1,t,cx=0,cy=0,mat=None):
    a=rounded(name,w,l,r,z0,z1,cx,cy,mat)
    return cut(a,rounded('void',w-2*t,l-2*t,max(.5,r-t),z0-1,z1+1,cx,cy))

# BASE: six-mm floor, low perimeter fence, clearance for both motor shafts.
W=P['body_width']; L=P['body_length']; Z=P['base_bottom']; TOP=Z+P['base_thickness']
base=rounded('master base',W,L,18,Z,TOP)
union(base,ring('low protective rim',W,L,18,TOP-.4,P['rim_top'],3.5))
for s in [-1,1]:
    cut(base,cyl('shaft clearance',9,30,(s*118,70,40),'X'))
for x in [-105,105]:
    for y in [-128,128]:
        union(base,cyl('shell pedestal',6,18,(x,y,35)),cyl('shell locating peg',3,8,(x,y,47)))
# Battery well is open, motor cradles leave shafts and wiring exposed.
union(base,ring('battery locating rim',150,58,5,TOP-.3,33,3,cy=103))
for s in [-1,1]:
    x=s*P['assumed_motor_centres_x']
    union(base,ring('motor locating cradle',32,76,3,TOP-.3,32,3,cx=x,cy=66))
    cut(base,cyl('shaft path',9,32,(x,70,40),'X'))
    for y in [34,98]:
        # Seats interrupt the low cradle walls; bridges must not intersect those walls.
        cut(base,cube('motor bridge landing',(32.4,10.4,7),(x,y,TOP+3.5)))
for x in [-58,58]:
    for y in [75.5,130.5]:
        cut(base,cube('battery bridge landing',(10.4,7,8),(x,y,TOP+4)))
# Cable pass-throughs away from wheel mounting landings.
for x in [-54,54]:
    for y in [84,119]: cut(base,rounded('strap/cable slot',4,13,1.5,Z-1,TOP+1,cx=x,cy=y))
for x in [-60,60]:
    cut(base,rounded('wiring port',20,12,3,Z-1,TOP+1,cx=x,cy=-50))
gap=P['split_gap']/2
# A1 is a true single body, not a plate containing disjoint printable accessories.
# Open cradles allow bought motors/battery to be fitted from above and retained
# with suitable removable adhesive. The bought caster flange bonds directly to
# the flat underside at (0,-113), so no separate printed caster cage is needed.
# Four risers overlap the floor and deck, fusing the electronics platform in place.
for i,(x,y) in enumerate([(-65,-84),(65,-84),(-65,44),(65,44)]):
    union(base,cube('integrated riser foot',(20,20,3.2),(x,y,TOP+1.4)),
          cube('integrated pillar',(12,12,37.2),(x,y,TOP+19.6)))
deck=rounded('integrated deck',170,150,6,63.8,68,cy=-20)
for x in [-55,-32,-9,14,37,60]:
    for y in [-68,-43,3,28]:
        cut(deck,rounded('mount/wire slot',4,14,1.5,63,69,cx=x,cy=y))
union(base,deck)
for i,(x,y) in enumerate([(-63,-112),(63,-112),(-38,65),(38,65)]):
    o=cube('comb foot',(26,12,2.6),(x,y,TOP+1.1))
    for xx in [-10,-5,0,5,10]: union(o,cube('comb finger',(2.2,8,7),(x+xx,y,TOP+5.5)))
    union(base,o)

# Pi 5 edge-free carrier. The official drawing gives nominal holes at 3.5/61.5
# along the 85 mm edge and 3.5/52.5 along the 56 mm edge. Verify physical board.
pi_cx,pi_cy=-25,-42
pi_holes=[(pi_cx+xx,pi_cy+yy) for xx in [-39,19] for yy in [-24.5,24.5]]
pi_tray=ring('Pi 5 integrated open carrier',96,68,5,67.8,71,10,cx=pi_cx,cy=pi_cy)
for x,y in pi_holes:
    union(pi_tray,cyl('PCB support',2.6,6.3,(x,y,73.85)),cyl('unthreaded locating pin',1.15,4,(x,y,78.8)))
union(base,pi_tray)
register(base,'B01_base_one_piece',BASE,WHITE,note='ONE connected base: 240 x 290 x 60.8 mm. Flat underside down. Enable removable supports EVERYWHERE under raised deck; build-plate-only support cannot reach above the floor. Integrated floor, cradles, risers, deck, Pi carrier, combs and shell pegs. No split joints or separate printed base pieces.')

# UPPER SHELL: watertight loft, open bottom, ring roof, replaceable screen adapter.
z0=P['rim_top']; z1=P['roof_z']; wall=P['wall']
k=(P['roof_front_y']+L/2)/(z1-z0)
rear_k=(P['roof_back_y']-L/2)/(z1-z0)
def boundary(z,inner=False):
    f=(z-z0)/(z1-z0); w=W+(P['roof_width']-W)*f
    front=-L/2+(P['roof_front_y']+L/2)*f; back=L/2+(P['roof_back_y']-L/2)*f
    return rounded_points(w-(2*wall if inner else 0),back-front-(2*wall if inner else 0),18-(wall if inner else 0),cy=(back+front)/2)
loops=[]
for z,inn in [(z0,False),(z1,False),(z1,True),(z0,True)]: loops.append([(x,y,z) for x,y in boundary(z,inn)])
n=len(loops[0]); verts=sum(loops,[]); faces=[]
for ringi in range(4):
    j=(ringi+1)%4
    for i in range(n): faces.append((ringi*n+i,ringi*n+(i+1)%n,j*n+(i+1)%n,j*n+i))
shell=mesh('shell master',verts,faces)
roof=rounded('roof ring',220,228,18,146.8,150,cy=26)
cut(roof,rounded('carrier well',190,170,12,145,152,cy=30))
union(shell,roof)
# Wheel arches continue to the bottom edge; axle/wheel visual clearance 4 mm radial.
for s in [-1,1]: cut(shell,cyl('wheel arch',44,60,(s*120,70,40),'X',vertices=96))
# Locating socket pads join the side walls, receiving the four base pegs.
for x in [-105,105]:
    for y in [-128,128]:
        union(shell,cube('socket wall tie',(18,14,10),(math.copysign(110,x),y,49)),cyl('socket tower',6,12,(x,y,50)))
        cut(shell,cyl('base peg bore',3.3,10,(x,y,47)))
alpha=math.atan2(1,k); frontrot=Matrix.Rotation(alpha,4,'X')
front_center=Vector((0,-L/2+k*(105-z0),105))
normal=Vector((0,-math.sin(alpha),math.cos(alpha)))
def panelbox(name,w,h,t,offset=0,loc=None):
    o=cube(name,(w,h,t),(0,0,0)); o.rotation_euler.x=alpha
    o.location=(front_center if loc is None else Vector(loc))+normal*offset
    bpy.context.view_layer.objects.active=o; bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
    return o
cut(shell,panelbox('screen aperture',142,74,40))
# Ultrasonic openings centred low, with a generous internal board access volume.
for x in [-13,13]: cut(shell,cyl('ultrasonic opening',P['ultrasonic_hole_diameter']/2,45,(x,-146,57),'Y'))
# Rear service apertures, round mute button hole and ventilation (raw assumed fit).
cut(shell,rounded('unused tool',1,1,.3,-10,-9)) if False else None
cut(shell,cube('USB access',(18,30,10),(-33,148,66),bevel=2),cube('switch access',(14,30,20),(0,148,66),bevel=1.5))
cut(shell,cyl('mute button hole',6.3,35,(33,148,66),'Y'))
for x in [-35,-25,-15,-5,5,15,25,35]:
    for z in [91,99]: cut(shell,cube('rear vent',(5,32,3),(x,148,z),bevel=.8))
# Shallow front status-light recesses for optional external translucent strips.
for x in [-81,81]: cut(shell,cube('light window',(38,35,3),(x,-148,60),bevel=1))
for ix,(xa,xb) in enumerate([(-200,-gap),(gap,200)]):
    for iy,(ya,yb) in enumerate([(-220,20-gap),(20+gap,220)]):
        o=duplicate(shell,'shell quadrant'); clip(o,(xa,ya,40),(xb,yb,180))
        register(o,f'E0{1+ix+2*iy}_shell_{"left" if ix==0 else "right"}_{"front" if iy==0 else "rear"}',SHELL,WHITE,
                 note='Bottom cut edge on bed; support front window and arches as needed. Bond inside splice strips, then fit to the base pegs. Do not glue shell to base.')
bpy.data.objects.remove(shell,do_unlink=True)
# Inside glue bridges: exact side/rear slope, broad bond area on both sides of seam.
for s in [-1,1]:
    zs=[88,142]; vv=[]
    for z in zs:
        outer=120-10*(z-z0)/(z1-z0)-wall-.15
        for xx,yy in [(outer-2.4,7),(outer,7),(outer,33),(outer-2.4,33)]: vv.append((s*xx,yy,z))
    o=mesh('side seam bridge',vv,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    if s==-1: register(o,'E05_side_glue_bridge',SHELL,WHITE,qty=2,rotation=(0,90,0),note='Inside each side wall, bridging y=20 seam. Print on broad flat face; use gap-filling adhesive. Mirror second part on X using supplied right-hand STL.')
    else: register(o,'E05b_side_glue_bridge_right',SHELL,WHITE,rotation=(0,-90,0),note='Right-handed partner of E05; one each, not two left parts.')
# Correct E05 quantity is one because the right-hand partner has its own export.
parts[-2]['qty']=1; parts[-2]['object']['quantity']=1
o=cube('rear bridge',(28,2.4,59),(0,0,0))
o.rotation_euler.x=-math.atan(rear_k)
o.location=(0,L/2+rear_k*(114-z0)-wall-1.3,114)
register(o,'E06_rear_glue_bridge',SHELL,WHITE,rotation=(90,0,0),note='Inside rear centre seam. Flatted print orientation is corrected from its assembly slope.')
for i,y in enumerate([-80,132]):
    o=cube('roof bridge',(28,10,2.4),(0,y,145.6))
    if i==0: register(o,'E07_roof_glue_bridge',SHELL,WHITE,qty=2,note='Two internal roof bridges across x=0; keep clear of the carrier well.')
    else: o.name='E07_roof_glue_bridge_instance'; move_coll(o,SHELL)
# Display face adapter and inner lip fit the shell aperture with 0.4 mm per side.
adapter=panelbox('face flange',156,88,3,1.5)
union(adapter,panelbox('locating lip',141.2,73.2,2.4,-.9))
win=P['display_adapter_window']
cut(adapter,panelbox('display viewing opening',win[0],win[1],14))
register(adapter,'E08_display_adapter_58x44',SHELL,DARK,rotation=(180-math.degrees(alpha),0,0),note='Print outer face down. Small assumed 2.8-inch display window; glue PCB-edge supports to the back after measuring. Adapter itself bonds across the front shell seam.')
# Glue-on PCB support rails deliberately leave headers, back and connector open.
for i,s in enumerate([-1,1]):
    off=Vector((s*47,0,0)); o=panelbox('display support rail',6,60,10,-7.2,front_center+off)
    if i==0: register(o,'E09_display_edge_rail',SHELL,DARK,qty=2,rotation=(-math.degrees(alpha),0,0),note='Position for your actual board after a dry fit. Bond the rail, not the screen or touch glass; adhesive pads retain PCB edges.')
    else: o.name='E09_display_edge_rail_instance'; move_coll(o,SHELL)
# Blank alternative face lets a larger screen be accommodated by regenerating window size.
blank=panelbox('blank face',156,88,3,1.5)
union(blank,panelbox('blank lip',141.2,73.2,2.4,-.9))
register(blank,'E08b_alternative_blank_adapter',SHELL,DARK,rotation=(180-math.degrees(alpha),0,0),note='ALTERNATIVE, not installed with E08. Customize aperture before printing. Outer face down. Hidden in assembly.')
blank.hide_render=True; blank.hide_set(True)
# Optional ultrasonic board glue rails and removable cable-strain-relief cleat.
for i,x in enumerate([-26,26]):
    o=panelbox('sensor rail',6,23,6,-5.9,(x,-L/2+k*(57-z0),57))
    if i==0: register(o,'E10_sensor_glue_rail',SHELL,DARK,qty=2,rotation=(-math.degrees(alpha),0,0),note='Locate to the real ultrasonic PCB; glue rails to housing, keep transducers clear.')
    else: o.name='E10_sensor_glue_rail_instance'; move_coll(o,SHELL)
o=cube('strain cleat',(26,7,5),(-33,136.5,TOP+2.5))
for x in [-41,-25]: cut(o,cube('strain slot',(3,9,3),(x,136.5,TOP+3.5)))
register(o,'E11_cable_strain_cleat',SHELL,BLUE,note='Glue near rear USB access; route lead through slots with a soft loop before plugging into the board.')

# LID: flat panel, separate skirt and axially printed hinge arms avoid broad supports.
lid=rounded('lid',200,188,16,151,155,cy=30)
union(lid,rounded('finger tab',38,12,5,151,156,cy=-68))
register(lid,'E12_hinged_lid',SHELL,DARK,note='Print flat underside down, no supports. Bond separate E12b skirt underneath and two E12c hinge arms on the rear top face.')
skirt=ring('inside locating skirt',188.8,168.8,11,148,151,2,cy=30)
register(skirt,'E12b_lid_locating_skirt',SHELL,DARK,note='Print flat. Centre and glue to lid underside. Nominal 0.6 mm per-side clearance in roof opening.')
for s in [-1,1]:
    arm=cube('lid hinge foot',(16,20,3),(s*68,114,156.5))
    union(arm,cube('hinge arm',(16,22,3),(s*68,126,156.5)),cyl('lid knuckle',5,16,(s*68,134,156),'X'))
    cut(arm,cyl('pin bore',1.85,24,(s*68,134,156),'X'))
    if s==-1: register(arm,'E12c_lid_hinge_arm',SHELL,DARK,qty=2,rotation=(0,90,0),note='Print barrel axis vertical. Bond foot onto rear of lid at x +/-68, y=114. Keep adhesive out of the hinge bore.')
    else: arm.name='E12c_lid_hinge_arm_instance'; move_coll(arm,SHELL)
# Separate shell hinge brackets have glue feet and fit behind lid knuckles.
for i,s in enumerate([-1,1]):
    o=cube('hinge foot',(12,14,3),(s*86,133,151.5))
    union(o,cube('hinge neck',(12,10,6),(s*86,134,153)),cyl('fixed knuckle',5,12,(s*86,134,156),'X'))
    cut(o,cyl('hinge pin bore',1.85,20,(s*86,134,156),'X'))
    if i==0: register(o,'E13_shell_hinge_bracket',SHELL,WHITE,qty=2,rotation=(0,90,0),note='Print barrel axis vertical. Bond feet to rear roof after aligning with lid and dry-fitting E14 pins. Do not bond moving lid.')
    else: o.name='E13_shell_hinge_bracket_instance'; move_coll(o,SHELL)
for i,s in enumerate([-1,1]):
    o=cyl('hinge pin',1.6,40,(s*75,134,156),'X')
    union(o,cyl('pin head',3.2,2,(s*96,134,156),'X'))
    if i==0: register(o,'E14_hinge_pin',SHELL,MINT,qty=2,rotation=(0,-90,0),note='Print head on bed. Insert from the outside of each bracket. Bond head only to fixed bracket; pin must turn freely inside lid knuckle.')
    else: o.name='E14_hinge_pin_instance'; move_coll(o,SHELL)

# Floating carrier and experimental screw-free load-cell end-bond fixture.
carrier=rounded('carrier floor',184,158,10,125.7,129.7,cy=30)
union(carrier,ring('carrier retaining wall',184,158,10,129.3,143.7,2.8,cy=30))
register(carrier,'E15_floating_cup_carrier',SHELL,BLUE,note='Holder only: insert bought removable containers. Bond underside ONLY to E17 at free end of cell. No contact with shell, fixed support or lid.')
support=cube('fixed foot',(32,30,4),(-30,32,70))
union(support,cube('fixed pier',(20,22,35),(-30,32,87.5)),cube('cell end pad',(16,18,3),(-30,32,103.5)))
register(support,'E16_experimental_fixed_cell_pier',SHELL,WHITE,note='EXPERIMENTAL adhesive-only cell mount. Fixed end bond is x=-38..-22. Never bond active beam or wires. No accuracy claim.')
free=cube('free end pad',(16,18,8),(30,32,121.7))
register(free,'E17_experimental_free_cell_pad',SHELL,WHITE,note='Bond only the 16 mm free-end land of the assumed cell. Top at z=125.7 meets carrier underside.')
stop=cube('stop foot',(25,25,4),(30,32,70))
union(stop,cube('overload column',(14,14,32.2),(30,32,88.1)))
register(stop,'E18_experimental_overload_stop',SHELL,MINT,note='Nominal 0.8 mm unloaded gap to cell underside. Actual allowed deflection must determine height; sand/rebuild before use.')

# Optional glued wordmark badge, made from real printable geometry rather than a texture.
badge=rounded('brand badge',74,20,4,0,1.6)
bpy.ops.object.text_add(location=(-18,-3,1.4)); lettering=bpy.context.object
lettering.data.body='ADELONIX'; lettering.data.size=7.3; lettering.data.extrude=.4
lettering.data.resolution_u=6
bpy.ops.object.convert(target='MESH'); union(badge,lettering)
for xx in [-30,-24]:
    for yy in [-3,3]: union(badge,rounded('pill mark',5,5,2,1.3,2,cx=xx,cy=yy))
lean=math.atan(10/(z1-z0))
R=Matrix(((0,-math.sin(lean),math.cos(lean)),(1,0,0),(0,math.cos(lean),math.sin(lean))))
badge.rotation_euler=R.to_euler()
badge.location=(120-10*(113-z0)/(z1-z0)+.2,48,113)
badge['export_local']=True
register(badge,'E19_optional_Adelonix_badge',SHELL,WHITE,note='Optional single-colour raised wordmark. Flat back down. Glue to right side; paint raised lettering if desired.')

# Optional upper-cover fit coupons; the one-piece base has no joining keys.
o=cube('peg test base',(24,24,3),(-40,-235,1.5))
union(o,cyl('peg',3,7,(-40,-235,6.5)))
register(o,'T03_shell_peg_coupon',TEST,DARK)
o=cube('socket test',(18,18,10),(-70,-235,5))
cut(o,cyl('socket',3.3,12,(-70,-235,5)))
register(o,'T04_shell_socket_coupon',TEST,WHITE)
o=cyl('hinge bore test',5,12,(40,-235,6))
union(o,cube('flat foot',(14,14,2),(40,-235,1)))
cut(o,cyl('hinge bore',1.85,16,(40,-235,6)))
register(o,'T05_hinge_bore_coupon',TEST,WHITE,note='Print bore vertical, matching the exported hinge knuckles. Dry-fit an E14 pin before printing the lid. Bore may need light reaming.')

# Assumed bought hardware, shown only to communicate layout and moving clearances.
for s in [-1,1]:
    x=s*P['assumed_wheel_centres_x']
    reference(cyl('REFERENCE bought drive wheel',40,26,(x,70,40),'X',BLACK,96))
    reference(cyl('REFERENCE wheel hub',27,27,(x,70,40),'X',DARK))
    reference(cyl('REFERENCE hub accent',22,27.4,(x,70,40),'X',MINT))
    reference(cyl('REFERENCE hub centre',18,28,(x,70,40),'X',DARK))
    for j in range(36):
        a=j*2*math.pi/36
        o=cube('REFERENCE wheel tread',(26.5,4,2.4),(x,70+39.3*math.sin(a),40+39.3*math.cos(a)),BLACK,bevel=.5)
        o.rotation_euler.x=-a; reference(o)
    reference(cube('REFERENCE assumed motor',P['assumed_motor_body'],(s*96,66,40),YELLOW,bevel=2))
    reference(cyl('REFERENCE motor shaft',3,40,(s*117,70,40),'X',METAL))
reference(cube('REFERENCE assumed battery',P['assumed_battery_envelope'],(0,103,38.5),BLUE,bevel=3))
reference(cube('REFERENCE caster flange',(32,38,3),(0,-113,18.5),METAL))
reference(cyl('REFERENCE purchased caster wheel',10,12,(0,-113,10),'X',BLACK))
reference(cyl('REFERENCE caster swivel',6,8,(0,-113,15),METAL))
for name,dims,loc in [('HX711 envelope',(22,32,9),(55,13,76.5)),('motor driver envelope',(43,43,24),(49,-43,84))]:
    reference(cube('REFERENCE '+name,dims,loc,PCB,bevel=1))
pi=cube('REFERENCE Raspberry Pi 5 PCB',P['pi5_pcb_outline'],(pi_cx,pi_cy,77.8),PCB)
for x,y in pi_holes: cut(pi,cyl('PCB mounting hole',1.35,4,(x,y,77.8)))
reference(pi)
for yy in [-58,-41,-24]:
    reference(cube('REFERENCE Pi connectors keepout',(21,13,17),(10,yy,87.1),METAL,bevel=.5))
cooler=reference(cube('REFERENCE assumed Pi cooler',(52,35,24),(-35,-42,90.6),METAL,bevel=1))
for xx in range(-57,-12,5):
    reference(cube('REFERENCE cooler fin',(1.2,33,6),(xx,-42,105.6),DARK))
reference(cube('REFERENCE assumed 80 mm load cell',P['load_cell_envelope'],(0,32,111.35),METAL,bevel=.5))
screen=panelbox('REFERENCE display glass',56,42,1,2)
finish(screen,screen.name,GLASS); reference(screen)
for x in [-13,13]:
    sensor_y=-L/2+k*(57-z0)-1.6
    reference(cyl('REFERENCE ultrasonic transducer',7.8,13,(x,sensor_y,57),'Y',METAL))
    reference(cyl('REFERENCE transducer centre',6.3,13.5,(x,sensor_y,57),'Y',BLACK))
for x in [-81,81]:
    reference(cube('REFERENCE optional diffuser',(37,2.5,2.6),(x,-L/2+k*(60-z0)-.8,60),MINT,bevel=1))
for x in [-59,0,59]:
    reference(rounded('REFERENCE removable bought cup',52,135,8,130,141,cx=x,cy=30,mat=WHITE))

# Export with explicit transformations; no scene-wide STL and no accidental hardware.
def world_verts(o,rotation=None):
    R=Matrix.Identity(4)
    if o.get('export_local'):
        R=o.matrix_world.to_quaternion().to_matrix().to_4x4().inverted()
    if rotation:
        for axis,angle in zip('XYZ',rotation): R=Matrix.Rotation(math.radians(angle),4,axis)@R
    return [R@(o.matrix_world@v.co) for v in o.data.vertices]
def qa(o):
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.00001)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    volume=bm.calc_volume(signed=True)
    bad=sum(not e.is_manifold for e in bm.edges)
    loose=sum(not v.link_edges for v in bm.verts)
    deg=sum(f.calc_area()<1e-9 for f in bm.faces)
    # Every exported part must be a single connected shell, not overlapping unjoined objects.
    todo=set(bm.verts); components=0
    while todo:
        components+=1; stack=[todo.pop()]
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                other=e.other_vert(v)
                if other in todo: todo.remove(other); stack.append(other)
    bm.to_mesh(o.data); bm.free()
    return {'non_manifold_edges':bad,'loose_vertices':loose,'degenerate_faces':deg,'connected_components':components,'volume_mm3':round(volume,3)}
def export_stl(o,path,rotation):
    v=world_verts(o,rotation); mins=[min(p[i] for p in v) for i in range(3)]
    maxs=[max(p[i] for p in v) for i in range(3)]
    # Centre XY, put lowest vertex on the build plate; STL numeric coordinates are mm.
    shift=Vector((-(mins[0]+maxs[0])/2,-(mins[1]+maxs[1])/2,-mins[2]))
    v=[p+shift for p in v]; o.data.calc_loop_triangles()
    with path.open('wb') as f:
        f.write(b'Adelonix A1 / MILLIMETRES / printable part only'.ljust(80,b' '))
        f.write(struct.pack('<I',len(o.data.loop_triangles)))
        for tri in o.data.loop_triangles:
            a,b,c=[v[i] for i in tri.vertices]; normal=(b-a).cross(c-a)
            if normal.length: normal.normalize()
            f.write(struct.pack('<12fH',*normal,*a,*b,*c,0))
    return [round(maxs[i]-mins[i],3) for i in range(3)]
manifest=[]; failed=[]
bpy.context.view_layer.update()
for p in parts:
    o=p['object']; report=qa(o)
    group='base-first' if p['group']==BASE else 'enclosure' if p['group']==SHELL else 'fit-tests'
    # Slope corrections for the two flat splice parts.
    rotation=p['rotation']
    if p['name']=='E06_rear_glue_bridge': rotation=(90+math.degrees(math.atan(rear_k)),0,0)
    if p['name'].startswith('E05'):
        # Lay tapered contact plane on the bed: inverse wall lean, then turn 90 deg.
        lean=math.degrees(math.atan(10/(z1-z0)))
        rotation=(0,90-lean if 'right' not in p['name'] else -90+lean,0)
    if p['name']=='E12_hinged_lid': rotation=(0,0,0)
    dims=export_stl(o,OUT/'stl'/group/(p['name']+'.stl'),rotation)
    row={k:v for k,v in p.items() if k not in ['object','group','rotation']}
    row.update({'file':f'stl/{group}/{p["name"]}.stl','print_dimensions_mm':dims,'mesh_check':report})
    manifest.append(row)
    if report['non_manifold_edges'] or report['loose_vertices'] or report['degenerate_faces'] or report['connected_components']!=1 or report['volume_mm3']<=0:
        failed.append(p['name'])
    print('PART',p['name'],dims,report,flush=True)
    if p['name']=='B01_base_one_piece':
        (OUT/'Adelonix_Base_One_Piece_A1.stl').write_bytes((OUT/'stl'/group/(p['name']+'.stl')).read_bytes())
(OUT/'parts-manifest.json').write_text(json.dumps({'revision':P['revision'],'units':'mm','hardware_fit_verified':False,'printer_profile_verified':False,'parts':manifest,'geometry_failures':failed},indent=2))

# Studio and saved scenes. The primary assembly view hides alternative parts and coupons.
TEST.hide_render=True; TEST.hide_viewport=True
scene.world.color=(.3,.3,.3)
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.19,.23,.27,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
floor=cube('Studio floor',(20000,20000,4),(0,0,-3),material('Studio backdrop',(.13,.17,.19),.8))
move_coll(floor,STUDIO)
def aim(o,point): o.rotation_euler=(Vector(point)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(465,-620,420)); cam=bpy.context.object; move_coll(cam,STUDIO)
cam.data.type='ORTHO'; cam.data.ortho_scale=510; aim(cam,(0,0,75)); scene.camera=cam
cam.data.clip_start=1; cam.data.clip_end=100000
for name,loc,power,size in [('Key',(150,-240,650),1600,450),('Fill',(-430,-80,330),1100,360),('Rim',(150,380,480),1900,300)]:
    bpy.ops.object.light_add(type='AREA',location=loc); light=bpy.context.object; light.name=name
    # Blender uses metre-based light energy internally even when meshes are modelled in mm.
    light.data.energy=power*800; light.data.shape='DISK'; light.data.size=size; aim(light,(0,0,60)); move_coll(light,STUDIO)
scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.cycles.use_denoising=True
scene.render.resolution_x=1280; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=1.0
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_distance=520
        a.spaces.active.region_3d.view_location=Vector((0,0,75))
        a.spaces.active.clip_end=10000
# Store a helpful opening view, in material preview and camera framing.
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA'; a.spaces.active.shading.type='MATERIAL'
scene['IMPORTANT']='A1 SINGLE-PIECE BASE. Provisional hardware fit. STLs are mm. Reference hardware is NOT printable. Supports under elevated deck are required. Read enclosure/docs/PRINT_ONE_PIECE_BASE_A1.md.'
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_MediBox_A1.blend'))
def render(name):
    scene.render.filepath=str(OUT/'previews'/name); bpy.ops.render.render(write_still=True)
if '--no-render' not in sys.argv:
    render('01_complete_enclosure.png')
    SHELL.hide_render=True; SHELL.hide_viewport=True
    for o in refs:
        if any(w in o.name for w in ['cell','cup','display','transducer','diffuser','sensor']): o.hide_render=True
    cam.location=(420,-550,475); aim(cam,(0,5,43)); cam.data.ortho_scale=470
    render('02_base_first.png')
    REF.hide_render=True; REF.hide_viewport=True
    render('05_one_piece_base.png')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Adelonix_Base_One_Piece_A1.blend'))
    REF.hide_render=False; REF.hide_viewport=False
    SHELL.hide_render=False; SHELL.hide_viewport=False
    for o in refs: o.hide_render=False
    # Explode groups to make assembly layers visible; restore after rendering.
    saved={o:tuple(o.location) for o in list(BASE.objects)+list(SHELL.objects)+refs}
    for o in SHELL.objects:
        if o==blank: continue
        if o.name.startswith(('E01','E02','E03','E04','E05','E06','E07','E08','E09','E10','E11','E13','E19')): o.location.z+=110
        elif o.name.startswith(('E12','E14')): o.location.z+=210
        elif o.name.startswith('E15'): o.location.z+=65
    for o in refs:
        if any(w in o.name for w in ['cup','display','transducer','diffuser']): o.hide_render=True
    cam.location=(480,-650,510); aim(cam,(0,0,190)); cam.data.ortho_scale=710
    render('03_exploded_assembly.png')
    for o,loc in saved.items(): o.location=loc
    bpy.context.view_layer.update()
    # Open the real printed hinge assembly about the pin axis, leaving fixed pins still.
    for o in refs: o.hide_render=False
    matrices={o:o.matrix_world.copy() for o in SHELL.objects if o.name.startswith('E12')}
    pivot=Vector((0,134,156))
    turn=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(-65),4,'X')@Matrix.Translation(-pivot)
    for o,matrix in matrices.items(): o.matrix_world=turn@matrix
    cam.location=(465,-620,480); aim(cam,(0,30,160)); cam.data.ortho_scale=580
    render('04_open_lid.png')
    for o,matrix in matrices.items(): o.matrix_world=matrix
print('GEOMETRY_FAILURES',failed,flush=True)
if failed: raise RuntimeError('Printable mesh validation failed: '+', '.join(failed))
