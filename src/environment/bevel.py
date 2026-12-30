"""Swap hard-edged furniture cubes for chamfered ones. Visual only: colliders are untouched."""
from itertools import product
from ursina import Mesh, Vec3, camera, scene

STRUCTURE = ("floor", "wall", "ceiling", "door", "ground", "ramp", "frame", "grout", "crack")


def chamfered(scale):
    size = [abs(s) for s in scale]
    width = min(.04, min(size) * .3)  # world units, so every edge looks equally worn
    inset = [width / s for s in size]

    def point(face, signs):
        return Vec3(*(signs[i] * (.5 if i == face else .5 - inset[i]) for i in range(3)))

    faces = []
    for a in range(3):
        u, v = [i for i in range(3) if i != a]

        def signs(sa, su, sv):
            c = [0, 0, 0]
            c[a], c[u], c[v] = sa, su, sv
            return c

        for s in (-1, 1):  # flat sides
            faces.append([point(a, signs(s, su, sv)) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for su, sv in product((-1, 1), repeat=2):  # bevelled edges
            faces.append([point(u, signs(-1, su, sv)), point(v, signs(-1, su, sv)),
                          point(v, signs(1, su, sv)), point(u, signs(1, su, sv))])
    faces += [[point(i, c) for i in range(3)] for c in product((-1, 1), repeat=3)]  # corners
    vertices, triangles = [], []
    for face in faces:
        start = len(vertices)
        vertices += face
        triangles += [(start, start + i, start + i + 1) for i in range(1, len(face) - 1)]
    return Mesh(vertices=vertices, triangles=triangles)


def soften(enemy):
    count = 0
    for e in list(scene.entities):
        if e.is_empty() or e.model is None or e.model.name.split(".")[0] != "cube" \
                or e.has_ancestor(camera) or e.has_ancestor(camera.ui) or e.has_ancestor(enemy) \
                or any(k in e.name for k in STRUCTURE):
            continue
        size = [abs(s) for s in e.world_scale]
        if min(size) < .03 or max(size) > 4.5:
            continue
        e.model = chamfered(size)
        e.set_two_sided(True)
        count += 1
    return count
