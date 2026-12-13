"""Reusable Blender mesh primitives extracted from the checked A1 builder."""
import bpy, bmesh, math, struct
from mathutils import Vector, Matrix
scene=bpy.context.scene

def material(name, rgb, rough=0.36, metallic=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    n = m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value = (*rgb, 1)
    n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metallic
    return m

def move_coll(o, c):
    for oc in list(o.users_collection):
        oc.objects.unlink(o)
    c.objects.link(o)

def finish(o, name, mat=None):
    o.name = name
    if mat:
        o.data.materials.clear()
        o.data.materials.append(mat)
    return o

def cube(name, dims, loc, mat=None, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        m = o.modifiers.new('Small edge radius', 'BEVEL')
        m.width = bevel
        m.segments = 3
        bpy.ops.object.modifier_apply(modifier=m.name)
    return finish(o, name, mat)

def cyl(name, r, depth, loc, axis='Z', mat=None, vertices=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=r, depth=depth, location=loc)
    o = bpy.context.object
    if axis == 'X':
        o.rotation_euler.y = math.pi / 2
    if axis == 'Y':
        o.rotation_euler.x = math.pi / 2
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(o, name, mat)

def mesh(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return finish(o, name, mat)

def boolean(o, tool, op='DIFFERENCE'):
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new(op, 'BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.object = tool
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(tool, do_unlink=True)
    return o

def union(o, *tools):
    for t in tools:
        boolean(o, t, 'UNION')
    return o

def cut(o, *tools):
    for t in tools:
        boolean(o, t)
    return o

def duplicate(o, name):
    q = o.copy()
    q.data = o.data.copy()
    scene.collection.objects.link(q)
    q.name = name
    return q

def clip(o, lo, hi):
    dims = [hi[i] - lo[i] for i in range(3)]
    loc = [(hi[i] + lo[i]) / 2 for i in range(3)]
    return boolean(o, cube('clip', dims, loc), 'INTERSECT')

def rounded_points(w, l, r, cx=0, cy=0, n=12):
    pts = []
    for x, y, start in [(w / 2 - r, l / 2 - r, 0), (-w / 2 + r, l / 2 - r, 90), (-w / 2 + r, -l / 2 + r, 180), (w / 2 - r, -l / 2 + r, 270)]:
        for i in range(n + 1):
            a = math.radians(start + i * 90 / n)
            pts.append((cx + x + r * math.cos(a), cy + y + r * math.sin(a)))
    return pts

def prism(name, pts, z0, z1, mat=None):
    n = len(pts)
    v = [(x, y, z) for z in [z0, z1] for x, y in pts]
    f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh(name, v, f, mat)

def rounded(name, w, l, r, z0, z1, cx=0, cy=0, mat=None):
    return prism(name, rounded_points(w, l, r, cx, cy), z0, z1, mat)

def ring(name, w, l, r, z0, z1, t, cx=0, cy=0, mat=None):
    a = rounded(name, w, l, r, z0, z1, cx, cy, mat)
    return cut(a, rounded('void', w - 2 * t, l - 2 * t, max(0.5, r - t), z0 - 1, z1 + 1, cx, cy))

def world_verts(o, rotation=None):
    R = Matrix.Identity(4)
    if o.get('export_local'):
        R = o.matrix_world.to_quaternion().to_matrix().to_4x4().inverted()
    if rotation:
        for axis, angle in zip('XYZ', rotation):
            R = Matrix.Rotation(math.radians(angle), 4, axis) @ R
    return [R @ (o.matrix_world @ v.co) for v in o.data.vertices]

def qa(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-05)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    volume = bm.calc_volume(signed=True)
    bad = sum((not e.is_manifold for e in bm.edges))
    loose = sum((not v.link_edges for v in bm.verts))
    def area64(f):
        if len(f.verts) != 3:
            return f.calc_area()
        # BMesh area is float32 and can cancel for small Boolean triangles at
        # large mm coordinates. Use the same double cross-product as STL QA.
        a, b, c = [tuple(float(t) for t in v.co) for v in f.verts]
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
        return sum(t*t for t in cross)**.5 / 2
    deg = sum((area64(f) < 1e-09 for f in bm.faces))
    todo = set(bm.verts)
    components = 0
    while todo:
        components += 1
        stack = [todo.pop()]
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in todo:
                    todo.remove(other)
                    stack.append(other)
    bm.to_mesh(o.data)
    bm.free()
    return {'non_manifold_edges': bad, 'loose_vertices': loose, 'degenerate_faces': deg, 'connected_components': components, 'volume_mm3': round(volume, 3)}

def export_stl(o, path, rotation):
    v = world_verts(o, rotation)
    mins = [min((p[i] for p in v)) for i in range(3)]
    maxs = [max((p[i] for p in v)) for i in range(3)]
    shift = Vector((-(mins[0] + maxs[0]) / 2, -(mins[1] + maxs[1]) / 2, -mins[2]))
    v = [p + shift for p in v]
    o.data.calc_loop_triangles()
    with path.open('wb') as f:
        header = f'Adelonix {o.get("cad_revision", "A2")} / MILLIMETRES / printable part only'.encode('ascii')
        f.write(header.ljust(80, b' '))
        f.write(struct.pack('<I', len(o.data.loop_triangles)))
        for tri in o.data.loop_triangles:
            a, b, c = [v[i] for i in tri.vertices]
            normal = (b - a).cross(c - a)
            if normal.length:
                normal.normalize()
            f.write(struct.pack('<12fH', *normal, *a, *b, *c, 0))
    return [round(maxs[i] - mins[i], 3) for i in range(3)]

def aim(o, point):
    o.rotation_euler = (Vector(point) - o.location).to_track_quat('-Z', 'Y').to_euler()
