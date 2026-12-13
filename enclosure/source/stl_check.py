"""Independent binary STL validator. Standard library only."""
import struct, math, hashlib
from collections import Counter

def stl(path, max_dimension=290.0):
    data = path.read_bytes()
    n = struct.unpack_from('<I', data, 80)[0]
    assert len(data) == 84 + 50 * n, (path, 'invalid binary STL length')
    verts = []
    faces = []
    lookup = {}
    edges = Counter()
    signed = Counter()
    area_min = 1e+99
    volume = 0
    for i in range(n):
        f = struct.unpack_from('<12fH', data, 84 + 50 * i)
        pts = [tuple(f[j:j + 3]) for j in [3, 6, 9]]
        ids = []
        for p in pts:
            assert all((math.isfinite(x) for x in p))
            key = p
            if key not in lookup:
                lookup[key] = len(verts)
                verts.append(p)
            ids.append(lookup[key])
        assert len(set(ids)) == 3, (path, 'collapsed STL triangle')
        for a, b in zip(ids, ids[1:] + ids[:1]):
            e = tuple(sorted((a, b)))
            edges[e] += 1
            signed[e] += 1 if a < b else -1
        faces.append(ids)
        a, b, c = pts
        u = [b[j] - a[j] for j in range(3)]
        v = [c[j] - a[j] for j in range(3)]
        cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        area_min = min(area_min, sum((x * x for x in cross)) ** 0.5 / 2)
        volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    bad = sum((x != 2 for x in edges.values()))
    reversed_edges = sum((x != 0 for x in signed.values()))
    assert not bad and (not reversed_edges) and (volume > 0) and (area_min > 1e-09), (path, bad, reversed_edges, volume, area_min)
    adjacent = [[] for _ in verts]
    for a, b in edges:
        adjacent[a].append(b)
        adjacent[b].append(a)
    todo = set(range(len(verts)))
    components = 0
    while todo:
        components += 1
        stack = [todo.pop()]
        while stack:
            for other in adjacent[stack.pop()]:
                if other in todo:
                    todo.remove(other)
                    stack.append(other)
    assert components == 1, (path, 'disconnected STL shells', components)
    bounds = [(min((p[i] for p in verts)), max((p[i] for p in verts))) for i in range(3)]
    assert abs(bounds[2][0]) < 0.0001, (path, 'not on bed')
    assert all((b - a <= max_dimension + .0001 for a, b in bounds)), (path, 'exceeds configured nominal build dimension', max_dimension)
    return (verts, faces, {'triangles': n, 'watertight': True, 'consistent_winding': True, 'connected_components': components, 'minimum_z_mm': bounds[2][0], 'dimensions_mm': [round(b - a, 3) for a, b in bounds], 'sha256': hashlib.sha256(data).hexdigest()})
